from __future__ import annotations

from core.config import settings


class HealthService:
    async def status(self) -> dict[str, str]:
        return {"status": "ok", "app": settings.app_name, "env": settings.env}

