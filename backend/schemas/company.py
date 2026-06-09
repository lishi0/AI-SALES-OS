from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CompanyBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="公司名称")
    industry: str = Field(default="", max_length=100, description="行业")
    size: str = Field(default="", max_length=100, description="公司规模")
    customer_type: str = Field(default="", max_length=100, description="客户类型")
    application_scenario: str = Field(default="", max_length=255, description="应用场景")
    target_market: str = Field(default="", max_length=100, description="目标市场")
    equipment_interest: str = Field(default="", max_length=255, description="关注设备类型")
    consumables_interest: str = Field(default="", max_length=255, description="关注耗材类型")
    website: str = Field(default="", max_length=255, description="官网")
    address: str = Field(default="", max_length=255, description="地址")
    research_summary: str = Field(default="", max_length=1000, description="企业调研摘要")
    research_result: dict[str, object] = Field(default_factory=dict, description="企业调研结果")

    @field_validator(
        "name",
        "industry",
        "size",
        "customer_type",
        "application_scenario",
        "target_market",
        "equipment_interest",
        "consumables_interest",
        "website",
        "address",
        "research_summary",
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

    @field_validator("website")
    @classmethod
    def validate_website(cls, value: str) -> str:
        if value and not (value.startswith("http://") or value.startswith("https://")):
            raise ValueError("website must start with http:// or https://")
        return value


class CompanyCreate(CompanyBase):
    pass


class CompanyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255, description="公司名称")
    industry: str | None = Field(default=None, max_length=100, description="行业")
    size: str | None = Field(default=None, max_length=100, description="公司规模")
    customer_type: str | None = Field(default=None, max_length=100, description="客户类型")
    application_scenario: str | None = Field(default=None, max_length=255, description="应用场景")
    target_market: str | None = Field(default=None, max_length=100, description="目标市场")
    equipment_interest: str | None = Field(default=None, max_length=255, description="关注设备类型")
    consumables_interest: str | None = Field(default=None, max_length=255, description="关注耗材类型")
    website: str | None = Field(default=None, max_length=255, description="官网")
    address: str | None = Field(default=None, max_length=255, description="地址")
    research_summary: str | None = Field(default=None, max_length=1000, description="企业调研摘要")
    research_result: dict[str, object] | None = Field(default=None, description="企业调研结果")

    @field_validator(
        "name",
        "industry",
        "size",
        "customer_type",
        "application_scenario",
        "target_market",
        "equipment_interest",
        "consumables_interest",
        "website",
        "address",
        "research_summary",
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

    @field_validator("website")
    @classmethod
    def validate_optional_website(cls, value: str | None) -> str | None:
        if value and not (value.startswith("http://") or value.startswith("https://")):
            raise ValueError("website must start with http:// or https://")
        return value


class CompanyResponse(CompanyBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class CompanyBatchDeleteRequest(BaseModel):
    company_ids: list[int] = Field(min_length=1, description="待删除公司ID列表")
