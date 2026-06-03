from __future__ import annotations

from core.exceptions import BadRequestError, NotFoundError
from models import Activity
from repositories import ActivityRepository
from schemas.activity import ActivityCreate, ActivityUpdate


class ActivityService:
    def __init__(self, repo: ActivityRepository) -> None:
        self._repo = repo

    async def get_by_id(self, activity_id: int) -> Activity:
        activity = await self._repo.get_by_id(activity_id)
        if activity is None:
            raise NotFoundError("activity not found")
        return activity

    async def get_all(self) -> list[Activity]:
        return await self._repo.get_all()

    async def create(self, payload: ActivityCreate) -> Activity:
        return await self._repo.create(payload)

    async def update(self, activity_id: int, payload: ActivityUpdate) -> Activity:
        activity = await self._repo.get_by_id(activity_id)
        if activity is None:
            raise NotFoundError("activity not found")

        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            raise BadRequestError("no fields to update")

        return await self._repo.update(activity, payload)

    async def delete(self, activity_id: int) -> None:
        activity = await self._repo.get_by_id(activity_id)
        if activity is None:
            raise NotFoundError("activity not found")
        await self._repo.delete(activity)
