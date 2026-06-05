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
    owner_id: uuid.UUID | None = Field(default=None, description="负责人用户ID")
    owner_name: str = Field(default="", max_length=255, description="负责人")
    score: int = Field(default=0, ge=0, le=100, description="线索评分")
    company_id: int | None = Field(default=None, description="关联公司ID")
    contact_id: int | None = Field(default=None, description="关联联系人ID")

    @field_validator("name", "email", "phone", "source", "status", "owner_name", mode="before")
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
    owner_id: uuid.UUID | None = Field(default=None, description="负责人用户ID")
    owner_name: str | None = Field(default=None, max_length=255, description="负责人")
    score: int | None = Field(default=None, ge=0, le=100, description="线索评分")
    company_id: int | None = Field(default=None, description="关联公司ID")
    contact_id: int | None = Field(default=None, description="关联联系人ID")

    @field_validator("name", "email", "phone", "source", "status", "owner_name", mode="before")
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
