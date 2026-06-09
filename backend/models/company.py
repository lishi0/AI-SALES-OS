from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="主键")
    name: Mapped[str] = mapped_column(String(255), nullable=False, comment="公司名称")
    industry: Mapped[str] = mapped_column(String(100), default="", nullable=False, comment="行业")
    size: Mapped[str] = mapped_column(String(100), default="", nullable=False, comment="公司规模")
    customer_type: Mapped[str] = mapped_column(String(100), default="", nullable=False, comment="客户类型")
    application_scenario: Mapped[str] = mapped_column(String(255), default="", nullable=False, comment="应用场景")
    target_market: Mapped[str] = mapped_column(String(100), default="", nullable=False, comment="目标市场")
    equipment_interest: Mapped[str] = mapped_column(String(255), default="", nullable=False, comment="关注设备类型")
    consumables_interest: Mapped[str] = mapped_column(String(255), default="", nullable=False, comment="关注耗材类型")
    website: Mapped[str] = mapped_column(String(255), default="", nullable=False, comment="官网")
    address: Mapped[str] = mapped_column(String(255), default="", nullable=False, comment="地址")
    research_summary: Mapped[str] = mapped_column(String(1000), default="", nullable=False, comment="企业调研摘要")
    research_result: Mapped[dict[str, object]] = mapped_column(JSON, default=dict, nullable=False, comment="企业调研结果")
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
