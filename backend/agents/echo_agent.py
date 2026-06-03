from __future__ import annotations

from agents import AgentContext, AgentResult, BaseAgent, register_agent


@register_agent

class EchoAgent(BaseAgent):
    description = "Echo request payload"
    name = "echo"
    async def run(self, context: AgentContext) -> AgentResult:
        return AgentResult(success=True, data={"echo": context.request_params}, message="success")
