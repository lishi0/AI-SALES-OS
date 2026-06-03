from __future__ import annotations

from pydantic import BaseModel, Field


class CustomerSearchCriteria(BaseModel):
    keywords: list[str] = Field(default_factory=list, description="关键词")
    industries: list[str] = Field(default_factory=list, description="行业条件")
    company_sizes: list[str] = Field(default_factory=list, description="公司规模条件")
    positions: list[str] = Field(default_factory=list, description="职位条件")
    sources: list[str] = Field(default_factory=list, description="线索来源条件")
    statuses: list[str] = Field(default_factory=list, description="线索状态条件")
    min_score: int | None = Field(default=None, ge=0, le=100, description="最低评分")
    max_score: int | None = Field(default=None, ge=0, le=100, description="最高评分")
    require_need_analysis: bool = Field(default=False, description="是否要求有需求分析结果")
    intent_summary: str = Field(default="", description="AI 解析后的意图摘要")


class CustomerSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500, description="自然语言客户搜索条件")
    limit: int = Field(default=8, ge=1, le=50, description="返回结果数量")


class CustomerSearchResultItem(BaseModel):
    lead_id: int
    lead_name: str
    lead_email: str = ""
    lead_phone: str = ""
    lead_status: str = ""
    lead_source: str = ""
    lead_score: int = 0
    need_analysis_summary: str = ""
    company_id: int | None = None
    company_name: str = ""
    company_industry: str = ""
    company_size: str = ""
    contact_id: int | None = None
    contact_name: str = ""
    contact_position: str = ""
    contact_email: str = ""
    opportunity_count: int = 0
    total_opportunity_amount: float = 0.0
    match_score: int = Field(default=0, ge=0, le=100, description="相关度分数")
    match_reasons: list[str] = Field(default_factory=list, description="命中原因")
    matched_fields: list[str] = Field(default_factory=list, description="命中的字段")


class CustomerSearchResponse(BaseModel):
    query: str
    interpreted_query: str = ""
    used_ai: bool = False
    total: int = 0
    applied_criteria: CustomerSearchCriteria
    summary: str = ""
    items: list[CustomerSearchResultItem] = Field(default_factory=list)
