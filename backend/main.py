from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.v1.router import router as v1_router
from core.config import settings
from core.database import AsyncSessionLocal
from core.exceptions import register_exception_handlers
from repositories import UserRepository, UserSessionRepository
from services import AuthService
from workflows.lead_workflow import lead_workflow

import agents.echo_agent
import agents.email_agent
import agents.lead_scoring
import agents.need_analysis
import agents.research_agent


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(v1_router, prefix=settings.api_v1_prefix)
    register_exception_handlers(app)

    @app.on_event("startup")
    async def _register_workflows() -> None:
        await lead_workflow.register()
        async with AsyncSessionLocal() as session:
            service = AuthService(UserRepository(session), UserSessionRepository(session))
            await service.ensure_seed_admins()

    return app


app = create_app()
