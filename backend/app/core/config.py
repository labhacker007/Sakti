from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyUrl


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Database
    database_url: str = "sqlite:///./orion.db"

    # Security
    secret_key: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # CORS
    cors_origins: str = "http://localhost:3000"

    # GenAI
    genai_provider: str = "ollama"
    ollama_base_url: AnyUrl | None = None
    ollama_model: str | None = None
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Scheduler
    enable_automation_scheduler: bool = True


settings = Settings()
