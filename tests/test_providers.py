import httpx
import pytest
from fastapi.testclient import TestClient

from unknown_core.config import settings
from unknown_core.main import app
from unknown_core.providers import AIProvider, ProviderNotConfigured


def test_provider_is_disabled_by_default():
    old = settings.ai_provider
    settings.ai_provider = "disabled"
    try:
        assert AIProvider().info().configured is False
        with pytest.raises(ProviderNotConfigured):
            import asyncio
            asyncio.run(AIProvider().generate("hello"))
    finally:
        settings.ai_provider = old


@pytest.mark.asyncio
async def test_ollama_provider_uses_configured_model(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "ollama")
    monkeypatch.setattr(settings, "ai_model", "test-model")
    monkeypatch.setattr(settings, "ai_base_url", "http://ollama.test")

    def handler(request):
        assert request.url.path == "/api/generate"
        assert request.read().decode().find('"test-model"') >= 0
        return httpx.Response(200, json={"response": "  Hallo vanuit lokaal model  "})

    result = await AIProvider(transport=httpx.MockTransport(handler)).generate("Zeg hallo")
    assert result == "Hallo vanuit lokaal model"


def test_openai_compatible_requires_api_key(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "openai_compatible")
    monkeypatch.setattr(settings, "ai_api_key", "")
    assert AIProvider().info().configured is False


def test_ai_api_reports_disabled_provider_without_executing():
    with TestClient(app) as client:
        status = client.get("/ai/provider")
        response = client.post("/ai/generate", json={"prompt": "Maak een plan"})
    assert status.status_code == 200
    assert status.json()["configured"] is False
    assert status.json()["execution_status"] == "not_executed"
    assert response.status_code == 503
