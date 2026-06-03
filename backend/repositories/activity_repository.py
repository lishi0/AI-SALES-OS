from __future__ import annotations

from sqlalchemy import select

from models import Activity
from repositories.base_repository import BaseRepository
from schemas.activity import ActivityCreate, ActivityUpdate


class ActivityRepository(BaseRepository[Activity]):
    async def get_by_id(self, activity_id: int) -> Activity | None:
        result = await self._session.execute(select(Activity).where(Activity.id == activity_id))
        return result.scalar_one_or_none()

    async def get_all(self) -> list[Activity]:
        result = await self._session.execute(select(Activity).order_by(Activity.id.desc()))
        return list(result.scalars().all())

    async def create(self, payload: ActivityCreate) -> Activity:
        activity = Activity(**payload.model_dump())
        return await self.save(activity)

    async def update(self, activity: Activity, payload: ActivityUpdate) -> Activity:
        update_data = payload.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(activity, field, value)
        return await self.save(activity)

    async def delete(self, activity: Activity) -> None:
        await self.delete_instance(activity)
