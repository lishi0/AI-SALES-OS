from __future__ import annotations

from datetime import datetime

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ContactBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="联系人姓名")
    email: str = Field(default="", max_length=320, description="邮箱")
    phone: str = Field(default="", max_length=50, description="手机号")
    position: str = Field(default="", max_length=100, description="职位")
    decision_role: str = Field(default="", max_length=100, description="决策角色")
    responsibility_area: str = Field(default="", max_length=100, description="负责领域")
    preferred_language: str = Field(default="", max_length=50, description="偏好语言")
    company_id: int | None = Field(default=None, description="所属公司ID")

    @field_validator("name", "email", "phone", "position", "decision_role", "responsibility_area", "preferred_language", mode="before")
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

    @field_validator("company_id")
    @classmethod
    def validate_company_id(cls, value: int | None) -> int | None:
        if value is not None and value <= 0:
            raise ValueError("company_id must be greater than 0")
        return value


class ContactCreate(ContactBase):
    pass


class ContactUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255, description="联系人姓名")
    email: str | None = Field(default=None, max_length=320, description="邮箱")
    phone: str | None = Field(default=None, max_length=50, description="手机号")
    position: str | None = Field(default=None, max_length=100, description="职位")
    decision_role: str | None = Field(default=None, max_length=100, description="决策角色")
    responsibility_area: str | None = Field(default=None, max_length=100, description="负责领域")
    preferred_language: str | None = Field(default=None, max_length=50, description="偏好语言")
    company_id: int | None = Field(default=None, description="所属公司ID")

    @field_validator("name", "email", "phone", "position", "decision_role", "responsibility_area", "preferred_language", mode="before")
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

    @field_validator("company_id")
    @classmethod
    def validate_optional_company_id(cls, value: int | None) -> int | None:
        if value is not None and value <= 0:
            raise ValueError("company_id must be greater than 0")
        return value


class ContactResponse(ContactBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class ContactBatchDeleteRequest(BaseModel):
    contact_ids: list[int] = Field(min_length=1, description="待删除联系人ID列表")


class ContactBatchCompanyRequest(BaseModel):
    contact_ids: list[int] = Field(min_length=1, description="待更新联系人ID列表")
    company_id: int | None = Field(default=None, description="目标公司ID，空表示取消关联")
