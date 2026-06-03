from __future__ import annotations

from sqlalchemy import select

from models import Contact
from repositories.base_repository import BaseRepository
from schemas.contact import ContactCreate, ContactUpdate


class ContactRepository(BaseRepository[Contact]):
    async def get_by_id(self, contact_id: int) -> Contact | None:
        result = await self._session.execute(select(Contact).where(Contact.id == contact_id))
        return result.scalar_one_or_none()

    async def get_all(self) -> list[Contact]:
        result = await self._session.execute(select(Contact).order_by(Contact.id.desc()))
        return list(result.scalars().all())

    async def create(self, payload: ContactCreate) -> Contact:
        contact = Contact(**payload.model_dump())
        return await self.save(contact)

    async def update(self, contact: Contact, payload: ContactUpdate) -> Contact:
        update_data = payload.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(contact, field, value)
        return await self.save(contact)

    async def delete(self, contact: Contact) -> None:
        await self.delete_instance(contact)
