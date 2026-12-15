from fastapi.testclient import TestClient
from unknown_core.main import app


def _proposal(client):
    response = client.post("/evolution/proposals", json={
        "title": "Improve planner traceability",
        "description": "Record decision inputs and outputs for each planning cycle.",
        "rationale": "Auditable traces make failures easier to investigate.",
        "expected_benefit": "Better diagnostics and reproducibility.",
        "risk_level": "low",
    })
    assert response.status_code == 200
    return response.json()["proposal_id"]


def test_proposal_requires_evaluation_and_explicit_review():
    with TestClient(app) as client:
        proposal_id = _proposal(client)
        initial = client.get(f"/evolution/proposals/{proposal_id}").json()
        assert initial["status"] == "pending_review"
        blocked = client.post(f"/evolution/proposals/{proposal_id}/review", json={"approve": True})
        assert blocked.status_code == 409
        evaluated = client.post(f"/evolution/proposals/{proposal_id}/evaluate", json={
            "tests_passed": True, "score": 92, "test_summary": "All isolated checks passed."
        })
        assert evaluated.json()["status"] == "ready_for_approval"
        approved = client.post(f"/evolution/proposals/{proposal_id}/review", json={"approve": True})
        assert approved.json()["status"] == "approved"
        assert "no code was applied" in client.get(f"/evolution/proposals/{proposal_id}/audit").json()[-1]["details"]


def test_failed_evaluation_cannot_be_approved():
    with TestClient(app) as client:
        proposal_id = _proposal(client)
        result = client.post(f"/evolution/proposals/{proposal_id}/evaluate", json={
            "tests_passed": False, "score": 95, "test_summary": "Regression test failed."
        })
        assert result.json()["status"] == "rejected_by_evaluation"
        assert client.post(f"/evolution/proposals/{proposal_id}/review", json={"approve": True}).status_code == 409


def test_evolution_unknown_proposal_returns_404():
    with TestClient(app) as client:
        assert client.get("/evolution/proposals/missing").status_code == 404
