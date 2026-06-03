from __future__ import annotations

from core.exceptions import BadRequestError, NotFoundError
from models import Contact
from repositories import ContactRepository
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
