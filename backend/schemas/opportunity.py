from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OpportunityBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="商机名称")
    amount: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"), description="商机金额")
    stage: str = Field(default="", max_length=100, description="商机阶段")
    probability: int = Field(default=0, ge=0, le=100, description="成交概率")
    close_date: date | None = Field(default=None, description="预计成交日期")
    lead_id: int | None = Field(default=None, description="关联线索ID")
    company_id: int | None = Field(default=None, description="关联公司ID")

    @field_validator("name", "stage", mode="before")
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

    @field_validator("lead_id", "company_id")
    @classmethod
    def validate_relation_id(cls, value: int | None) -> int | None:
        if value is not None and value <= 0:
            raise ValueError("relation id must be greater than 0")
        return value


class OpportunityCreate(OpportunityBase):
    pass


class OpportunityUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255, description="商机名称")
    amount: Decimal | None = Field(default=None, ge=Decimal("0.00"), description="商机金额")
    stage: str | None = Field(default=None, max_length=100, description="商机阶段")
    probability: int | None = Field(default=None, ge=0, le=100, description="成交概率")
    close_date: date | None = Field(default=None, description="预计成交日期")
    lead_id: int | None = Field(default=None, description="关联线索ID")
    company_id: int | None = Field(default=None, description="关联公司ID")

    @field_validator("name", "stage", mode="before")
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

    @field_validator("lead_id", "company_id")
    @classmethod
    def validate_optional_relation_id(cls, value: int | None) -> int | None:
        if value is not None and value <= 0:
            raise ValueError("relation id must be greater than 0")
        return value


class OpportunityResponse(OpportunityBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
