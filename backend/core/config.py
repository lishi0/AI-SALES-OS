from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="AI-SALES-OS", alias="APP_NAME")
    env: Literal["local", "dev", "prod"] = Field(default="local", alias="APP_ENV")
    host: str = Field(default="0.0.0.0", alias="APP_HOST")
    port: int = Field(default=8000, alias="APP_PORT")
    log_level: str = Field(default="info", alias="LOG_LEVEL")

    api_prefix: str = Field(default="/api", alias="API_PREFIX")
    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")

    database_url: str = Field(alias="DATABASE_URL")
    sqlalchemy_echo: bool = Field(default=False, alias="SQLALCHEMY_ECHO")

    redis_url: str = Field(default="redis://redis:6379/0", alias="REDIS_URL")

    celery_broker_url: str = Field(default="redis://redis:6379/1", alias="CELERY_BROKER_URL")
    celery_result_backend: str = Field(default="redis://redis:6379/2", alias="CELERY_RESULT_BACKEND")
    celery_task_soft_time_limit: int = Field(default=240, alias="CELERY_TASK_SOFT_TIME_LIMIT")
    celery_task_time_limit: int = Field(default=300, alias="CELERY_TASK_TIME_LIMIT")
    celery_task_max_retries: int = Field(default=3, alias="CELERY_TASK_MAX_RETRIES")
    celery_task_retry_delay_seconds: int = Field(default=60, alias="CELERY_TASK_RETRY_DELAY_SECONDS")

    smtp_host: str = Field(default="", alias="SMTP_HOST")
    smtp_port: int = Field(default=587, alias="SMTP_PORT")
    smtp_username: str = Field(default="", alias="SMTP_USERNAME")
    smtp_password: str = Field(default="", alias="SMTP_PASSWORD")
    smtp_use_tls: bool = Field(default=True, alias="SMTP_USE_TLS")
    smtp_from_email: str = Field(default="", alias="SMTP_FROM_EMAIL")

    ai_search_provider: Literal["mock", "api"] = Field(default="mock", alias="AI_SEARCH_PROVIDER")
    ai_search_api_base_url: str = Field(default="", alias="AI_SEARCH_API_BASE_URL")
    ai_search_api_key: str = Field(default="", alias="AI_SEARCH_API_KEY")

    llm_provider: Literal["openai", "anthropic", "gemini"] = Field(default="openai", alias="LLM_PROVIDER")
    embedding_provider: str = Field(default="", alias="EMBEDDING_PROVIDER")
    llm_timeout_seconds: int = Field(default=60, alias="LLM_TIMEOUT_SECONDS")
    llm_max_retries: int = Field(default=3, alias="LLM_MAX_RETRIES")
    llm_retry_delay_seconds: float = Field(default=1.0, alias="LLM_RETRY_DELAY_SECONDS")

    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_base_url: str = Field(default="", alias="OPENAI_BASE_URL")
    openai_chat_model: str = Field(default="gpt-4o-mini", alias="OPENAI_CHAT_MODEL")
    openai_embedding_model: str = Field(default="text-embedding-3-small", alias="OPENAI_EMBEDDING_MODEL")

    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    anthropic_base_url: str = Field(default="https://api.anthropic.com", alias="ANTHROPIC_BASE_URL")
    anthropic_chat_model: str = Field(default="claude-3-5-sonnet-latest", alias="ANTHROPIC_CHAT_MODEL")

    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_base_url: str = Field(
        default="https://generativelanguage.googleapis.com/v1beta",
        alias="GEMINI_BASE_URL",
    )
    gemini_chat_model: str = Field(default="gemini-1.5-flash", alias="GEMINI_CHAT_MODEL")
    gemini_embedding_model: str = Field(default="gemini-embedding-001", alias="GEMINI_EMBEDDING_MODEL")

    knowledge_base_dir: str = Field(default="backend/data/knowledge", alias="KNOWLEDGE_BASE_DIR")
    rag_index_name: str = Field(default="default", alias="RAG_INDEX_NAME")
    rag_chunk_size: int = Field(default=800, alias="RAG_CHUNK_SIZE")
    rag_chunk_overlap: int = Field(default=120, alias="RAG_CHUNK_OVERLAP")
    rag_keyword_weight: float = Field(default=0.35, alias="RAG_KEYWORD_WEIGHT")
    rag_semantic_weight: float = Field(default=0.65, alias="RAG_SEMANTIC_WEIGHT")
    rag_top_k: int = Field(default=5, alias="RAG_TOP_K")
    event_bus_max_retries: int = Field(default=3, alias="EVENT_BUS_MAX_RETRIES")
    event_bus_retry_delay_seconds: float = Field(default=1.0, alias="EVENT_BUS_RETRY_DELAY_SECONDS")
    lead_workflow_enabled: bool = Field(default=True, alias="LEAD_WORKFLOW_ENABLED")
    lead_workflow_score_threshold: int = Field(default=70, alias="LEAD_WORKFLOW_SCORE_THRESHOLD")
    lead_workflow_auto_need_analysis: bool = Field(default=True, alias="LEAD_WORKFLOW_AUTO_NEED_ANALYSIS")
    lead_workflow_auto_send_email: bool = Field(default=True, alias="LEAD_WORKFLOW_AUTO_SEND_EMAIL")
    lead_workflow_email_scene: str = Field(default="", alias="LEAD_WORKFLOW_EMAIL_SCENE")

    def get_async_database_url(self) -> str:
        url = self.database_url
        if url.startswith("postgresql+asyncpg://"):
            return url
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
