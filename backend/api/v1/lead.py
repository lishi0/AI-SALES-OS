from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_user
from core.database import get_db
from models import User
from repositories import LeadRepository, UserRepository
from schemas.common import BatchOperationResponse, ResponseModel
from schemas.lead import (
    LeadAssignOwnerRequest,
    LeadBatchAssignOwnerRequest,
    LeadBatchDeleteRequest,
    LeadBatchStatusRequest,
    LeadCreate,
    LeadResponse,
    LeadUpdate,
)
from services import LeadService


router = APIRouter(prefix="/leads", tags=["leads"])


def get_lead_service(db: Annotated[AsyncSession, Depends(get_db)]) -> LeadService:
    return LeadService(LeadRepository(db), UserRepository(db))


@router.get("", response_model=ResponseModel[list[LeadResponse]])
async def get_all_leads(
    service: Annotated[LeadService, Depends(get_lead_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResponseModel[list[LeadResponse]]:
    leads = await service.get_all(current_user=current_user)
    data = [LeadResponse.model_validate(lead) for lead in leads]
    return ResponseModel.ok(data)


@router.get("/{lead_id}", response_model=ResponseModel[LeadResponse])
async def get_lead_by_id(
    lead_id: int,
    service: Annotated[LeadService, Depends(get_lead_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResponseModel[LeadResponse]:
    lead = await service.get_by_id(lead_id, current_user=current_user)
    return ResponseModel.ok(LeadResponse.model_validate(lead))


@router.post("", response_model=ResponseModel[LeadResponse])
async def create_lead(
    payload: LeadCreate,
    service: Annotated[LeadService, Depends(get_lead_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResponseModel[LeadResponse]:
    lead = await service.create(payload, current_user=current_user)
    return ResponseModel.ok(LeadResponse.model_validate(lead))


@router.put("/{lead_id}", response_model=ResponseModel[LeadResponse])
async def update_lead(
    lead_id: int,
    payload: LeadUpdate,
    service: Annotated[LeadService, Depends(get_lead_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResponseModel[LeadResponse]:
    lead = await service.update(lead_id, payload, current_user=current_user)
    return ResponseModel.ok(LeadResponse.model_validate(lead))


@router.post("/{lead_id}/assign-owner", response_model=ResponseModel[LeadResponse])
async def assign_lead_owner(
    lead_id: int,
    payload: LeadAssignOwnerRequest,
    service: Annotated[LeadService, Depends(get_lead_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResponseModel[LeadResponse]:
    lead = await service.assign_owner(lead_id, payload, current_user=current_user)
    return ResponseModel.ok(LeadResponse.model_validate(lead))


@router.delete("/{lead_id}", response_model=ResponseModel[dict[str, object]])
async def delete_lead(
    lead_id: int,
    service: Annotated[LeadService, Depends(get_lead_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResponseModel[dict[str, object]]:
    await service.delete(lead_id, current_user=current_user)
    return ResponseModel.empty_ok("lead deleted")


@router.post("/batch/delete", response_model=ResponseModel[BatchOperationResponse])
async def batch_delete_leads(
    payload: LeadBatchDeleteRequest,
    service: Annotated[LeadService, Depends(get_lead_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResponseModel[BatchOperationResponse]:
    result = await service.batch_delete(payload.lead_ids, current_user=current_user)
    return ResponseModel.ok(result)


@router.post("/batch/assign-owner", response_model=ResponseModel[BatchOperationResponse])
async def batch_assign_lead_owner(
    payload: LeadBatchAssignOwnerRequest,
    service: Annotated[LeadService, Depends(get_lead_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResponseModel[BatchOperationResponse]:
    result = await service.batch_assign_owner(
        payload.lead_ids,
        owner_id=payload.owner_id,
        current_user=current_user,
    )
    return ResponseModel.ok(result)


@router.post("/batch/status", response_model=ResponseModel[BatchOperationResponse])
async def batch_update_lead_status(
    payload: LeadBatchStatusRequest,
    service: Annotated[LeadService, Depends(get_lead_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResponseModel[BatchOperationResponse]:
    result = await service.batch_update_status(payload.lead_ids, status=payload.status, current_user=current_user)
    return ResponseModel.ok(result)
