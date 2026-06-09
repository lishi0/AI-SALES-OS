from __future__ import annotations

import uuid
from datetime import datetime

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, ConfigDict, Field, field_validator


class LeadBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="线索名称")
    email: str = Field(default="", max_length=320, description="邮箱")
    phone: str = Field(default="", max_length=50, description="手机号")
    source: str = Field(default="", max_length=100, description="线索来源")
    status: str = Field(default="", max_length=100, description="线索状态")
    customer_type: str = Field(default="", max_length=100, description="客户类型")
    application_scenario: str = Field(default="", max_length=255, description="应用场景")
    interested_equipment: str = Field(default="", max_length=255, description="意向设备类型")
    interested_consumables: str = Field(default="", max_length=255, description="意向耗材类型")
    target_market: str = Field(default="", max_length=100, description="目标市场")
    purchase_cycle: str = Field(default="", max_length=100, description="预计采购周期")
    sample_required: bool = Field(default=False, description="是否需要样机打样")
    follow_stage: str = Field(default="", max_length=100, description="跟进阶段")
    competitor_brand: str = Field(default="", max_length=255, description="竞品品牌")
    expected_close_date: str = Field(default="", max_length=50, description="预计成交时间")
    deal_probability: int = Field(default=0, ge=0, le=100, description="成交概率")
    expected_order_amount: int = Field(default=0, ge=0, description="预计订单金额")
    next_action: str = Field(default="", max_length=255, description="下一步动作")
    next_follow_up_at: str = Field(default="", max_length=50, description="下次跟进时间")
    follow_up_task_status: str = Field(default="open", max_length=50, description="跟进任务状态")
    last_follow_up_at: str = Field(default="", max_length=50, description="最近跟进时间")
    last_follow_up_note: str = Field(default="", max_length=500, description="最近跟进备注")
    task_history: list[dict[str, object]] = Field(default_factory=list, description="任务处理历史")
    sample_records: list[dict[str, object]] = Field(default_factory=list, description="打样记录")
    quote_records: list[dict[str, object]] = Field(default_factory=list, description="报价记录")
    owner_id: uuid.UUID | None = Field(default=None, description="负责人用户ID")
    owner_name: str = Field(default="", max_length=255, description="负责人")
    score: int = Field(default=0, ge=0, le=100, description="线索评分")
    company_id: int | None = Field(default=None, description="关联公司ID")
    contact_id: int | None = Field(default=None, description="关联联系人ID")

    @field_validator(
        "name",
        "email",
        "phone",
        "source",
        "status",
        "customer_type",
        "application_scenario",
        "interested_equipment",
        "interested_consumables",
        "target_market",
        "purchase_cycle",
        "follow_stage",
        "competitor_brand",
        "expected_close_date",
        "next_action",
        "next_follow_up_at",
        "follow_up_task_status",
        "last_follow_up_at",
        "last_follow_up_note",
        "owner_name",
        mode="before",
    )
    @classmethod
    def normalize_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not value:
            raise ValueError("name cannot be empty")
        return value

    @field_validator("email")
    @classmethod
    def validate_email_address(cls, value: str) -> str:
        if value:
            try:
                validate_email(value, check_deliverability=False)
            except EmailNotValidError as exc:
                raise ValueError("invalid email format") from exc
        return value

    @field_validator("company_id", "contact_id")
    @classmethod
    def validate_relation_id(cls, value: int | None) -> int | None:
        if value is not None and value <= 0:
            raise ValueError("relation id must be greater than 0")
        return value


class LeadCreate(LeadBase):
    pass


class LeadUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255, description="线索名称")
    email: str | None = Field(default=None, max_length=320, description="邮箱")
    phone: str | None = Field(default=None, max_length=50, description="手机号")
    source: str | None = Field(default=None, max_length=100, description="线索来源")
    status: str | None = Field(default=None, max_length=100, description="线索状态")
    customer_type: str | None = Field(default=None, max_length=100, description="客户类型")
    application_scenario: str | None = Field(default=None, max_length=255, description="应用场景")
    interested_equipment: str | None = Field(default=None, max_length=255, description="意向设备类型")
    interested_consumables: str | None = Field(default=None, max_length=255, description="意向耗材类型")
    target_market: str | None = Field(default=None, max_length=100, description="目标市场")
    purchase_cycle: str | None = Field(default=None, max_length=100, description="预计采购周期")
    sample_required: bool | None = Field(default=None, description="是否需要样机打样")
    follow_stage: str | None = Field(default=None, max_length=100, description="跟进阶段")
    competitor_brand: str | None = Field(default=None, max_length=255, description="竞品品牌")
    expected_close_date: str | None = Field(default=None, max_length=50, description="预计成交时间")
    deal_probability: int | None = Field(default=None, ge=0, le=100, description="成交概率")
    expected_order_amount: int | None = Field(default=None, ge=0, description="预计订单金额")
    next_action: str | None = Field(default=None, max_length=255, description="下一步动作")
    next_follow_up_at: str | None = Field(default=None, max_length=50, description="下次跟进时间")
    follow_up_task_status: str | None = Field(default=None, max_length=50, description="跟进任务状态")
    last_follow_up_at: str | None = Field(default=None, max_length=50, description="最近跟进时间")
    last_follow_up_note: str | None = Field(default=None, max_length=500, description="最近跟进备注")
    task_history: list[dict[str, object]] | None = Field(default=None, description="任务处理历史")
    sample_records: list[dict[str, object]] | None = Field(default=None, description="打样记录")
    quote_records: list[dict[str, object]] | None = Field(default=None, description="报价记录")
    owner_id: uuid.UUID | None = Field(default=None, description="负责人用户ID")
    owner_name: str | None = Field(default=None, max_length=255, description="负责人")
    score: int | None = Field(default=None, ge=0, le=100, description="线索评分")
    company_id: int | None = Field(default=None, description="关联公司ID")
    contact_id: int | None = Field(default=None, description="关联联系人ID")

    @field_validator(
        "name",
        "email",
        "phone",
        "source",
        "status",
        "customer_type",
        "application_scenario",
        "interested_equipment",
        "interested_consumables",
        "target_market",
        "purchase_cycle",
        "follow_stage",
        "competitor_brand",
        "expected_close_date",
        "next_action",
        "next_follow_up_at",
        "follow_up_task_status",
        "last_follow_up_at",
        "last_follow_up_note",
        "owner_name",
        mode="before",
    )
    @classmethod
    def normalize_optional_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("name")
    @classmethod
    def validate_optional_name(cls, value: str | None) -> str | None:
        if value is not None and not value:
            raise ValueError("name cannot be empty")
        return value

    @field_validator("email")
    @classmethod
    def validate_optional_email_address(cls, value: str | None) -> str | None:
        if value:
            try:
                validate_email(value, check_deliverability=False)
            except EmailNotValidError as exc:
                raise ValueError("invalid email format") from exc
        return value

    @field_validator("company_id", "contact_id")
    @classmethod
    def validate_optional_relation_id(cls, value: int | None) -> int | None:
        if value is not None and value <= 0:
            raise ValueError("relation id must be greater than 0")
        return value


class LeadResponse(LeadBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    need_analysis_summary: str = Field(default="", description="需求分析摘要")
    need_analysis_result: dict[str, object] = Field(default_factory=dict, description="需求分析结果")
    created_at: datetime
    updated_at: datetime


class LeadAssignOwnerRequest(BaseModel):
    owner_id: uuid.UUID = Field(description="负责人用户ID")


class LeadBatchDeleteRequest(BaseModel):
    lead_ids: list[int] = Field(min_length=1, description="待删除线索ID列表")


class LeadBatchAssignOwnerRequest(BaseModel):
    lead_ids: list[int] = Field(min_length=1, description="待分配线索ID列表")
    owner_id: uuid.UUID = Field(description="负责人用户ID")


class LeadBatchStatusRequest(BaseModel):
    lead_ids: list[int] = Field(min_length=1, description="待更新线索ID列表")
    status: str = Field(min_length=1, max_length=100, description="目标状态")
