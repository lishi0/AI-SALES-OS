from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_user
from core.database import get_db
from models import User
from repositories import CompanyRepository, ContactRepository, LeadRepository, OpportunityRepository, UserRepository
from schemas.ai_search import (
    AISearchAddToCRMRequest,
    AISearchAddToCRMResponse,
    AISearchBatchAddToCRMRequest,
    AISearchRequest,
    AISearchResponse,
    AISearchVerificationResponse,
    AISearchVerifyRequest,
)
from schemas.common import BatchOperationResponse, ResponseModel
from services import AISearchService, CustomerSearchService, KnowledgeService, LeadService


router = APIRouter(prefix="/ai-search", tags=["ai-search"])


def get_ai_search_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AISearchService:
    company_repo = CompanyRepository(db)
    contact_repo = ContactRepository(db)
    lead_repo = LeadRepository(db)
    opportunity_repo = OpportunityRepository(db)
    customer_search_service = CustomerSearchService(
        company_repo=company_repo,
        contact_repo=contact_repo,
        lead_repo=lead_repo,
        opportunity_repo=opportunity_repo,
    )
    return AISearchService(
        customer_search_service=customer_search_service,
        knowledge_service=KnowledgeService(),
        company_repo=company_repo,
        contact_repo=contact_repo,
        lead_repo=lead_repo,
        lead_service=LeadService(lead_repo, UserRepository(db)),
    )


@router.post("/query", response_model=ResponseModel[AISearchResponse])
async def run_ai_search(
    payload: AISearchRequest,
    service: Annotated[AISearchService, Depends(get_ai_search_service)],
) -> ResponseModel[AISearchResponse]:
    result = await service.query(payload)
    return ResponseModel.ok(result)


@router.post("/verify", response_model=ResponseModel[AISearchVerificationResponse])
async def verify_ai_search_result(
    payload: AISearchVerifyRequest,
    service: Annotated[AISearchService, Depends(get_ai_search_service)],
) -> ResponseModel[AISearchVerificationResponse]:
    result = await service.verify_external_company(payload.company, query=payload.query)
    return ResponseModel.ok(result)


@router.post("/add-to-crm", response_model=ResponseModel[AISearchAddToCRMResponse])
async def add_ai_search_result_to_crm(
    payload: AISearchAddToCRMRequest,
    service: Annotated[AISearchService, Depends(get_ai_search_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResponseModel[AISearchAddToCRMResponse]:
    result = await service.add_external_company_to_crm(payload, current_user=current_user)
    return ResponseModel.ok(result)


@router.post("/add-to-crm-batch", response_model=ResponseModel[BatchOperationResponse])
async def batch_add_ai_search_result_to_crm(
    payload: AISearchBatchAddToCRMRequest,
    service: Annotated[AISearchService, Depends(get_ai_search_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ResponseModel[BatchOperationResponse]:
    result = await service.batch_add_external_companies_to_crm(payload, current_user=current_user)
    return ResponseModel.ok(result)
