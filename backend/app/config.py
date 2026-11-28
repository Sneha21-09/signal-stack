from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    database_url: str = "sqlite:///./signal_stack.db"
    ai_provider: str = "ollama"  # ollama | openai | anthropic | none
    ai_timeout: float = 180
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-5-5"
    crawler_user_agent: str = "SignalStackBot/1.0 (+research crawler; respects robots.txt)"
    crawl_min_interval: float = 1.5
    crawl_timeout: float = 15
    crawl_max_bytes: int = 2_000_000
    scheduler_enabled: bool = True
    cors_origins: str = "http://localhost:3000"
    upload_dir: str = "./uploads"


@lru_cache
def get_settings() -> Settings:
    return Settings()
