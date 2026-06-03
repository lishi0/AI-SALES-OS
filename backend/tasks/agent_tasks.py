from __future__ import annotations

import asyncio
from typing import Any

import agents.lead_scoring  # noqa: F401
import agents.need_analysis  # noqa: F401
from celery import Task

from core.config import settings
from core.exceptions import AppException
from tasks.celery_app import celery_app


def _run_async(coro: Any) -> Any:
    return asyncio.run(coro)


def _task_options() -> dict[str, Any]:
    return {
        "bind": True,
        "autoretry_for": (Exception,),
        "dont_autoretry_for": (AppException, ValueError, TypeError),
        "retry_backoff": True,
        "retry_jitter": True,
        "retry_kwargs": {"max_retries": settings.celery_task_max_retries},
        "soft_time_limit": settings.celery_task_soft_time_limit,
        "time_limit": settings.celery_task_time_limit,
    }


@celery_app.task(name="agent.run_lead_scoring", **_task_options())
def run_lead_scoring_task(self: Task, lead: dict[str, Any]) -> dict[str, Any]:
    from services.agent_service import AgentService

    service = AgentService()
    result = _run_async(service.run_agent("lead_scoring", {"lead": lead}))
    return result.model_dump()


@celery_app.task(name="agent.run_need_analysis", **_task_options())
def run_need_analysis_task(self: Task, conversation: dict[str, Any] | list[Any] | str) -> dict[str, Any]:
    from services.agent_service import AgentService

    payload: dict[str, Any]
    if isinstance(conversation, dict):
        payload = conversation
    else:
        payload = {"conversation": conversation}

    service = AgentService()
    result = _run_async(service.run_agent("need_analysis", payload))
    return result.model_dump()
