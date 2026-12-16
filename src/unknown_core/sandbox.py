"""Fail-closed Docker sandbox policy and supervised runner."""
from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
import threading
import time
from uuid import uuid4

_DIGEST_IMAGE = re.compile(r"^[a-z0-9./:_-]+@sha256:[a-f0-9]{64}$")


@dataclass(frozen=True)
class SandboxLimits:
    memory: str = "256m"
    cpus: str = "0.50"
    pids: int = 64
    timeout_seconds: int = 30
    tmpfs_size: str = "16m"


@dataclass(frozen=True)
class SandboxResult:
    status: str
    exit_code: int | None
    stdout: str
    stderr: str
    timed_out: bool = False
    output_limited: bool = False


def build_sandbox_plan(source_dir: str, *, enabled: bool, image: str, limits: SandboxLimits = SandboxLimits()) -> list[str]:
    """Return restrictive Docker argv; no shell and no process is launched."""
    if not enabled:
        raise RuntimeError("Sandbox execution is disabled")
    if not _DIGEST_IMAGE.fullmatch(image):
        raise ValueError("Sandbox image must be pinned by an immutable sha256 digest")
    if not 1 <= limits.pids <= 128:
        raise ValueError("PID limit must be between 1 and 128")
    if not 1 <= limits.timeout_seconds <= 120:
        raise ValueError("Timeout must be between 1 and 120 seconds")
    if not re.fullmatch(r"[1-9][0-9]*m", limits.memory):
        raise ValueError("Memory limit must be a positive number of megabytes")
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", limits.cpus) or float(limits.cpus) <= 0:
        raise ValueError("CPU limit must be a positive number")
    if not re.fullmatch(r"[1-9][0-9]*m", limits.tmpfs_size):
        raise ValueError("tmpfs size must be a positive number of megabytes")
    source = Path(source_dir).resolve(strict=True)
    if not source.is_dir():
        raise ValueError("Sandbox source must be an existing directory")
    return [
        "docker", "run", "--rm", "--pull=never", "--network=none", "--read-only",
        "--cap-drop=ALL", "--security-opt=no-new-privileges:true",
        "--pids-limit", str(limits.pids), "--memory", limits.memory, "--cpus", limits.cpus,
        "--user", "65532:65532",
        "--tmpfs", f"/tmp:rw,noexec,nosuid,nodev,size={limits.tmpfs_size}",
        "--mount", f"type=bind,src={source},dst=/workspace,readonly",
        "--workdir", "/workspace", image,
    ]


def run_sandbox(source_dir: str, *, enabled: bool, image: str,
                limits: SandboxLimits = SandboxLimits(), max_output_bytes: int = 65536,
                popen_factory=subprocess.Popen, cleanup_runner=subprocess.run) -> SandboxResult:
    """Run one container with a host deadline, bounded output and forced cleanup."""
    if not 1 <= max_output_bytes <= 1_048_576:
        raise ValueError("Output limit must be between 1 byte and 1 MiB")
    command = build_sandbox_plan(source_dir, enabled=enabled, image=image, limits=limits)
    container_name = "unknown-lab-" + uuid4().hex
    command[2:2] = ["--name", container_name]
    process = None
    buffers = {"stdout": bytearray(), "stderr": bytearray()}
    exceeded = threading.Event()

    def drain(stream, key):
        while True:
            chunk = stream.read(4096)
            if not chunk:
                return
            remaining = max_output_bytes - len(buffers[key])
            if remaining > 0:
                buffers[key].extend(chunk[:remaining])
            if len(chunk) > remaining:
                exceeded.set()

    timed_out = output_limited = False
    try:
        process = popen_factory(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, shell=False)
        readers = [threading.Thread(target=drain, args=(process.stdout, "stdout"), daemon=True),
                   threading.Thread(target=drain, args=(process.stderr, "stderr"), daemon=True)]
        for reader in readers:
            reader.start()
        deadline = time.monotonic() + limits.timeout_seconds
        while True:
            if exceeded.is_set():
                output_limited = True
                process.kill()
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                process.kill()
                break
            try:
                process.wait(timeout=min(0.05, remaining))
                break
            except subprocess.TimeoutExpired:
                continue
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        for reader in readers:
            reader.join(timeout=2)
        status = "output_limited" if output_limited else "timed_out" if timed_out else "completed"
        return SandboxResult(status, process.returncode,
                             buffers["stdout"].decode("utf-8", errors="replace"),
                             buffers["stderr"].decode("utf-8", errors="replace"),
                             timed_out, output_limited)
    finally:
        if process is not None and process.poll() is None:
            process.kill()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
        try:
            cleanup_runner(["docker", "rm", "-f", container_name],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, shell=False, timeout=5, check=False)
        except (OSError, subprocess.SubprocessError):
            pass
