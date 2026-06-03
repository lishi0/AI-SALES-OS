from __future__ import annotations

from typing import TypeVar

from agents.base import AgentContext, AgentResult, BaseAgent


AgentType = TypeVar("AgentType", bound=BaseAgent)


class AgentRegistry:
    """Agent 注册中心单例，负责注册与检索系统内所有 Agent。"""

    _instance: "AgentRegistry | None" = None

    def __new__(cls) -> "AgentRegistry":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._agents = {}
        return cls._instance

    def register(self, agent: BaseAgent) -> BaseAgent:
        """注册 Agent 实例并按名称存储。"""

        if not isinstance(agent, BaseAgent):
            raise TypeError("agent must inherit from BaseAgent")
        if not agent.name:
            raise ValueError("agent name cannot be empty")
        self._agents[agent.name] = agent
        return agent

    def get(self, name: str) -> BaseAgent | None:
        """按名称获取已注册 Agent。"""

        return self._agents.get(name)

    def list(self) -> list[str]:
        """返回当前已注册 Agent 名称列表。"""

        return sorted(self._agents.keys())

    async def run(self, name: str, context: AgentContext) -> AgentResult:
        """执行指定 Agent。"""

        agent = self.get(name)
        if agent is None:
            raise KeyError(f"agent not found: {name}")
        return await agent.run(context)


def register_agent(agent_cls: type[AgentType]) -> type[AgentType]:
    """类装饰器：实例化 Agent 并自动注册到注册中心。"""

    agent_registry.register(agent_cls())
    return agent_cls


agent_registry = AgentRegistry()
