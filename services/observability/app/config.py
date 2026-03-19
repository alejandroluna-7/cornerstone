from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://telemetry:telemetry_secret@localhost:5432/agentic_telemetry"
    app_title: str = "Agentic CI Observability"
    app_version: str = "1.0.0"

    model_config = {"env_file": ".env"}


settings = Settings()
