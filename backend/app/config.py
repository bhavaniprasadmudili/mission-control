from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./dev.db"
    secret_key: str
    cors_origins: str = "http://localhost:5173"
    max_upload_mb: int = 10
    access_token_minutes: int = 60 * 24 * 14
    default_timezone: str = "Asia/Kolkata"
    cron_token: str = ""

    llm_providers: str = "gemini,groq,openrouter,ollama"
    llm_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    openrouter_api_key: str = ""
    openrouter_model: str = "meta-llama/llama-3.3-70b-instruct:free"
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    ai_daily_budget: int = 3

    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = "mailto:you@example.com"

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
