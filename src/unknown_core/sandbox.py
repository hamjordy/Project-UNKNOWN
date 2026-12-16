"""Fail-closed Docker sandbox policy. This module builds plans; it never starts containers."""
from dataclasses import dataclass
from pathlib import Path
import re

_DIGEST_IMAGE = re.compile(r"^[a-z0-9./:_-]+@sha256:[a-f0-9]{64}$")

@dataclass(frozen=True)
class SandboxLimits:
    memory: str = "256m"
    cpus: str = "0.50"
    pids: int = 64
    timeout_seconds: int = 30
    tmpfs_size: str = "16m"

def build_sandbox_plan(source_dir: str, *, enabled: bool, image: str, limits: SandboxLimits = SandboxLimits()) -> list[str]:
    """Return restrictive Docker argv; no shell and no process is launched."""
    if not enabled:
        raise RuntimeError("Sandbox execution is disabled")
    if not _DIGEST_IMAGE.fullmatch(image):
        raise ValueError("Sandbox image must be pinned by an immutable sha256 digest")
    if limits.pids < 1 or limits.pids > 128:
        raise ValueError("PID limit must be between 1 and 128")
    if limits.timeout_seconds < 1 or limits.timeout_seconds > 120:
        raise ValueError("Timeout must be between 1 and 120 seconds")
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
