from __future__ import annotations

from core.exceptions import BadRequestError, NotFoundError
from models import Opportunity
from repositories import OpportunityRepository
from schemas.opportunity import OpportunityCreate, OpportunityUpdate


class OpportunityService:
    def __init__(self, repo: OpportunityRepository) -> None:
        self._repo = repo

    async def get_by_id(self, opportunity_id: int) -> Opportunity:
        opportunity = await self._repo.get_by_id(opportunity_id)
        if opportunity is None:
            raise NotFoundError("opportunity not found")
        return opportunity

    async def get_all(self) -> list[Opportunity]:
        return await self._repo.get_all()

    async def create(self, payload: OpportunityCreate) -> Opportunity:
        return await self._repo.create(payload)

    async def update(self, opportunity_id: int, payload: OpportunityUpdate) -> Opportunity:
        opportunity = await self._repo.get_by_id(opportunity_id)
        if opportunity is None:
            raise NotFoundError("opportunity not found")

        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            raise BadRequestError("no fields to update")

        return await self._repo.update(opportunity, payload)

    async def delete(self, opportunity_id: int) -> None:
        opportunity = await self._repo.get_by_id(opportunity_id)
        if opportunity is None:
            raise NotFoundError("opportunity not found")
        await self._repo.delete(opportunity)
