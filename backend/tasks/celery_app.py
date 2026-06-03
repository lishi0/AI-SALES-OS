from __future__ import annotations

from celery import Celery

from core.config import settings


celery_app = Celery(
    "ai_sales_os",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "tasks.system",
        "tasks.agent_tasks",
        "tasks.email_tasks",
        "tasks.knowledge_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    result_backend=settings.celery_result_backend,
    broker_url=settings.celery_broker_url,
    result_expires=86400,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_default_retry_delay=settings.celery_task_retry_delay_seconds,
    task_soft_time_limit=settings.celery_task_soft_time_limit,
    task_time_limit=settings.celery_task_time_limit,
    timezone="Asia/Shanghai",
    enable_utc=True,
)
