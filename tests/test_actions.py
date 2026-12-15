from fastapi.testclient import TestClient

from unknown_core.config import settings
from unknown_core.main import app


def test_action_requires_approval_and_is_executed_once(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "enable_local_actions", True)
    monkeypatch.setattr(settings, "workspace_path", str(tmp_path / "workspaces"))
    with TestClient(app) as client:
        proposal = client.post("/actions/proposals", json={
            "action_type": "create_workspace", "workspace_name": "Research Space"
        })
        assert proposal.status_code == 200
        action_id = proposal.json()["action_id"]
        assert proposal.json()["status"] == "pending_approval"

        blocked = client.post(f"/actions/proposals/{action_id}/execute")
        assert blocked.status_code == 409

        approved = client.post(f"/actions/proposals/{action_id}/review", json={"approve": True})
        assert approved.status_code == 200
        assert approved.json()["status"] == "approved"

        executed = client.post(f"/actions/proposals/{action_id}/execute")
        assert executed.status_code == 200
        assert executed.json()["status"] == "executed"
        assert (tmp_path / "workspaces" / "Research Space").is_dir()

        duplicate = client.post(f"/actions/proposals/{action_id}/execute")
        assert duplicate.status_code == 409
        audit = client.get(f"/actions/proposals/{action_id}/audit")
        assert [entry["event"] for entry in audit.json()] == ["proposed", "approved", "executed"]


def test_action_rejects_traversal_and_unsupported_types():
    with TestClient(app) as client:
        traversal = client.post("/actions/proposals", json={
            "action_type": "create_workspace", "workspace_name": "../outside"
        })
        assert traversal.status_code == 422
        unsupported = client.post("/actions/proposals", json={
            "action_type": "run_shell", "workspace_name": "unsafe"
        })
        assert unsupported.status_code == 422


def test_action_execution_disabled_by_default(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "enable_local_actions", False)
    monkeypatch.setattr(settings, "workspace_path", str(tmp_path / "workspaces"))
    with TestClient(app) as client:
        action = client.post("/actions/proposals", json={
            "action_type": "create_workspace", "workspace_name": "Disabled"
        }).json()
        client.post(f"/actions/proposals/{action['action_id']}/review", json={"approve": True})
        response = client.post(f"/actions/proposals/{action['action_id']}/execute")
        assert response.status_code == 403
        assert not (tmp_path / "workspaces").exists()
