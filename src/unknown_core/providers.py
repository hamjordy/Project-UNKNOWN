"""Pluggable text-generation providers. Model output is data, never an action."""

from dataclasses import dataclass

import httpx

from .config import settings


class ProviderNotConfigured(RuntimeError):
    pass


@dataclass(frozen=True)
class ProviderInfo:
    provider: str
    model: str
    base_url: str
    configured: bool


class AIProvider:
    def __init__(self, *, transport: httpx.AsyncBaseTransport | None = None):
        self.transport = transport

    def info(self) -> ProviderInfo:
        configured = settings.ai_provider != "disabled" and bool(settings.ai_model)
        if settings.ai_provider == "openai_compatible":
            configured = configured and bool(settings.ai_api_key)
        return ProviderInfo(settings.ai_provider, settings.ai_model, settings.ai_base_url, configured)

    async def generate(self, prompt: str) -> str:
        info = self.info()
        if not info.configured:
            raise ProviderNotConfigured("No AI provider configured. Set UNKNOWN_AI_PROVIDER and provider settings.")
        if info.provider == "ollama":
            url = f"{info.base_url.rstrip('/')}/api/generate"
            payload = {"model": info.model, "prompt": prompt, "stream": False}
            headers = {}
        elif info.provider == "openai_compatible":
            url = f"{info.base_url.rstrip('/')}/v1/chat/completions"
            payload = {"model": info.model, "messages": [{"role": "user", "content": prompt}], "stream": False}
            headers = {"Authorization": f"Bearer {settings.ai_api_key}"}
        else:
            raise ProviderNotConfigured("AI provider is disabled.")

        async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds, transport=self.transport) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
        if info.provider == "ollama":
            output = data.get("response")
        else:
            choices = data.get("choices") or []
            output = choices[0].get("message", {}).get("content") if choices else None
        if not isinstance(output, str) or not output.strip():
            raise ValueError("AI provider returned an empty or invalid response")
        return output.strip()


provider = AIProvider()
