from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import UTC, datetime
from uuid import uuid4

from pydantic import BaseModel, Field


class BaseEvent(BaseModel, ABC):
    """领域事件抽象基类。"""

    event_id: str = Field(default_factory=lambda: str(uuid4()), description="事件唯一标识")
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC), description="事件发生时间")

    @classmethod
    @abstractmethod
    def event_name(cls) -> str:
        """返回事件名称。"""

    @property
    def topic(self) -> str:
        return self.event_name()
