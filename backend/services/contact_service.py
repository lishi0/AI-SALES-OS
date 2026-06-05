from __future__ import annotations

from core.exceptions import BadRequestError, NotFoundError
from models import Contact
from repositories import ContactRepository
from schemas.common import BatchItemResult, BatchOperationResponse
from schemas.contact import ContactCreate, ContactUpdate


class ContactService:
    def __init__(self, repo: ContactRepository) -> None:
        self._repo = repo

    async def get_by_id(self, contact_id: int) -> Contact:
        contact = await self._repo.get_by_id(contact_id)
        if contact is None:
            raise NotFoundError("contact not found")
        return contact

    async def get_all(self) -> list[Contact]:
        return await self._repo.get_all()

    async def create(self, payload: ContactCreate) -> Contact:
        return await self._repo.create(payload)

    async def update(self, contact_id: int, payload: ContactUpdate) -> Contact:
        contact = await self._repo.get_by_id(contact_id)
        if contact is None:
            raise NotFoundError("contact not found")

        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            raise BadRequestError("no fields to update")

        return await self._repo.update(contact, payload)

    async def delete(self, contact_id: int) -> None:
        contact = await self._repo.get_by_id(contact_id)
        if contact is None:
            raise NotFoundError("contact not found")
        await self._repo.delete(contact)

    async def batch_delete(self, contact_ids: list[int]) -> BatchOperationResponse:
        items: list[BatchItemResult] = []
        for contact_id in contact_ids:
            try:
                await self.delete(contact_id)
            except Exception as exc:  # noqa: BLE001
                items.append(BatchItemResult(item_id=str(contact_id), success=False, message=str(exc)))
            else:
                items.append(BatchItemResult(item_id=str(contact_id), success=True, message="contact deleted"))
        return BatchOperationResponse.from_results(items)

    async def batch_update_company(self, contact_ids: list[int], *, company_id: int | None) -> BatchOperationResponse:
        items: list[BatchItemResult] = []
        payload = ContactUpdate(company_id=company_id)
        for contact_id in contact_ids:
            try:
                await self.update(contact_id, payload)
            except Exception as exc:  # noqa: BLE001
                items.append(BatchItemResult(item_id=str(contact_id), success=False, message=str(exc)))
            else:
                items.append(BatchItemResult(item_id=str(contact_id), success=True, message="company updated"))
        return BatchOperationResponse.from_results(items)
