from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="UNKNOWN_", extra="ignore")

    env: str = "development"
    host: str = "127.0.0.1"
    port: int = 8765
    database_path: str = "./data/unknown_local.db"
    cloud_database_url: str = ""
    allow_external_actions: bool = False
    enable_local_actions: bool = False
    workspace_path: str = "./workspace"
    enable_sandbox: bool = False
    sandbox_image: str = ""
    ai_provider: Literal["disabled", "ollama", "openai_compatible"] = "disabled"
    ai_base_url: str = "http://127.0.0.1:11434"
    ai_model: str = "llama3.2"
    ai_api_key: str = ""
    ai_timeout_seconds: float = 45.0


settings = Settings()
