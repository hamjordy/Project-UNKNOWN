from fastapi.testclient import TestClient

from unknown_core.main import app


def test_creator_stores_draft_without_executing_or_writing_files():
    payload = {
        "name": "Example component",
        "purpose": "A small reviewed helper component",
        "files": [{"path": "component.py", "content": "def answer():\\n    return 42\\n"}],
    }
    with TestClient(app) as client:
        created = client.post("/creator/drafts", json=payload)
        assert created.status_code == 200
        draft = created.json()
        assert draft["status"] == "draft"
        assert draft["files"][0]["path"] == "component.py"
        fetched = client.get(f"/creator/drafts/{draft['draft_id']}")
        assert fetched.status_code == 200
        assert fetched.json()["draft_id"] == draft["draft_id"]


def test_creator_rejects_path_traversal():
    payload = {
        "name": "Unsafe component",
        "purpose": "Try to escape the draft directory",
        "files": [{"path": "../outside.py", "content": "print('unsafe')"}],
    }
    with TestClient(app) as client:
        response = client.post("/creator/drafts", json=payload)
    assert response.status_code == 422


def test_creator_rejects_executable_or_unapproved_file_types():
    payload = {
        "name": "Executable",
        "purpose": "Attempt to submit an executable artifact",
        "files": [{"path": "payload.exe", "content": "not really executable"}],
    }
    with TestClient(app) as client:
        response = client.post("/creator/drafts", json=payload)
    assert response.status_code == 422


def test_creator_missing_draft_returns_404():
    with TestClient(app) as client:
        response = client.get("/creator/drafts/not-found")
    assert response.status_code == 404
