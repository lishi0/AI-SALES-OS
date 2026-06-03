from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ActivityBase(BaseModel):
    type: str = Field(..., min_length=1, max_length=100, description="活动类型")
    description: str = Field(default="", description="活动描述")
    date: datetime = Field(..., description="活动时间")
    lead_id: int | None = Field(default=None, description="关联线索ID")
    opportunity_id: int | None = Field(default=None, description="关联商机ID")

    @field_validator("type", "description", mode="before")
    @classmethod
    def normalize_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("type")
    @classmethod
    def validate_type(cls, value: str) -> str:
        if not value:
            raise ValueError("type cannot be empty")
        return value

    @field_validator("lead_id", "opportunity_id")
    @classmethod
    def validate_relation_id(cls, value: int | None) -> int | None:
        if value is not None and value <= 0:
            raise ValueError("relation id must be greater than 0")
        return value


class ActivityCreate(ActivityBase):
    pass


class ActivityUpdate(BaseModel):
    type: str | None = Field(default=None, min_length=1, max_length=100, description="活动类型")
    description: str | None = Field(default=None, description="活动描述")
    date: datetime | None = Field(default=None, description="活动时间")
    lead_id: int | None = Field(default=None, description="关联线索ID")
    opportunity_id: int | None = Field(default=None, description="关联商机ID")

    @field_validator("type", "description", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("type")
    @classmethod
    def validate_optional_type(cls, value: str | None) -> str | None:
        if value is not None and not value:
            raise ValueError("type cannot be empty")
        return value

    @field_validator("lead_id", "opportunity_id")
    @classmethod
    def validate_optional_relation_id(cls, value: int | None) -> int | None:
        if value is not None and value <= 0:
            raise ValueError("relation id must be greater than 0")
        return value


class ActivityResponse(ActivityBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
