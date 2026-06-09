from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, func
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
    customer_type: Mapped[str] = mapped_column(String(100), default="", nullable=False, comment="客户类型")
    application_scenario: Mapped[str] = mapped_column(String(255), default="", nullable=False, comment="应用场景")
    interested_equipment: Mapped[str] = mapped_column(String(255), default="", nullable=False, comment="意向设备类型")
    interested_consumables: Mapped[str] = mapped_column(String(255), default="", nullable=False, comment="意向耗材类型")
    target_market: Mapped[str] = mapped_column(String(100), default="", nullable=False, comment="目标市场")
    purchase_cycle: Mapped[str] = mapped_column(String(100), default="", nullable=False, comment="预计采购周期")
    sample_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, comment="是否需要样机打样")
    follow_stage: Mapped[str] = mapped_column(String(100), default="", nullable=False, comment="跟进阶段")
    competitor_brand: Mapped[str] = mapped_column(String(255), default="", nullable=False, comment="竞品品牌")
    expected_close_date: Mapped[str] = mapped_column(String(50), default="", nullable=False, comment="预计成交时间")
    deal_probability: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="成交概率")
    expected_order_amount: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="预计订单金额")
    next_action: Mapped[str] = mapped_column(String(255), default="", nullable=False, comment="下一步动作")
    next_follow_up_at: Mapped[str] = mapped_column(String(50), default="", nullable=False, comment="下次跟进时间")
    follow_up_task_status: Mapped[str] = mapped_column(String(50), default="open", nullable=False, comment="跟进任务状态")
    last_follow_up_at: Mapped[str] = mapped_column(String(50), default="", nullable=False, comment="最近跟进时间")
    last_follow_up_note: Mapped[str] = mapped_column(String(500), default="", nullable=False, comment="最近跟进备注")
    task_history: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        comment="任务处理历史",
    )
    sample_records: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        comment="打样记录",
    )
    quote_records: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        comment="报价记录",
    )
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
