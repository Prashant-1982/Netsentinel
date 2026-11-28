"""
Centralized application configuration.

All configuration is loaded from environment variables (via a .env file in
development). Nothing here should ever contain a real secret - see
.env.example for the template developers should copy to .env.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- App ---
    APP_NAME: str = "NetSentinel"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # --- Security ---
    SECRET_KEY: str = "insecure-dev-key-change-me"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    ALGORITHM: str = "HS256"

    # --- Database ---
    DATABASE_URL: str = "sqlite:///./netsentinel.db"

    # --- Default admin bootstrap ---
    DEFAULT_ADMIN_USERNAME: str = "admin"
    DEFAULT_ADMIN_PASSWORD: str = "change-me-now"

    # --- Monitoring thresholds (all configurable at runtime via /api/settings too) ---
    MONITOR_INTERVAL_SECONDS: int = 30
    LATENCY_WARNING_MS: int = 100
    LATENCY_CRITICAL_MS: int = 300
    PACKET_LOSS_WARNING_PCT: float = 2.0
    PACKET_LOSS_CRITICAL_PCT: float = 15.0
    NETWORK_RANGE: str = "192.168.1.0/24"

    # --- AI Assistant (provider-agnostic; pick one via AI_PROVIDER) ---
    AI_PROVIDER: str = "groq"  # "groq" | "anthropic"

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"

    ANTHROPIC_API_KEY: str = ""
    AI_MODEL: str = "claude-sonnet-4-6"

    # --- Demo mode ---
    DEMO_MODE: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def ai_configured(self) -> bool:
        """Whether the currently-selected AI provider has a key set. Used for graceful fallback."""
        if self.AI_PROVIDER == "groq":
            return bool(self.GROQ_API_KEY.strip())
        if self.AI_PROVIDER == "anthropic":
            return bool(self.ANTHROPIC_API_KEY.strip())
        return False

    @property
    def active_ai_model(self) -> str:
        """The model name for whichever provider is active - for display in Settings/system status."""
        if self.AI_PROVIDER == "groq":
            return self.GROQ_MODEL
        return self.AI_MODEL


@lru_cache
def get_settings() -> Settings:
    """Settings are cached so we parse the environment only once per process."""
    return Settings()
