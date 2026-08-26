from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    base_url: str = ""
    api_key: str = ""
    model: str = "gpt-4o"
    redis_url: str = "redis://localhost:6379/0"
    database_url: str = "postgresql+asyncpg://agent:agent@localhost:5432/agent"
    max_iterations: int = 10
    memory_top_k: int = 5
    session_ttl: int = 86400
    embedding_model: str = "text-embedding-3-small"
    skills_dir: str = "skills/examples"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
