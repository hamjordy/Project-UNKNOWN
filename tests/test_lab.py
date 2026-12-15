from fastapi.testclient import TestClient
from unknown_core.main import app


def _draft(client, content, path="module.py"):
    response = client.post("/creator/drafts", json={"name":"Lab fixture","purpose":"Validate this draft without executing it","files":[{"path":path,"content":content}]})
    assert response.status_code == 200
    return response.json()["draft_id"]


def test_lab_validates_python_and_persists_result():
    with TestClient(app) as client:
        draft_id = _draft(client, "def answer():\n    return 42\n")
        response = client.post(f"/lab/drafts/{draft_id}/validate")
        result = response.json()
        assert response.status_code == 200
        assert result["result"] == "passed"
        assert result["execution_status"] == "not_executed"
        assert client.get(f"/lab/runs/{result['run_id']}").json()["draft_id"] == draft_id


def test_lab_reports_invalid_python_without_execution():
    with TestClient(app) as client:
        draft_id = _draft(client, "def broken(:\n    pass\n")
        result = client.post(f"/lab/drafts/{draft_id}/validate").json()
        assert result["result"] == "failed"
        assert result["error_count"] == 1
        assert result["execution_status"] == "not_executed"


def test_lab_validates_json_and_toml():
    with TestClient(app) as client:
        json_id = _draft(client, '{"valid": true}', "settings.json")
        toml_id = _draft(client, 'name = "unknown"', "settings.toml")
        assert client.post(f"/lab/drafts/{json_id}/validate").json()["result"] == "passed"
        assert client.post(f"/lab/drafts/{toml_id}/validate").json()["result"] == "passed"


def test_lab_unknown_draft_and_run_return_404():
    with TestClient(app) as client:
        assert client.post("/lab/drafts/missing/validate").status_code == 404
        assert client.get("/lab/runs/missing").status_code == 404
