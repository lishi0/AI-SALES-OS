from __future__ import annotations

from core.exceptions import BadRequestError, NotFoundError
from events import LeadCreatedEvent, event_bus
from models import Lead
from repositories import LeadRepository
from schemas.lead import LeadCreate, LeadUpdate


class LeadService:
    def __init__(self, repo: LeadRepository) -> None:
        self._repo = repo

    async def get_by_id(self, lead_id: int) -> Lead:
        lead = await self._repo.get_by_id(lead_id)
        if lead is None:
            raise NotFoundError("lead not found")
        return lead

    async def get_all(self) -> list[Lead]:
        return await self._repo.get_all()

    async def create(self, payload: LeadCreate) -> Lead:
        lead = await self._repo.create(payload)
        await event_bus.publish(
            LeadCreatedEvent(
                lead_id=lead.id,
                name=lead.name,
                email=lead.email,
                phone=lead.phone,
                source=lead.source,
                status=lead.status,
                score=lead.score,
                company_id=lead.company_id,
                contact_id=lead.contact_id,
                lead_payload={
                    "id": lead.id,
                    "name": lead.name,
                    "email": lead.email,
                    "phone": lead.phone,
                    "source": lead.source,
                    "status": lead.status,
                    "score": lead.score,
                    "company_id": lead.company_id,
                    "contact_id": lead.contact_id,
                },
            ),
        )
        return lead

    async def update(self, lead_id: int, payload: LeadUpdate) -> Lead:
        lead = await self._repo.get_by_id(lead_id)
        if lead is None:
            raise NotFoundError("lead not found")

        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            raise BadRequestError("no fields to update")

        return await self._repo.update(lead, payload)

    async def delete(self, lead_id: int) -> None:
        lead = await self._repo.get_by_id(lead_id)
        if lead is None:
            raise NotFoundError("lead not found")
        await self._repo.delete(lead)
