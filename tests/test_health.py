from fastapi.testclient import TestClient

from unknown_core.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_event_journal_roundtrip():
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
