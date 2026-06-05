from __future__ import annotations

from datetime import date
from typing import Any
from uuid import UUID

from pydantic import Field

from events.base_event import BaseEvent


class LeadCreatedEvent(BaseEvent):
    """线索创建事件。"""

    lead_id: int = Field(description="线索ID")
    name: str = Field(description="线索名称")
    email: str = Field(default="", description="线索邮箱")
    phone: str = Field(default="", description="线索电话")
    source: str = Field(default="", description="线索来源")
    status: str = Field(default="", description="线索状态")
    owner_id: UUID | None = Field(default=None, description="负责人用户ID")
    owner_name: str = Field(default="", description="负责人")
    score: int = Field(default=0, ge=0, le=100, description="线索当前分数")
    company_id: int | None = Field(default=None, description="关联公司ID")
    contact_id: int | None = Field(default=None, description="关联联系人ID")
    lead_payload: dict[str, Any] = Field(default_factory=dict, description="完整线索载荷")

    @classmethod
    def event_name(cls) -> str:
        return "lead.created"


class LeadScoredEvent(BaseEvent):
    """线索评分事件。"""

    lead_id: int = Field(description="线索ID")
    score: int = Field(ge=0, le=100, description="评分结果")
    grade: str = Field(default="", description="评分等级")
    reasons: list[str] = Field(default_factory=list, description="评分理由")

    @classmethod
    def event_name(cls) -> str:
        return "lead.scored"


class OpportunityCreatedEvent(BaseEvent):
    """商机创建事件。"""

    opportunity_id: int = Field(description="商机ID")
    name: str = Field(description="商机名称")
    amount: float | None = Field(default=None, description="商机金额")
    stage: str = Field(default="", description="商机阶段")
    probability: int | None = Field(default=None, ge=0, le=100, description="赢单概率")
    close_date: date | None = Field(default=None, description="预计成交日期")
    lead_id: int | None = Field(default=None, description="关联线索ID")
    company_id: int | None = Field(default=None, description="关联公司ID")

    @classmethod
    def event_name(cls) -> str:
        return "opportunity.created"
