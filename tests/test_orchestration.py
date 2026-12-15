from fastapi.testclient import TestClient

from unknown_core.main import app


def _create_task(client):
    response = client.post("/tasks", json={"objective": "Test taaklevenscyclus", "context": "pytest"})
    assert response.status_code == 200
    return response.json()


def test_agent_registry_is_available():
    with TestClient(app) as client:
        response = client.get("/agents")
    assert response.status_code == 200
    ids = {agent["agent_id"] for agent in response.json()}
    assert {"unknown.core", "unknown.discovery", "unknown.lab"} <= ids


def test_task_is_planned_and_persisted():
    with TestClient(app) as client:
        task = _create_task(client)
        assert task["status"] == "planned"
        assert [step["step_id"] for step in task["steps"]] == [
            "understand", "decompose", "risk_review", "proposal"
        ]
        fetched = client.get(f"/tasks/{task['task_id']}")
        assert fetched.status_code == 200
        assert fetched.json()["task_id"] == task["task_id"]


def test_task_steps_follow_controlled_lifecycle():
    with TestClient(app) as client:
        task = _create_task(client)
        task_id = task["task_id"]

        started = client.patch(
            f"/tasks/{task_id}/steps/understand", json={"status": "in_progress"}
        )
        assert started.status_code == 200
        assert started.json()["status"] == "in_progress"

        completed = client.patch(
            f"/tasks/{task_id}/steps/understand", json={"status": "completed"}
        )
        assert completed.status_code == 200
        assert completed.json()["steps"][0]["status"] == "completed"


def test_invalid_step_transition_is_rejected():
    with TestClient(app) as client:
        task = _create_task(client)
        response = client.patch(
            f"/tasks/{task['task_id']}/steps/understand", json={"status": "completed"}
        )
        assert response.status_code == 409


def test_unknown_task_or_step_returns_404():
    with TestClient(app) as client:
        response = client.get("/tasks/not-a-real-task")
        assert response.status_code == 404
        response = client.patch(
            "/tasks/not-a-real-task/steps/understand", json={"status": "in_progress"}
        )
        assert response.status_code == 404
