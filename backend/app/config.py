"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # LLM Configuration
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Search API Keys
    tavily_api_key: str = ""
    google_factcheck_api_key: str = ""

    # Database
    database_url: str = "sqlite+aiosqlite:///./fakenews.db"

    # Application Settings
    debug: bool = True
    rate_limit_per_day: int = 30
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Verification Settings
    max_claims_per_request: int = 10
    max_search_results_per_claim: int = 15
    max_evidence_sources_per_claim: int = 8
    confidence_threshold_for_re_search: float = 0.4
    max_re_search_iterations: int = 2

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
