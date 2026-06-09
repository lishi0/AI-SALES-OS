from __future__ import annotations

import uuid

from core.exceptions import BadRequestError, ForbiddenError, NotFoundError
from events import LeadCreatedEvent, event_bus
from models import Lead, User
from repositories import LeadRepository, UserRepository
from schemas.common import BatchItemResult, BatchOperationResponse
from schemas.lead import LeadAssignOwnerRequest, LeadCreate, LeadUpdate


class LeadService:
    def __init__(self, repo: LeadRepository, user_repo: UserRepository | None = None) -> None:
        self._repo = repo
        self._user_repo = user_repo

    async def get_by_id(self, lead_id: int, *, current_user: User | None = None) -> Lead:
        lead = await self._repo.get_by_id(lead_id)
        if lead is None:
            raise NotFoundError("lead not found")
        self._ensure_lead_access(lead, current_user)
        return lead

    async def get_all(self, *, current_user: User | None = None) -> list[Lead]:
        owner_id = None
        if current_user is not None and current_user.role != "admin":
            owner_id = current_user.id
        return await self._repo.get_all(owner_id=owner_id)

    async def create(self, payload: LeadCreate, *, current_user: User | None = None) -> Lead:
        lead_payload = await self._prepare_lead_payload(payload, current_user=current_user)
        lead = await self._repo.create(lead_payload)
        await event_bus.publish(
            LeadCreatedEvent(
                lead_id=lead.id,
                name=lead.name,
                email=lead.email,
                phone=lead.phone,
                source=lead.source,
                status=lead.status,
                owner_id=lead.owner_id,
                owner_name=lead.owner_name,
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
                    "customer_type": lead.customer_type,
                    "application_scenario": lead.application_scenario,
                    "interested_equipment": lead.interested_equipment,
                    "interested_consumables": lead.interested_consumables,
                    "target_market": lead.target_market,
                    "purchase_cycle": lead.purchase_cycle,
                    "sample_required": lead.sample_required,
                    "owner_id": lead.owner_id,
                    "owner_name": lead.owner_name,
                    "score": lead.score,
                    "company_id": lead.company_id,
                    "contact_id": lead.contact_id,
                },
            ),
        )
        return lead

    async def update(self, lead_id: int, payload: LeadUpdate, *, current_user: User | None = None) -> Lead:
        lead = await self.get_by_id(lead_id, current_user=current_user)
        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            raise BadRequestError("no fields to update")

        if current_user is not None and current_user.role != "admin" and "owner_id" in update_data:
            requested_owner_id = update_data.get("owner_id")
            if requested_owner_id != current_user.id:
                raise ForbiddenError("cannot reassign lead owner")

        if "owner_id" in update_data:
            owner = await self._resolve_owner(update_data.get("owner_id"))
            update_data["owner_name"] = self._display_name(owner) if owner is not None else ""
        elif "owner_name" in update_data and current_user is not None and current_user.role != "admin":
            update_data["owner_name"] = lead.owner_name

        payload = LeadUpdate(**update_data)
        return await self._repo.update(lead, payload)

    async def assign_owner(
        self,
        lead_id: int,
        payload: LeadAssignOwnerRequest,
        *,
        current_user: User,
    ) -> Lead:
        if current_user.role != "admin":
            raise ForbiddenError("admin privileges required")

        lead = await self.get_by_id(lead_id, current_user=current_user)
        owner = await self._resolve_owner(payload.owner_id)
        lead.owner_id = owner.id
        lead.owner_name = self._display_name(owner)
        return await self._repo.save_lead(lead)

    async def delete(self, lead_id: int, *, current_user: User | None = None) -> None:
        lead = await self.get_by_id(lead_id, current_user=current_user)
        await self._repo.delete(lead)

    async def batch_delete(self, lead_ids: list[int], *, current_user: User | None = None) -> BatchOperationResponse:
        items: list[BatchItemResult] = []
        for lead_id in lead_ids:
            try:
                await self.delete(lead_id, current_user=current_user)
            except Exception as exc:  # noqa: BLE001
                items.append(BatchItemResult(item_id=str(lead_id), success=False, message=str(exc)))
            else:
                items.append(BatchItemResult(item_id=str(lead_id), success=True, message="lead deleted"))
        return BatchOperationResponse.from_results(items)

    async def batch_assign_owner(
        self,
        lead_ids: list[int],
        *,
        owner_id: uuid.UUID,
        current_user: User,
    ) -> BatchOperationResponse:
        items: list[BatchItemResult] = []
        payload = LeadAssignOwnerRequest(owner_id=owner_id)
        for lead_id in lead_ids:
            try:
                await self.assign_owner(lead_id, payload, current_user=current_user)
            except Exception as exc:  # noqa: BLE001
                items.append(BatchItemResult(item_id=str(lead_id), success=False, message=str(exc)))
            else:
                items.append(BatchItemResult(item_id=str(lead_id), success=True, message="owner assigned"))
        return BatchOperationResponse.from_results(items)

    async def batch_update_status(
        self,
        lead_ids: list[int],
        *,
        status: str,
        current_user: User | None = None,
    ) -> BatchOperationResponse:
        items: list[BatchItemResult] = []
        payload = LeadUpdate(status=status)
        for lead_id in lead_ids:
            try:
                await self.update(lead_id, payload, current_user=current_user)
            except Exception as exc:  # noqa: BLE001
                items.append(BatchItemResult(item_id=str(lead_id), success=False, message=str(exc)))
            else:
                items.append(BatchItemResult(item_id=str(lead_id), success=True, message="status updated"))
        return BatchOperationResponse.from_results(items)

    async def _prepare_lead_payload(self, payload: LeadCreate, *, current_user: User | None) -> LeadCreate:
        data = payload.model_dump()

        owner_id = data.get("owner_id")
        if current_user is not None and current_user.role != "admin":
            if owner_id is not None and owner_id != current_user.id:
                raise ForbiddenError("cannot assign lead to another user")
            owner_id = current_user.id
            data["owner_id"] = owner_id

        owner = await self._resolve_owner(owner_id)
        if owner is not None:
            data["owner_name"] = self._display_name(owner)
        else:
            data["owner_name"] = ""

        return LeadCreate(**data)

    async def _resolve_owner(self, owner_id: uuid.UUID | None) -> User | None:
        if owner_id is None:
            return None
        if self._user_repo is None:
            raise BadRequestError("user repository is required for owner assignment")
        owner = await self._user_repo.get_by_id(owner_id)
        if owner is None:
            raise BadRequestError("owner not found")
        if not owner.is_active:
            raise BadRequestError("owner is inactive")
        return owner

    def _ensure_lead_access(self, lead: Lead, current_user: User | None) -> None:
        if current_user is None or current_user.role == "admin":
            return
        if lead.owner_id != current_user.id:
            raise ForbiddenError("cannot access this lead")

    def _display_name(self, user: User | None) -> str:
        if user is None:
            return ""
        return user.full_name.strip() or user.username
