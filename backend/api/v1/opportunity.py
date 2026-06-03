from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from repositories import OpportunityRepository
from schemas.common import ResponseModel
from schemas.opportunity import OpportunityCreate, OpportunityResponse, OpportunityUpdate
from services import OpportunityService


router = APIRouter(prefix="/opportunities", tags=["opportunities"])


def get_opportunity_service(db: Annotated[AsyncSession, Depends(get_db)]) -> OpportunityService:
    return OpportunityService(OpportunityRepository(db))


@router.get("", response_model=ResponseModel[list[OpportunityResponse]])
async def get_all_opportunities(
    service: Annotated[OpportunityService, Depends(get_opportunity_service)],
) -> ResponseModel[list[OpportunityResponse]]:
    opportunities = await service.get_all()
    data = [OpportunityResponse.model_validate(opportunity) for opportunity in opportunities]
    return ResponseModel.ok(data)


@router.get("/{opportunity_id}", response_model=ResponseModel[OpportunityResponse])
async def get_opportunity_by_id(
    opportunity_id: int,
    service: Annotated[OpportunityService, Depends(get_opportunity_service)],
) -> ResponseModel[OpportunityResponse]:
    opportunity = await service.get_by_id(opportunity_id)
    return ResponseModel.ok(OpportunityResponse.model_validate(opportunity))


@router.post("", response_model=ResponseModel[OpportunityResponse])
async def create_opportunity(
    payload: OpportunityCreate,
    service: Annotated[OpportunityService, Depends(get_opportunity_service)],
) -> ResponseModel[OpportunityResponse]:
    opportunity = await service.create(payload)
    return ResponseModel.ok(OpportunityResponse.model_validate(opportunity))


@router.put("/{opportunity_id}", response_model=ResponseModel[OpportunityResponse])
async def update_opportunity(
    opportunity_id: int,
    payload: OpportunityUpdate,
    service: Annotated[OpportunityService, Depends(get_opportunity_service)],
) -> ResponseModel[OpportunityResponse]:
    opportunity = await service.update(opportunity_id, payload)
    return ResponseModel.ok(OpportunityResponse.model_validate(opportunity))


@router.delete("/{opportunity_id}", response_model=ResponseModel[dict[str, object]])
async def delete_opportunity(
    opportunity_id: int,
    service: Annotated[OpportunityService, Depends(get_opportunity_service)],
) -> ResponseModel[dict[str, object]]:
    await service.delete(opportunity_id)
    return ResponseModel.empty_ok("opportunity deleted")
