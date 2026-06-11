from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="AI-SALES-OS", alias="APP_NAME")
    env: Literal["local", "dev", "prod"] = Field(default="local", alias="APP_ENV")
    host: str = Field(default="0.0.0.0", alias="APP_HOST")
    port: int = Field(default=8000, alias="APP_PORT")
    log_level: str = Field(default="info", alias="LOG_LEVEL")

    api_prefix: str = Field(default="/api", alias="API_PREFIX")
    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")
    auth_session_ttl_hours: int = Field(default=168, alias="AUTH_SESSION_TTL_HOURS")
    admin_username: str = Field(default="", alias="ADMIN_USERNAME")
    admin_password: str = Field(default="", alias="ADMIN_PASSWORD")
    admin_email: str = Field(default="", alias="ADMIN_EMAIL")
    admin_full_name: str = Field(default="系统管理员", alias="ADMIN_FULL_NAME")
    admin_accounts: list[dict[str, str]] = Field(default_factory=list, alias="ADMIN_ACCOUNTS")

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

    ai_search_provider: Literal["mock", "hybrid", "api"] = Field(default="hybrid", alias="AI_SEARCH_PROVIDER")
    ai_search_api_base_url: str = Field(default="", alias="AI_SEARCH_API_BASE_URL")
    ai_search_api_key: str = Field(default="", alias="AI_SEARCH_API_KEY")
    ai_search_web_provider: Literal["none", "brave", "serpapi", "firecrawl"] = Field(
        default="none",
        alias="AI_SEARCH_WEB_PROVIDER",
    )
    ai_search_web_api_key: str = Field(default="", alias="AI_SEARCH_WEB_API_KEY")
    ai_search_web_base_url: str = Field(default="", alias="AI_SEARCH_WEB_BASE_URL")
    ai_search_include_mock: bool = Field(default=False, alias="AI_SEARCH_INCLUDE_MOCK")
    ai_search_data_dir: str = Field(
        default=str(PROJECT_ROOT / "backend" / "data" / "external_search"),
        alias="AI_SEARCH_DATA_DIR",
    )
    ai_search_min_confidence: int = Field(default=55, alias="AI_SEARCH_MIN_CONFIDENCE")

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

    knowledge_base_dir: str = Field(
        default=str(PROJECT_ROOT / "backend" / "data" / "knowledge"),
        alias="KNOWLEDGE_BASE_DIR",
    )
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

    @field_validator("knowledge_base_dir", mode="before")
    @classmethod
    def normalize_knowledge_base_dir(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        normalized = value.strip()
        if not normalized:
            return str(PROJECT_ROOT / "backend" / "data" / "knowledge")
        path = Path(normalized)
        if path.is_absolute():
            return str(path)
        return str((PROJECT_ROOT / path).resolve())

    @field_validator("ai_search_data_dir", mode="before")
    @classmethod
    def normalize_ai_search_data_dir(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        normalized = value.strip()
        if not normalized:
            return str(PROJECT_ROOT / "backend" / "data" / "external_search")
        path = Path(normalized)
        if path.is_absolute():
            return str(path)
        return str((PROJECT_ROOT / path).resolve())

    @field_validator("admin_accounts", mode="before")
    @classmethod
    def normalize_admin_accounts(cls, value: object) -> object:
        if value in (None, ""):
            return []
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            parsed = json.loads(raw)
            if not isinstance(parsed, list):
                raise ValueError("ADMIN_ACCOUNTS must be a JSON array")
            normalized: list[dict[str, str]] = []
            for item in parsed:
                if not isinstance(item, dict):
                    raise ValueError("Each admin account must be an object")
                normalized.append({str(k): "" if v is None else str(v).strip() for k, v in item.items()})
            return normalized
        return value

    def get_admin_accounts(self) -> list[dict[str, str]]:
        accounts: list[dict[str, str]] = []

        if self.admin_username.strip() and self.admin_password and self.admin_email.strip():
            accounts.append(
                {
                    "username": self.admin_username.strip(),
                    "password": self.admin_password,
                    "email": self.admin_email.strip().lower(),
                    "full_name": self.admin_full_name.strip() or self.admin_username.strip(),
                }
            )

        for item in self.admin_accounts:
            username = item.get("username", "").strip()
            password = item.get("password", "")
            email = item.get("email", "").strip().lower()
            if not username or not password or not email:
                continue
            accounts.append(
                {
                    "username": username,
                    "password": password,
                    "email": email,
                    "full_name": item.get("full_name", "").strip() or username,
                }
            )

        unique_accounts: list[dict[str, str]] = []
        seen_usernames: set[str] = set()
        for item in accounts:
            username = item["username"]
            if username in seen_usernames:
                continue
            if self.env == "prod" and self._is_weak_admin_password(item["password"]):
                raise ValueError(f"weak admin password is not allowed in prod for user: {username}")
            seen_usernames.add(username)
            unique_accounts.append(item)

        return unique_accounts

    @staticmethod
    def _is_weak_admin_password(password: str) -> bool:
        normalized = password.strip()
        weak_passwords = {
            "",
            "00000000",
            "12345678",
            "password",
            "admin",
            "admin123",
            "changeme",
        }
        lowered = normalized.lower()
        return (
            len(normalized) < 12
            or lowered in weak_passwords
            or "change-this" in lowered
            or "replace-with" in lowered
        )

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
