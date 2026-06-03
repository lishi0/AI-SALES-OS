from __future__ import annotations

from agents.base import AgentResult
from fastapi import APIRouter

from schemas.common import ResponseModel
from services import AgentService


router = APIRouter(prefix="/agents", tags=["agents"])
_service = AgentService()


@router.get("", response_model=ResponseModel[list[str]])
async def list_agents() -> ResponseModel[list[str]]:
    return ResponseModel.ok(_service.list_agents())


@router.post("/{name}:run", response_model=ResponseModel[AgentResult])
async def run_agent(name: str, payload: dict[str, object]) -> ResponseModel[AgentResult]:
    data = await _service.run_agent(name, payload)
    return ResponseModel.ok(data)


@router.post("/{name}", response_model=ResponseModel[AgentResult])
async def run_agent_compat(name: str, payload: dict[str, object]) -> ResponseModel[AgentResult]:
    data = await _service.run_agent(name, payload)
    return ResponseModel.ok(data)
