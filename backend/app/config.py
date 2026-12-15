import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./nebula.db"
    app_password: str = "change-me"
    token_secret: str = "change-me-too"
    mcp_api_key: str = "change-me-mcp"
    mcp_url: str = ""
    groq_api_key: str = ""
    groq_model_strong: str = "llama-3.3-70b-versatile"
    groq_model_fast: str = "llama-3.1-8b-instant"
    tavily_api_key: str = ""
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"
    cors_origins: list[str] = ["http://localhost:3000"]
    daily_token_cap: int = 300000

    @property
    def mcp_endpoint(self) -> str:
        """Where the agent reaches its own MCP server (loopback on the platform's PORT by default)."""
        return self.mcp_url or f"http://127.0.0.1:{os.getenv('PORT', '8000')}/mcp"


@lru_cache
def get_settings() -> Settings:
    return Settings()
