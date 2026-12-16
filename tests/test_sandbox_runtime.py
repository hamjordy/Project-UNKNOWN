from types import SimpleNamespace

from unknown_core.sandbox_runtime import inspect_sandbox_runtime

IMAGE = "registry.example/runner@sha256:" + "d" * 64


def test_runtime_status_is_disabled_without_calling_docker():
    def should_not_run(*args, **kwargs):
        raise AssertionError("Docker must not be queried while disabled")
    result = inspect_sandbox_runtime(enabled=False, image=IMAGE, run=should_not_run)
    assert result["status"] == "disabled"


def test_runtime_requires_digest_pinned_image():
    result = inspect_sandbox_runtime(enabled=True, image="python:latest")
    assert result["status"] == "not_configured"


def test_runtime_reports_unavailable_daemon():
    def fake_run(*args, **kwargs):
        return SimpleNamespace(returncode=1, stdout="", stderr="daemon unavailable")
    result = inspect_sandbox_runtime(enabled=True, image=IMAGE, run=fake_run)
    assert result["status"] == "unavailable"


def test_runtime_reports_missing_local_image():
    calls = []
    def fake_run(command, **kwargs):
        calls.append(command)
        if command[1] == "info":
            return SimpleNamespace(returncode=0, stdout="27.0.0", stderr="")
        return SimpleNamespace(returncode=1, stdout="", stderr="not found")
    result = inspect_sandbox_runtime(enabled=True, image=IMAGE, run=fake_run)
    assert result["status"] == "image_missing"
    assert len(calls) == 2


def test_runtime_ready_does_not_run_containers():
    def fake_run(command, **kwargs):
        return SimpleNamespace(returncode=0, stdout="27.0.0", stderr="")
    result = inspect_sandbox_runtime(enabled=True, image=IMAGE, run=fake_run)
    assert result["status"] == "ready"
    assert result["detail"].endswith("No code was executed.")
