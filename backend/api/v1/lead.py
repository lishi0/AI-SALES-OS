from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from repositories import LeadRepository
from schemas.common import ResponseModel
from schemas.lead import LeadCreate, LeadResponse, LeadUpdate
from services import LeadService


router = APIRouter(prefix="/leads", tags=["leads"])


def get_lead_service(db: Annotated[AsyncSession, Depends(get_db)]) -> LeadService:
    return LeadService(LeadRepository(db))


@router.get("", response_model=ResponseModel[list[LeadResponse]])
async def get_all_leads(
    service: Annotated[LeadService, Depends(get_lead_service)],
) -> ResponseModel[list[LeadResponse]]:
    leads = await service.get_all()
    data = [LeadResponse.model_validate(lead) for lead in leads]
    return ResponseModel.ok(data)


@router.get("/{lead_id}", response_model=ResponseModel[LeadResponse])
async def get_lead_by_id(
    lead_id: int,
    service: Annotated[LeadService, Depends(get_lead_service)],
) -> ResponseModel[LeadResponse]:
    lead = await service.get_by_id(lead_id)
    return ResponseModel.ok(LeadResponse.model_validate(lead))


@router.post("", response_model=ResponseModel[LeadResponse])
async def create_lead(
    payload: LeadCreate,
    service: Annotated[LeadService, Depends(get_lead_service)],
) -> ResponseModel[LeadResponse]:
    lead = await service.create(payload)
    return ResponseModel.ok(LeadResponse.model_validate(lead))


@router.put("/{lead_id}", response_model=ResponseModel[LeadResponse])
async def update_lead(
    lead_id: int,
    payload: LeadUpdate,
    service: Annotated[LeadService, Depends(get_lead_service)],
) -> ResponseModel[LeadResponse]:
    lead = await service.update(lead_id, payload)
    return ResponseModel.ok(LeadResponse.model_validate(lead))


@router.delete("/{lead_id}", response_model=ResponseModel[dict[str, object]])
async def delete_lead(
    lead_id: int,
    service: Annotated[LeadService, Depends(get_lead_service)],
) -> ResponseModel[dict[str, object]]:
    await service.delete(lead_id)
    return ResponseModel.empty_ok("lead deleted")
