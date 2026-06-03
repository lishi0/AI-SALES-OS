from __future__ import annotations

import asyncio
import base64
from pathlib import Path
from typing import Any

from celery import Task

from core.exceptions import BadRequestError
from llm import LLMProviderError
from knowledge.ingestion import KnowledgeIngestionService
from tasks.celery_app import celery_app


def _run_async(coro: Any) -> Any:
    return asyncio.run(coro)


def _task_options() -> dict[str, Any]:
    from core.config import settings

    return {
        "bind": True,
        "autoretry_for": (OSError, RuntimeError, LLMProviderError),
        "dont_autoretry_for": (BadRequestError, ValueError, TypeError),
        "retry_backoff": True,
        "retry_jitter": True,
        "retry_kwargs": {"max_retries": settings.celery_task_max_retries},
        "soft_time_limit": settings.celery_task_soft_time_limit,
        "time_limit": settings.celery_task_time_limit,
    }


@celery_app.task(name="knowledge.process_document", **_task_options())
def process_document_task(
    self: Task,
    *,
    file_name: str,
    content_base64: str | None = None,
    file_path: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not file_name.strip():
        raise BadRequestError("file_name is required")
    if not content_base64 and not file_path:
        raise BadRequestError("content_base64 or file_path is required")

    if content_base64:
        content = base64.b64decode(content_base64)
    else:
        resolved_path = Path(file_path or "")
        if not resolved_path.exists():
            raise BadRequestError("file_path does not exist")
        content = resolved_path.read_bytes()

    service = KnowledgeIngestionService()
    result = _run_async(service.ingest_document(file_name=file_name, content=content, metadata=metadata))
    return {
        "document_id": result.document_id,
        "file_name": result.file_name,
        "file_type": result.file_type,
        "chunk_count": result.chunk_count,
        "chunk_ids": result.chunk_ids,
        "metadata": result.metadata,
    }
