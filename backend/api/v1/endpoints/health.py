from __future__ import annotations

from fastapi import APIRouter

from schemas.common import ResponseModel
from services import HealthService


router = APIRouter(tags=["health"])
_service = HealthService()


@router.get("/health", response_model=ResponseModel[dict[str, str]])
async def health() -> ResponseModel[dict[str, str]]:
    data = await _service.status()
    return ResponseModel.ok(data)

