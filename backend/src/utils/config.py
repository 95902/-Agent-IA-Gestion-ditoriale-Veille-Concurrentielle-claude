"""
Configuration Manager - Load and manage application settings

Loads configuration from environment variables and .env file
"""

import os
from typing import Optional, Any
from pathlib import Path
import logging

# Try to load dotenv
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

logger = logging.getLogger(__name__)


class Config:
    """
    Application configuration

    Loads from environment variables with sensible defaults
    """

    # Application
    APP_NAME: str = os.getenv("APP_NAME", "EditorialAIAgent")
    APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
    APP_ENV: str = os.getenv("APP_ENV", "development")
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    # API Server
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    API_WORKERS: int = int(os.getenv("API_WORKERS", "4"))

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///data/database/editorial.db"
    )

    # Redis
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))

    # LLM
    LLM_MODEL_PATH: str = os.getenv(
        "LLM_MODEL_PATH",
        "./models/llm/mistral-7b-instruct.gguf"
    )
    LLM_MODEL_TYPE: str = os.getenv("LLM_MODEL_TYPE", "mistral")
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "2000"))
    LLM_CONTEXT_WINDOW: int = int(os.getenv("LLM_CONTEXT_WINDOW", "4096"))

    # Embeddings
    EMBEDDINGS_MODEL: str = os.getenv(
        "EMBEDDINGS_MODEL",
        "sentence-transformers/all-MiniLM-L6-v2"
    )

    # Stable Diffusion
    SD_MODEL_PATH: str = os.getenv(
        "SD_MODEL_PATH",
        "./models/stable-diffusion/stable-diffusion-v1-5"
    )
    SD_DEVICE: str = os.getenv("SD_DEVICE", "cpu")
    SD_NUM_INFERENCE_STEPS: int = int(os.getenv("SD_NUM_INFERENCE_STEPS", "50"))
    SD_GUIDANCE_SCALE: float = float(os.getenv("SD_GUIDANCE_SCALE", "7.5"))

    # Scraping
    USER_AGENT: str = os.getenv(
        "USER_AGENT",
        "EditorialBot/1.0 (Research; +https://example.com/bot)"
    )
    RATE_LIMIT_MIN_DELAY: float = float(os.getenv("RATE_LIMIT_MIN_DELAY", "1.0"))
    SCRAPING_TIMEOUT: int = int(os.getenv("SCRAPING_TIMEOUT", "30"))

    # NLP
    SPACY_MODEL_FR: str = os.getenv("SPACY_MODEL_FR", "fr_core_news_lg")
    SPACY_MODEL_EN: str = os.getenv("SPACY_MODEL_EN", "en_core_web_lg")
    ORIGINALITY_THRESHOLD: float = float(os.getenv("ORIGINALITY_THRESHOLD", "0.3"))

    # Content
    DEFAULT_ARTICLE_LENGTH: int = int(os.getenv("DEFAULT_ARTICLE_LENGTH", "1200"))
    MIN_ARTICLE_LENGTH: int = int(os.getenv("MIN_ARTICLE_LENGTH", "600"))
    MAX_ARTICLE_LENGTH: int = int(os.getenv("MAX_ARTICLE_LENGTH", "3000"))

    # Legal
    GDPR_ENABLED: bool = os.getenv("GDPR_ENABLED", "true").lower() == "true"
    RESPECT_ROBOTS_TXT: bool = os.getenv("RESPECT_ROBOTS_TXT", "true").lower() == "true"

    # Storage
    STORAGE_ARTICLES_RAW: str = os.getenv("STORAGE_ARTICLES_RAW", "./data/articles_raw")
    STORAGE_ARTICLES_GENERATED: str = os.getenv("STORAGE_ARTICLES_GENERATED", "./data/articles_generated")
    STORAGE_IMAGES: str = os.getenv("STORAGE_IMAGES", "./data/images")
    STORAGE_LOGS: str = os.getenv("STORAGE_LOGS", "./data/logs")

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = os.getenv("LOG_FORMAT", "text")

    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        """Get config value by key"""
        return getattr(cls, key, default)

    @classmethod
    def validate(cls) -> bool:
        """Validate critical configuration"""
        if not cls.RESPECT_ROBOTS_TXT:
            logger.error("RESPECT_ROBOTS_TXT must be true for legal compliance!")
            return False

        return True


# Global config instance
config = Config()


if __name__ == "__main__":
    print("=== CONFIGURATION ===")
    print(f"App Name: {config.APP_NAME}")
    print(f"Environment: {config.APP_ENV}")
    print(f"LLM Model: {config.LLM_MODEL_PATH}")
    print(f"Embeddings Model: {config.EMBEDDINGS_MODEL}")
    print(f"Robots.txt Respect: {config.RESPECT_ROBOTS_TXT}")
