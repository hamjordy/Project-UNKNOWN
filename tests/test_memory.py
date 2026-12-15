from uuid import uuid4

from fastapi.testclient import TestClient

from unknown_core.main import app


def test_memory_can_be_saved_retrieved_and_searched():
    unique = uuid4().hex
    payload = {
        "category": "project_note",
        "title": f"Memory test {unique}",
        "content": "UNKNOWN moet bronnen en betrouwbaarheid bewaren.",
        "source": "pytest:test_memory",
        "trust_level": "user_provided",
        "tags": ["unknown", "memory"],
    }
    with TestClient(app) as client:
        created = client.post("/memory", json=payload)
        assert created.status_code == 200
        item = created.json()
        assert item["trust_level"] == "user_provided"
        assert item["source"] == "pytest:test_memory"

        fetched = client.get(f"/memory/{item['memory_id']}")
        assert fetched.status_code == 200
        assert fetched.json()["memory_id"] == item["memory_id"]

        results = client.get("/memory", params={"q": unique, "category": "project_note"})
        assert results.status_code == 200
        assert len(results.json()) == 1
        assert results.json()[0]["memory_id"] == item["memory_id"]


def test_memory_missing_item_returns_404():
    with TestClient(app) as client:
        response = client.get("/memory/not-a-real-memory-id")
    assert response.status_code == 404


def test_memory_rejects_invalid_search_limit():
    with TestClient(app) as client:
        response = client.get("/memory", params={"limit": 0})
    assert response.status_code == 400
