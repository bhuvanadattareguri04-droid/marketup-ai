"""Application configuration loaded from environment variables."""

from functools import lru_cache
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from backend/ or project root if present
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
load_dotenv(BACKEND_DIR / ".env")
load_dotenv(PROJECT_ROOT / ".env")


class Settings:
    """Centralized settings for MarketUp AI."""

    def __init__(self) -> None:
        self.app_name: str = os.getenv("APP_NAME", "MarketUp AI")
        self.app_env: str = os.getenv("APP_ENV", "development")
        self.host: str = os.getenv("HOST", "127.0.0.1")
        self.port: int = int(os.getenv("PORT", "8000"))

        self.mongodb_uri: str = os.getenv("MONGODB_URI", "").strip()
        self.mongodb_db_name: str = os.getenv("MONGODB_DB_NAME", "marketup_ai").strip()

        self.jwt_secret: str = os.getenv(
            "JWT_SECRET", "marketup-ai-dev-secret-change-in-production"
        )
        self.jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
        self.jwt_expires_minutes: int = int(os.getenv("JWT_EXPIRES_MINUTES", "1440"))

        self.groq_api_key: str = os.getenv("GROQ_API_KEY", "").strip()
        self.groq_model: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
        self.groq_vision_model: str = os.getenv(
            "GROQ_VISION_MODEL", "qwen/qwen3.8-27b"
        ).strip()
        self.groq_timeout_seconds: float = float(
            os.getenv("GROQ_TIMEOUT_SECONDS", "45")
        )

        raw_origins = os.getenv("CORS_ORIGINS", "*").strip()
        if raw_origins == "*":
            self.cors_origins: list[str] = ["*"]
        else:
            self.cors_origins = [
                origin.strip() for origin in raw_origins.split(",") if origin.strip()
            ]

    @property
    def is_mongodb_configured(self) -> bool:
        return bool(
            self.mongodb_uri
            and "<username>" not in self.mongodb_uri
            and "<password>" not in self.mongodb_uri
        )

    @property
    def is_groq_configured(self) -> bool:
        return bool(
            self.groq_api_key
            and self.groq_api_key != "gsk_your_groq_api_key_here"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
