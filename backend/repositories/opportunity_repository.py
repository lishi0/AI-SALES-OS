from __future__ import annotations

from sqlalchemy import select

from models import Opportunity
from repositories.base_repository import BaseRepository
from schemas.opportunity import OpportunityCreate, OpportunityUpdate


class OpportunityRepository(BaseRepository[Opportunity]):
    async def get_by_id(self, opportunity_id: int) -> Opportunity | None:
        result = await self._session.execute(select(Opportunity).where(Opportunity.id == opportunity_id))
        return result.scalar_one_or_none()

    async def get_all(self) -> list[Opportunity]:
        result = await self._session.execute(select(Opportunity).order_by(Opportunity.id.desc()))
        return list(result.scalars().all())

    async def create(self, payload: OpportunityCreate) -> Opportunity:
        opportunity = Opportunity(**payload.model_dump())
        return await self.save(opportunity)

    async def update(self, opportunity: Opportunity, payload: OpportunityUpdate) -> Opportunity:
        update_data = payload.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(opportunity, field, value)
        return await self.save(opportunity)

    async def delete(self, opportunity: Opportunity) -> None:
        await self.delete_instance(opportunity)
