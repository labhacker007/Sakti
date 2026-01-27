from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyUrl


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Runtime environment: development | production | test
    environment: str = "development"

    # Database
    database_url: str = "sqlite:///./sakti.db"

    # Security
    secret_key: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    jwt_issuer: str = "sakti"
    jwt_audience: str = "sakti-web"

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

    # Optional auth features
    enable_saml: bool = False
    enable_totp: bool = False
    enable_registration: bool = False

    # Bootstrap admin (disable in production if using SSO/IAM)
    bootstrap_admin_email: str | None = None
    bootstrap_admin_username: str | None = None
    bootstrap_admin_full_name: str | None = None
    bootstrap_admin_password: str | None = None


settings = Settings()
