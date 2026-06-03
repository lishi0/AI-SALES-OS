from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from repositories import ContactRepository
from schemas.common import ResponseModel
from schemas.contact import ContactCreate, ContactResponse, ContactUpdate
from services import ContactService


router = APIRouter(prefix="/contacts", tags=["contacts"])


def get_contact_service(db: Annotated[AsyncSession, Depends(get_db)]) -> ContactService:
    return ContactService(ContactRepository(db))


@router.get("", response_model=ResponseModel[list[ContactResponse]])
async def get_all_contacts(
    service: Annotated[ContactService, Depends(get_contact_service)],
) -> ResponseModel[list[ContactResponse]]:
    contacts = await service.get_all()
    data = [ContactResponse.model_validate(contact) for contact in contacts]
    return ResponseModel.ok(data)


@router.get("/{contact_id}", response_model=ResponseModel[ContactResponse])
async def get_contact_by_id(
    contact_id: int,
    service: Annotated[ContactService, Depends(get_contact_service)],
) -> ResponseModel[ContactResponse]:
    contact = await service.get_by_id(contact_id)
    return ResponseModel.ok(ContactResponse.model_validate(contact))


@router.post("", response_model=ResponseModel[ContactResponse])
async def create_contact(
    payload: ContactCreate,
    service: Annotated[ContactService, Depends(get_contact_service)],
) -> ResponseModel[ContactResponse]:
    contact = await service.create(payload)
    return ResponseModel.ok(ContactResponse.model_validate(contact))


@router.put("/{contact_id}", response_model=ResponseModel[ContactResponse])
async def update_contact(
    contact_id: int,
    payload: ContactUpdate,
    service: Annotated[ContactService, Depends(get_contact_service)],
) -> ResponseModel[ContactResponse]:
    contact = await service.update(contact_id, payload)
    return ResponseModel.ok(ContactResponse.model_validate(contact))


@router.delete("/{contact_id}", response_model=ResponseModel[dict[str, object]])
async def delete_contact(
    contact_id: int,
    service: Annotated[ContactService, Depends(get_contact_service)],
) -> ResponseModel[dict[str, object]]:
    await service.delete(contact_id)
    return ResponseModel.empty_ok("contact deleted")
