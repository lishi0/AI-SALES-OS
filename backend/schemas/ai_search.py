from __future__ import annotations

from pydantic import BaseModel, Field

from schemas.customer_search import CustomerSearchResultItem


class AISearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500, description="统一 AI 搜索查询")
    crm_limit: int = Field(default=5, ge=1, le=20, description="CRM 结果数量")
    knowledge_limit: int = Field(default=5, ge=1, le=20, description="知识库结果数量")
    external_limit: int = Field(default=6, ge=1, le=20, description="外部企业结果数量")


class AISearchExternalCompany(BaseModel):
    name: str
    website: str = ""
    location: str = ""
    industry: str = ""
    company_size: str = ""
    summary: str = ""
    confidence: int = Field(default=0, ge=0, le=100)
    why_matched: list[str] = Field(default_factory=list)
    signals: list[str] = Field(default_factory=list)
    source_label: str = Field(default="mock-web", description="外部来源标记")
    source_url: str = Field(default="", description="公开来源链接")
    verified_at: str = Field(default="", description="来源核验日期")
    social_links: dict[str, str] = Field(default_factory=dict, description="企业公开社交媒体链接")


class AISearchKnowledgeHit(BaseModel):
    id: str
    document_id: str = ""
    file_name: str = ""
    text: str = ""
    score: float = 0.0
    semantic_score: float = 0.0
    keyword_score: float = 0.0


class AISearchRecommendedAction(BaseModel):
    title: str
    description: str
    action_type: str
    target_path: str = ""


class AISearchResponse(BaseModel):
    query: str
    mode: str = Field(default="mock", description="当前搜索模式")
    summary: str = ""
    crm_summary: str = ""
    knowledge_summary: str = ""
    external_summary: str = ""
    provider_status: dict[str, str] = Field(default_factory=dict)
    crm_results: list[CustomerSearchResultItem] = Field(default_factory=list)
    knowledge_results: list[AISearchKnowledgeHit] = Field(default_factory=list)
    external_companies: list[AISearchExternalCompany] = Field(default_factory=list)
    recommended_actions: list[AISearchRecommendedAction] = Field(default_factory=list)


class AISearchAddToCRMRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255, description="企业名称")
    website: str = Field(default="", max_length=255, description="企业官网")
    location: str = Field(default="", max_length=255, description="地区")
    industry: str = Field(default="", max_length=100, description="行业")
    company_size: str = Field(default="", max_length=100, description="公司规模")
    summary: str = Field(default="", max_length=1000, description="企业摘要")
    why_matched: list[str] = Field(default_factory=list, description="匹配原因")
    signals: list[str] = Field(default_factory=list, description="公开信号")
    source_label: str = Field(default="mock-web", max_length=100, description="来源标记")
    source_url: str = Field(default="", max_length=500, description="公开来源链接")
    verified_at: str = Field(default="", max_length=50, description="来源核验日期")
    social_links: dict[str, str] = Field(default_factory=dict, description="企业公开社交媒体链接")
    lead_name: str = Field(default="", max_length=255, description="要创建的线索名称")
    owner_name: str = Field(default="", max_length=255, description="线索负责人")
    contact_name: str = Field(default="", max_length=255, description="联系人姓名")
    contact_email: str = Field(default="", max_length=320, description="联系人邮箱")
    contact_phone: str = Field(default="", max_length=50, description="联系人手机号")
    contact_position: str = Field(default="", max_length=100, description="联系人职位")
    customer_type_override: str = Field(default="", max_length=100, description="客户类型覆盖")
    sample_required_override: bool | None = Field(default=None, description="是否强制标记为打样客户")
    follow_stage_override: str = Field(default="", max_length=100, description="跟进阶段覆盖")
    purchase_cycle_override: str = Field(default="", max_length=100, description="采购周期覆盖")


class AISearchAddToCRMResponse(BaseModel):
    company_id: int
    company_name: str
    contact_id: int | None = None
    contact_name: str = ""
    lead_id: int
    lead_name: str
    created_company: bool = False
    created_contact: bool = False
    created_lead: bool = False
    source: str = ""
    detail_path: str = ""
    message: str = ""


class AISearchBatchAddToCRMRequest(BaseModel):
    items: list[AISearchAddToCRMRequest] = Field(min_length=1, description="批量加入 CRM 的企业列表")


class AISearchVerifyRequest(BaseModel):
    company: AISearchExternalCompany = Field(description="待背调的企业候选")
    query: str = Field(default="", max_length=500, description="原始搜索意图")


class AISearchVerificationResponse(BaseModel):
    company: AISearchExternalCompany
    verification_score: int = Field(default=0, ge=0, le=100, description="背调可信度评分")
    status: str = Field(default="needs_review", description="verified / needs_review / rejected")
    summary: str = ""
    evidence: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    recommended_action: str = ""
    can_add_to_crm: bool = False
    used_ai: bool = False
    verifier: str = "heuristic"
