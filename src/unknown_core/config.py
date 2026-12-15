from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="UNKNOWN_",
        extra="ignore",
    )

    env: str = "development"
    host: str = "127.0.0.1"
    port: int = 8765
    database_path: str = "./data/unknown_local.db"
    cloud_database_url: str = ""
    allow_external_actions: bool = False


settings = Settings()
