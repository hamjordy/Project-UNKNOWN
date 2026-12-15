# UNKNOWN AI Provider Engine

The provider layer is opt-in and disabled by default. It supports:

- **Ollama** on the local machine (default base URL: `http://127.0.0.1:11434`).
- **OpenAI-compatible chat completions** endpoints, including compatible hosted services.

Configure these values in a local `.env` file (never commit secrets):

- `UNKNOWN_AI_PROVIDER=disabled|ollama|openai_compatible`
- `UNKNOWN_AI_BASE_URL`
- `UNKNOWN_AI_MODEL`
- `UNKNOWN_AI_API_KEY` (required only for `openai_compatible`)
- `UNKNOWN_AI_TIMEOUT_SECONDS=45`

Endpoints:

- `GET /ai/provider` reports configuration without exposing credentials.
- `POST /ai/generate` accepts a prompt and returns generated text.

Generated text is treated as untrusted data. This layer does not run code, invoke tools, change permissions, or perform external actions. Those capabilities require separate policy checks and explicit approval workflows. The provider endpoint is intended for local development; put authenticated access and TLS in front of it before exposing it beyond localhost.
