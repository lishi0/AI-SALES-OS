from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from repositories import ActivityRepository
from schemas.activity import ActivityCreate, ActivityResponse, ActivityUpdate
from schemas.common import ResponseModel
from services import ActivityService


router = APIRouter(prefix="/activities", tags=["activities"])


def get_activity_service(db: Annotated[AsyncSession, Depends(get_db)]) -> ActivityService:
    return ActivityService(ActivityRepository(db))


@router.get("", response_model=ResponseModel[list[ActivityResponse]])
async def get_all_activities(
    service: Annotated[ActivityService, Depends(get_activity_service)],
) -> ResponseModel[list[ActivityResponse]]:
    activities = await service.get_all()
    data = [ActivityResponse.model_validate(activity) for activity in activities]
    return ResponseModel.ok(data)


@router.get("/{activity_id}", response_model=ResponseModel[ActivityResponse])
async def get_activity_by_id(
    activity_id: int,
    service: Annotated[ActivityService, Depends(get_activity_service)],
) -> ResponseModel[ActivityResponse]:
    activity = await service.get_by_id(activity_id)
    return ResponseModel.ok(ActivityResponse.model_validate(activity))


@router.post("", response_model=ResponseModel[ActivityResponse])
async def create_activity(
    payload: ActivityCreate,
    service: Annotated[ActivityService, Depends(get_activity_service)],
) -> ResponseModel[ActivityResponse]:
    activity = await service.create(payload)
    return ResponseModel.ok(ActivityResponse.model_validate(activity))


@router.put("/{activity_id}", response_model=ResponseModel[ActivityResponse])
async def update_activity(
    activity_id: int,
    payload: ActivityUpdate,
    service: Annotated[ActivityService, Depends(get_activity_service)],
) -> ResponseModel[ActivityResponse]:
    activity = await service.update(activity_id, payload)
    return ResponseModel.ok(ActivityResponse.model_validate(activity))


@router.delete("/{activity_id}", response_model=ResponseModel[dict[str, object]])
async def delete_activity(
    activity_id: int,
    service: Annotated[ActivityService, Depends(get_activity_service)],
) -> ResponseModel[dict[str, object]]:
    await service.delete(activity_id)
    return ResponseModel.empty_ok("activity deleted")
