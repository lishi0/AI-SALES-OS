from __future__ import annotations

from fastapi import APIRouter

from api.v1.activity import router as activity_router
from api.v1.ai_search import router as ai_search_router
from api.v1.company import router as company_router
from api.v1.contact import router as contact_router
from api.v1.customer_search import router as customer_search_router
from api.v1.endpoints.agents import router as agents_router
from api.v1.endpoints.health import router as health_router
from api.v1.endpoints.users import router as users_router
from api.v1.knowledge import router as knowledge_router
from api.v1.lead import router as lead_router
from api.v1.opportunity import router as opportunity_router


router = APIRouter()
router.include_router(ai_search_router)
router.include_router(health_router)
router.include_router(users_router)
router.include_router(agents_router)
router.include_router(knowledge_router)
router.include_router(customer_search_router)
router.include_router(company_router)
router.include_router(contact_router)
router.include_router(lead_router)
router.include_router(opportunity_router)
router.include_router(activity_router)
