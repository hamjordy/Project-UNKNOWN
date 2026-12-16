"""Read-only Docker readiness checks; never starts an untrusted container."""
import re
import subprocess

_DIGEST_IMAGE = re.compile(r"^[a-z0-9./:_-]+@sha256:[a-f0-9]{64}$")


def inspect_sandbox_runtime(*, enabled: bool, image: str, run=subprocess.run) -> dict:
    if not enabled:
        return {"status": "disabled", "enabled": False, "docker_available": False,
                "image_available": False, "detail": "Sandbox execution is disabled."}
    if not _DIGEST_IMAGE.fullmatch(image):
        return {"status": "not_configured", "enabled": True, "docker_available": False,
                "image_available": False, "detail": "Configure a digest-pinned sandbox image."}
    try:
        docker = run(["docker", "info", "--format", "{{.ServerVersion}}"],
                     capture_output=True, text=True, timeout=3, check=False, shell=False)
    except (OSError, subprocess.SubprocessError):
        return {"status": "unavailable", "enabled": True, "docker_available": False,
                "image_available": False, "detail": "Docker daemon is not reachable."}
    if docker.returncode != 0 or not docker.stdout.strip():
        return {"status": "unavailable", "enabled": True, "docker_available": False,
                "image_available": False, "detail": "Docker daemon is not reachable."}
    try:
        inspected = run(["docker", "image", "inspect", image],
                        capture_output=True, text=True, timeout=3, check=False, shell=False)
    except (OSError, subprocess.SubprocessError):
        inspected = None
    if inspected is None or inspected.returncode != 0:
        return {"status": "image_missing", "enabled": True, "docker_available": True,
                "image_available": False, "detail": "Pinned image is not present locally; automatic pulls are disabled."}
    return {"status": "ready", "enabled": True, "docker_available": True,
            "image_available": True, "detail": "Docker and the pinned image are available. No code was executed."}
