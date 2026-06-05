from __future__ import annotations

import uuid
from datetime import datetime
import unicodedata

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


UserRole = str


class UserBase(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    email: EmailStr
    full_name: str = Field(default="", max_length=200)

    @field_validator("username", "full_name", mode="before")
    @classmethod
    def normalize_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("username cannot be empty")
        if len(normalized) < 2:
            raise ValueError("username must be at least 2 characters")
        for char in normalized:
            if char in "._-":
                continue
            category = unicodedata.category(char)
            if category.startswith(("L", "N")):
                continue
            raise ValueError("username contains invalid characters")
        return normalized


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole = Field(default="user", pattern="^(admin|user)$")
    is_active: bool = True

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if len(value.strip()) < 8:
            raise ValueError("password must be at least 8 characters")
        return value


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    full_name: str | None = Field(default=None, max_length=200)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    role: UserRole | None = Field(default=None, pattern="^(admin|user)$")
    is_active: bool | None = None

    @field_validator("full_name", "password", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("password")
    @classmethod
    def validate_optional_password(cls, value: str | None) -> str | None:
        if value is not None and len(value) < 8:
            raise ValueError("password must be at least 8 characters")
        return value


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime


class UserBatchDeleteRequest(BaseModel):
    user_ids: list[uuid.UUID] = Field(min_length=1, description="待删除用户ID列表")


class UserBatchActiveRequest(BaseModel):
    user_ids: list[uuid.UUID] = Field(min_length=1, description="待处理用户ID列表")
    is_active: bool = Field(description="是否启用")
