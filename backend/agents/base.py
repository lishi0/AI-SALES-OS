from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class AgentContext(BaseModel):
    """Agent 运行上下文，承载用户信息、请求参数和知识库引用。"""

    user_info: dict[str, Any] = Field(default_factory=dict)
    request_params: dict[str, Any] = Field(default_factory=dict)
    knowledge_refs: list[str] = Field(default_factory=list)


class AgentResult(BaseModel):
    """Agent 标准返回结果。"""

    success: bool
    data: dict[str, Any] = Field(default_factory=dict)
    message: str = "success"


class BaseAgent(ABC):
    """所有 Agent 的抽象基类。"""

    name: str
    description: str

    @abstractmethod
    async def run(self, context: AgentContext) -> AgentResult:
        """执行 Agent 主逻辑并返回标准结果。"""

        raise NotImplementedError
