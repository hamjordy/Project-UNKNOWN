from fastapi.testclient import TestClient

from unknown_core.main import app


def test_agent_registry_is_available():
    with TestClient(app) as client:
        response = client.get("/agents")
    assert response.status_code == 200
    ids = {agent["agent_id"] for agent in response.json()}
    assert {"unknown.core", "unknown.discovery", "unknown.lab"} <= ids


def test_task_is_planned_and_persisted():
    with TestClient(app) as client:
        created = client.post(
            "/tasks",
            json={"objective": "Onderzoek een nieuwe productfunctie", "context": "pytest"},
        )
        assert created.status_code == 200
        task = created.json()
        assert task["status"] == "planned"
        assert [step["step_id"] for step in task["steps"]] == [
            "understand", "decompose", "risk_review", "proposal"
        ]

        fetched = client.get(f"/tasks/{task['task_id']}")
        assert fetched.status_code == 200
        assert fetched.json()["task_id"] == task["task_id"]


def test_unknown_task_returns_404():
    with TestClient(app) as client:
        response = client.get("/tasks/not-a-real-task")
    assert response.status_code == 404
