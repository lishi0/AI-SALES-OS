from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from repositories import CompanyRepository, ContactRepository, LeadRepository, OpportunityRepository
from schemas.common import ResponseModel
from schemas.customer_search import CustomerSearchRequest, CustomerSearchResponse
from services import CustomerSearchService


router = APIRouter(prefix="/customer-search", tags=["customer-search"])


def get_customer_search_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CustomerSearchService:
    return CustomerSearchService(
        company_repo=CompanyRepository(db),
        contact_repo=ContactRepository(db),
        lead_repo=LeadRepository(db),
        opportunity_repo=OpportunityRepository(db),
    )


@router.post("/query", response_model=ResponseModel[CustomerSearchResponse])
async def search_customers(
    payload: CustomerSearchRequest,
    service: Annotated[CustomerSearchService, Depends(get_customer_search_service)],
) -> ResponseModel[CustomerSearchResponse]:
    result = await service.query(payload)
    return ResponseModel.ok(result)
