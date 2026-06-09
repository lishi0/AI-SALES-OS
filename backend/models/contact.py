from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="主键")
    name: Mapped[str] = mapped_column(String(255), nullable=False, comment="联系人姓名")
    email: Mapped[str] = mapped_column(String(320), default="", nullable=False, comment="邮箱")
    phone: Mapped[str] = mapped_column(String(50), default="", nullable=False, comment="手机号")
    position: Mapped[str] = mapped_column(String(100), default="", nullable=False, comment="职位")
    decision_role: Mapped[str] = mapped_column(String(100), default="", nullable=False, comment="决策角色")
    responsibility_area: Mapped[str] = mapped_column(String(100), default="", nullable=False, comment="负责领域")
    preferred_language: Mapped[str] = mapped_column(String(50), default="", nullable=False, comment="偏好语言")
    company_id: Mapped[int | None] = mapped_column(
        ForeignKey("companies.id", ondelete="SET NULL"),
        nullable=True,
        comment="所属公司ID",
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
