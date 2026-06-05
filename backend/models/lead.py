from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="主键")
    name: Mapped[str] = mapped_column(String(255), nullable=False, comment="线索名称")
    email: Mapped[str] = mapped_column(String(320), default="", nullable=False, comment="邮箱")
    phone: Mapped[str] = mapped_column(String(50), default="", nullable=False, comment="手机号")
    source: Mapped[str] = mapped_column(String(100), default="", nullable=False, comment="线索来源")
    status: Mapped[str] = mapped_column(String(100), default="", nullable=False, comment="线索状态")
    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        comment="负责人用户ID",
    )
    owner_name: Mapped[str] = mapped_column(String(255), default="", nullable=False, comment="负责人")
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="线索评分")
    need_analysis_summary: Mapped[str] = mapped_column(
        String(1000),
        default="",
        nullable=False,
        comment="需求分析摘要",
    )
    need_analysis_result: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
        comment="需求分析结果",
    )
    company_id: Mapped[int | None] = mapped_column(
        ForeignKey("companies.id", ondelete="SET NULL"),
        nullable=True,
        comment="关联公司ID",
    )
    contact_id: Mapped[int | None] = mapped_column(
        ForeignKey("contacts.id", ondelete="SET NULL"),
        nullable=True,
        comment="关联联系人ID",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="创建时间",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="更新时间",
    )
