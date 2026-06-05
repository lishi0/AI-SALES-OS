from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from repositories import CompanyRepository
from schemas.common import BatchOperationResponse, ResponseModel
from schemas.company import CompanyBatchDeleteRequest, CompanyCreate, CompanyResponse, CompanyUpdate
from services import CompanyService


router = APIRouter(prefix="/companies", tags=["companies"])


def get_company_service(db: Annotated[AsyncSession, Depends(get_db)]) -> CompanyService:
    return CompanyService(CompanyRepository(db))


@router.get("", response_model=ResponseModel[list[CompanyResponse]])
async def get_all_companies(
    service: Annotated[CompanyService, Depends(get_company_service)],
) -> ResponseModel[list[CompanyResponse]]:
    companies = await service.get_all()
    data = [CompanyResponse.model_validate(company) for company in companies]
    return ResponseModel.ok(data)


@router.get("/{company_id}", response_model=ResponseModel[CompanyResponse])
async def get_company_by_id(
    company_id: int,
    service: Annotated[CompanyService, Depends(get_company_service)],
) -> ResponseModel[CompanyResponse]:
    company = await service.get_by_id(company_id)
    return ResponseModel.ok(CompanyResponse.model_validate(company))


@router.post("", response_model=ResponseModel[CompanyResponse])
async def create_company(
    payload: CompanyCreate,
    service: Annotated[CompanyService, Depends(get_company_service)],
) -> ResponseModel[CompanyResponse]:
    company = await service.create(payload)
    return ResponseModel.ok(CompanyResponse.model_validate(company))


@router.put("/{company_id}", response_model=ResponseModel[CompanyResponse])
async def update_company(
    company_id: int,
    payload: CompanyUpdate,
    service: Annotated[CompanyService, Depends(get_company_service)],
) -> ResponseModel[CompanyResponse]:
    company = await service.update(company_id, payload)
    return ResponseModel.ok(CompanyResponse.model_validate(company))


@router.delete("/{company_id}", response_model=ResponseModel[dict[str, object]])
async def delete_company(
    company_id: int,
    service: Annotated[CompanyService, Depends(get_company_service)],
) -> ResponseModel[dict[str, object]]:
    await service.delete(company_id)
    return ResponseModel.empty_ok("company deleted")


@router.post("/batch/delete", response_model=ResponseModel[BatchOperationResponse])
async def batch_delete_companies(
    payload: CompanyBatchDeleteRequest,
    service: Annotated[CompanyService, Depends(get_company_service)],
) -> ResponseModel[BatchOperationResponse]:
    result = await service.batch_delete(payload.company_ids)
    return ResponseModel.ok(result)
