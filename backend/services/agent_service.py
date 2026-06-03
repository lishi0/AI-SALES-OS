from __future__ import annotations

from agents.base import AgentContext, AgentResult
from agents.registry import agent_registry
from core.exceptions import NotFoundError


class AgentService:
    def list_agents(self) -> list[str]:
        return agent_registry.list()

    async def run_agent(self, name: str, input_data: dict[str, object]) -> AgentResult:
        normalized_name = self._normalize_name(name)
        agent = agent_registry.get(normalized_name)
        if agent is None:
            raise NotFoundError("agent not found")
        context = AgentContext(request_params=input_data)
        return await agent.run(context)

    def _normalize_name(self, name: str) -> str:
        return name.strip().replace("-", "_")
