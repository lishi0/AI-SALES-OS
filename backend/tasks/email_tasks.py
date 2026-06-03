from __future__ import annotations

import smtplib
from email.message import EmailMessage
from typing import Any

from celery import Task

from core.config import settings
from tasks.celery_app import celery_app


def _task_options() -> dict[str, Any]:
    return {
        "bind": True,
        "autoretry_for": (smtplib.SMTPException, TimeoutError, OSError),
        "dont_autoretry_for": (ValueError,),
        "retry_backoff": True,
        "retry_jitter": True,
        "retry_kwargs": {"max_retries": settings.celery_task_max_retries},
        "soft_time_limit": settings.celery_task_soft_time_limit,
        "time_limit": settings.celery_task_time_limit,
    }


@celery_app.task(name="email.send_email", **_task_options())
def send_email_task(
    self: Task,
    *,
    to_email: str,
    subject: str,
    body: str,
    html_body: str | None = None,
) -> dict[str, Any]:
    if not to_email.strip():
        raise ValueError("to_email is required")
    if not subject.strip():
        raise ValueError("subject is required")
    if not body.strip() and not (html_body or "").strip():
        raise ValueError("email body is required")

    if not settings.smtp_host.strip():
        return {
            "status": "mocked",
            "delivery_mode": "mock",
            "to_email": to_email,
            "subject": subject,
            "message": "SMTP is not configured; email sending is skipped in mock mode",
        }

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.smtp_from_email.strip() or settings.smtp_username.strip()
    message["To"] = to_email
    message.set_content(body or "")
    if html_body and html_body.strip():
        message.add_alternative(html_body, subtype="html")

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=settings.celery_task_soft_time_limit) as server:
        if settings.smtp_use_tls:
            server.starttls()
        if settings.smtp_username.strip():
            server.login(settings.smtp_username, settings.smtp_password)
        server.send_message(message)

    return {
        "status": "sent",
        "delivery_mode": "smtp",
        "to_email": to_email,
        "subject": subject,
        "from_email": message["From"],
    }
