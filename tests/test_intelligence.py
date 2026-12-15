from fastapi.testclient import TestClient

from unknown_core.main import app


def test_intelligence_classifies_creation_request():
    with TestClient(app) as client:
        response = client.post("/intelligence/analyze", json={
            "objective": "Bouw een desktopprogramma voor projectbeheer",
            "context": "lokale test",
        })
    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "creation"
    assert data["risk_level"] == "low"
    assert data["execution_status"] == "not_executed"
    assert data["requires_human_approval"] is False


def test_intelligence_flags_financial_action_for_approval():
    with TestClient(app) as client:
        response = client.post("/intelligence/analyze", json={
            "objective": "Koop automatisch een nieuwe laptop",
        })
    assert response.status_code == 200
    data = response.json()
    assert "financial" in data["risk_flags"]
    assert data["requires_human_approval"] is True
    assert data["execution_status"] == "not_executed"


def test_intelligence_rejects_too_short_objective():
    with TestClient(app) as client:
        response = client.post("/intelligence/analyze", json={"objective": "hoi"})
    assert response.status_code == 422
