import pytest
from unknown_core.sandbox import SandboxLimits, build_sandbox_plan

def test_sandbox_fails_closed_when_disabled(tmp_path):
    with pytest.raises(RuntimeError, match="disabled"):
        build_sandbox_plan(str(tmp_path), enabled=False, image="python@sha256:" + "a" * 64)

def test_sandbox_requires_digest_pinned_image(tmp_path):
    with pytest.raises(ValueError, match="sha256"):
        build_sandbox_plan(str(tmp_path), enabled=True, image="python:3.12")

def test_sandbox_plan_disables_network_and_privileges(tmp_path):
    image = "registry.example/unknown-runner@sha256:" + "a" * 64
    plan = build_sandbox_plan(str(tmp_path), enabled=True, image=image)
    for flag in ["--network=none", "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges:true", "--pull=never"]:
        assert flag in plan
    assert "65532:65532" in plan and image in plan

def test_sandbox_rejects_excessive_pid_limit(tmp_path):
    with pytest.raises(ValueError, match="PID"):
        build_sandbox_plan(str(tmp_path), enabled=True, image="registry.example/runner@sha256:" + "b" * 64, limits=SandboxLimits(pids=1000))

def test_sandbox_requires_existing_directory(tmp_path):
    with pytest.raises(FileNotFoundError):
        build_sandbox_plan(str(tmp_path / "missing"), enabled=True, image="registry.example/runner@sha256:" + "c" * 64)
