import io
import pytest

from unknown_core.sandbox import SandboxLimits, build_sandbox_plan, run_sandbox

IMAGE = "registry.example/unknown-runner@sha256:" + "a" * 64


def test_sandbox_fails_closed_when_disabled(tmp_path):
    with pytest.raises(RuntimeError, match="disabled"):
        build_sandbox_plan(str(tmp_path), enabled=False, image=IMAGE)


def test_sandbox_requires_digest_pinned_image(tmp_path):
    with pytest.raises(ValueError, match="sha256"):
        build_sandbox_plan(str(tmp_path), enabled=True, image="python:3.12")


def test_sandbox_plan_disables_network_and_privileges(tmp_path):
    plan = build_sandbox_plan(str(tmp_path), enabled=True, image=IMAGE)
    for flag in ["--network=none", "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges:true", "--pull=never"]:
        assert flag in plan
    assert "65532:65532" in plan and IMAGE in plan


def test_sandbox_rejects_excessive_pid_limit(tmp_path):
    with pytest.raises(ValueError, match="PID"):
        build_sandbox_plan(str(tmp_path), enabled=True, image=IMAGE, limits=SandboxLimits(pids=1000))


def test_sandbox_requires_existing_directory(tmp_path):
    with pytest.raises(FileNotFoundError):
        build_sandbox_plan(str(tmp_path / "missing"), enabled=True, image=IMAGE)


def test_sandbox_rejects_untrusted_resource_limit_values(tmp_path):
    with pytest.raises(ValueError, match="Memory"):
        build_sandbox_plan(str(tmp_path), enabled=True, image=IMAGE, limits=SandboxLimits(memory="999g"))
    with pytest.raises(ValueError, match="CPU"):
        build_sandbox_plan(str(tmp_path), enabled=True, image=IMAGE, limits=SandboxLimits(cpus="--privileged"))


def test_runner_fails_closed_before_starting_process(tmp_path):
    def should_not_start(*args, **kwargs):
        raise AssertionError("Docker must not start")
    with pytest.raises(RuntimeError, match="disabled"):
        run_sandbox(str(tmp_path), enabled=False, image=IMAGE, popen_factory=should_not_start)


def test_runner_captures_output_and_requests_cleanup(tmp_path):
    class FakeProcess:
        def __init__(self, *args, **kwargs):
            self.stdout, self.stderr, self.returncode = io.BytesIO(b"hello"), io.BytesIO(b""), 0
        def wait(self, timeout=None): return 0
        def poll(self): return self.returncode
        def kill(self): self.returncode = -9

    cleanup = []
    result = run_sandbox(str(tmp_path), enabled=True, image=IMAGE, popen_factory=FakeProcess,
                         cleanup_runner=lambda command, **kwargs: cleanup.append(command))
    assert result.status == "completed" and result.stdout == "hello"
    assert len(cleanup) == 1 and cleanup[0][:3] == ["docker", "rm", "-f"]


def test_runner_enforces_output_capture_limit(tmp_path):
    class FakeProcess:
        def __init__(self, *args, **kwargs):
            self.stdout, self.stderr, self.returncode = io.BytesIO(b"x" * 100), io.BytesIO(b""), 0
        def wait(self, timeout=None): return 0
        def poll(self): return self.returncode
        def kill(self): self.returncode = -9

    result = run_sandbox(str(tmp_path), enabled=True, image=IMAGE, max_output_bytes=10,
                         popen_factory=FakeProcess, cleanup_runner=lambda *args, **kwargs: None)
    assert result.output_limited is True
    assert len(result.stdout) <= 10
