import pytest
from fastapi.testclient import TestClient

from unknown_core.main import app


@pytest.fixture()
def client():
    # Entering the context runs FastAPI's lifespan and initializes SQLite.
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_event_journal_roundtrip(client):
    created = client.post(
        "/events",
        json={
            "event_type": "phase1.test",
            "summary": "Foundation API test event",
            "source": "pytest",
        },
    )
    assert created.status_code == 200
    assert created.json()["event_type"] == "phase1.test"

    listed = client.get("/events?limit=10")
    assert listed.status_code == 200
    assert any(
        event["summary"] == "Foundation API test event"
        for event in listed.json()
    )
