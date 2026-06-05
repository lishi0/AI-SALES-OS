from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select

from models import Lead
from repositories.base_repository import BaseRepository
from schemas.lead import LeadCreate, LeadUpdate


class LeadRepository(BaseRepository[Lead]):
    async def get_by_id(self, lead_id: int) -> Lead | None:
        result = await self._session.execute(select(Lead).where(Lead.id == lead_id))
        return result.scalar_one_or_none()

    async def get_all(self, *, owner_id: uuid.UUID | None = None) -> list[Lead]:
        statement = select(Lead).order_by(Lead.id.desc())
        if owner_id is not None:
            statement = statement.where(Lead.owner_id == owner_id)
        result = await self._session.execute(statement)
        return list(result.scalars().all())

    async def create(self, payload: LeadCreate) -> Lead:
        lead = Lead(**payload.model_dump())
        return await self.save(lead)

    async def update(self, lead: Lead, payload: LeadUpdate) -> Lead:
        update_data = payload.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(lead, field, value)
        return await self.save(lead)

    async def save_lead(self, lead: Lead) -> Lead:
        return await self.save(lead)

    async def update_automation_fields(
        self,
        lead: Lead,
        *,
        score: int | None = None,
        need_analysis_summary: str | None = None,
        need_analysis_result: dict[str, Any] | None = None,
    ) -> Lead:
        if score is not None:
            lead.score = score
        if need_analysis_summary is not None:
            lead.need_analysis_summary = need_analysis_summary
        if need_analysis_result is not None:
            lead.need_analysis_result = need_analysis_result
        return await self.save(lead)

    async def delete(self, lead: Lead) -> None:
        await self.delete_instance(lead)
