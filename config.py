from __future__ import annotations
from enum import Enum
from typing import Dict, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMBackend(str, Enum):
    OLLAMA = "ollama"
    GROQ = "groq"
    OPENAI = "openai"


class AppEnv(str, Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "NewsBot"
    app_env: AppEnv = AppEnv.DEVELOPMENT
    log_level: str = "INFO"
    log_file: str = "logs/newsbot.log"

    llm_backend: LLMBackend = LLMBackend.OLLAMA

    ollama_base_url: str = "http://localhost:11434"
    ollama_default_model: str = "llama3.2"

    groq_api_key: Optional[str] = None
    groq_model: str = "llama-3.1-8b-instant"

    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o-mini"

    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_device: str = "cpu"

    chroma_persist_dir: str = "./data/chroma"
    chroma_collection: str = "newsbot_articles"

    chunk_size: int = Field(default=2000, gt=0, le=8000)
    chunk_overlap: int = Field(default=200, ge=0)
    top_k: int = Field(default=5, gt=0, le=20)
    max_articles_per_feed: int = Field(default=10, gt=0, le=50)

    request_timeout: int = 8
    max_retries: int = 3
    retry_wait_seconds: float = 1.0

    rss_feeds: Dict[str, str] = {
        "BBC News": "http://feeds.bbci.co.uk/news/rss.xml",
        "Reuters World": "https://feeds.reuters.com/reuters/worldNews",
        "Reuters Tech": "https://feeds.reuters.com/reuters/technologyNews",
        "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml",
        "TechCrunch": "https://techcrunch.com/feed/",
        "The Verge": "https://www.theverge.com/rss/index.xml",
        "Hacker News": "https://hnrss.org/frontpage",
        "Ars Technica": "http://feeds.arstechnica.com/arstechnica/index",
        "NASA": "https://www.nasa.gov/rss/dyn/breaking_news.rss",
        "Science Daily": "https://www.sciencedaily.com/rss/all.xml",
    }

    @field_validator("chunk_overlap")
    @classmethod
    def overlap_less_than_chunk(cls, v: int, info) -> int:
        chunk_size = info.data.get("chunk_size", 2000)
        if v >= chunk_size:
            raise ValueError("chunk_overlap must be less than chunk_size")
        return v

    @property
    def is_production(self) -> bool:
        return self.app_env == AppEnv.PRODUCTION

    @property
    def active_llm_label(self) -> str:
        if self.llm_backend == LLMBackend.OLLAMA:
            return f"Ollama / {self.ollama_default_model}"
        if self.llm_backend == LLMBackend.GROQ:
            return f"Groq / {self.groq_model}"
        return f"OpenAI / {self.openai_model}"


settings = Settings()
