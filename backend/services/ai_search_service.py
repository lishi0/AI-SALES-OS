from __future__ import annotations

import re
from dataclasses import dataclass

from agents import AgentContext, agent_registry
from core.config import settings
from models import Company, User
from repositories import CompanyRepository, ContactRepository, LeadRepository
from schemas.ai_search import (
    AISearchBatchAddToCRMRequest,
    AISearchAddToCRMRequest,
    AISearchAddToCRMResponse,
    AISearchExternalCompany,
    AISearchKnowledgeHit,
    AISearchRecommendedAction,
    AISearchRequest,
    AISearchResponse,
)
from schemas.common import BatchItemResult, BatchOperationResponse
from schemas.contact import ContactCreate
from schemas.company import CompanyCreate
from schemas.customer_search import CustomerSearchRequest
from schemas.knowledge import KnowledgeSearchRequest
from schemas.lead import LeadCreate, LeadUpdate
from services.customer_search_service import CustomerSearchService
from services.knowledge_service import KnowledgeService
from services.lead_service import LeadService


@dataclass(slots=True)
class _ExternalCompanySeed:
    name: str
    website: str
    location: str
    industry: str
    company_size: str
    summary: str
    signals: list[str]


class AISearchService:
    def __init__(
        self,
        *,
        customer_search_service: CustomerSearchService,
        knowledge_service: KnowledgeService,
        company_repo: CompanyRepository,
        contact_repo: ContactRepository,
        lead_repo: LeadRepository,
        lead_service: LeadService,
    ) -> None:
        self._customer_search_service = customer_search_service
        self._knowledge_service = knowledge_service
        self._company_repo = company_repo
        self._contact_repo = contact_repo
        self._lead_repo = lead_repo
        self._lead_service = lead_service

    async def query(self, payload: AISearchRequest) -> AISearchResponse:
        crm_response = await self._customer_search_service.query(
            CustomerSearchRequest(query=payload.query, limit=payload.crm_limit)
        )
        knowledge_results = await self._search_knowledge(payload.query, payload.knowledge_limit)
        external_companies = await self._search_external_companies(payload.query, payload.external_limit)
        recommended_actions = self._build_recommended_actions(
            query=payload.query,
            crm_count=len(crm_response.items),
            knowledge_count=len(knowledge_results),
            external_count=len(external_companies),
            crm_results=crm_response.items,
            external_results=external_companies,
        )

        return AISearchResponse(
            query=payload.query,
            mode=settings.ai_search_provider,
            summary=self._build_overall_summary(
                payload.query,
                crm_count=len(crm_response.items),
                knowledge_count=len(knowledge_results),
                external_count=len(external_companies),
            ),
            crm_summary=crm_response.summary,
            knowledge_summary=self._build_knowledge_summary(knowledge_results),
            external_summary=self._build_external_summary(external_companies),
            provider_status={
                "external_search": settings.ai_search_provider,
                "llm_parsing": "enabled" if crm_response.used_ai else "mock-or-heuristic",
                "knowledge": "enabled",
            },
            crm_results=crm_response.items,
            knowledge_results=knowledge_results,
            external_companies=external_companies,
            recommended_actions=recommended_actions,
        )

    async def add_external_company_to_crm(
        self,
        payload: AISearchAddToCRMRequest,
        *,
        current_user: User,
    ) -> AISearchAddToCRMResponse:
        companies = await self._company_repo.get_all()
        company = self._find_existing_company(companies, payload)
        created_company = False
        if company is None:
            company = await self._company_repo.create(
                CompanyCreate(
                    name=payload.name,
                    industry=payload.industry,
                    size=payload.company_size,
                    website=payload.website,
                    address=payload.location,
                )
            )
            company = await self._populate_company_research(company)
            created_company = True

        contacts = await self._contact_repo.get_all()
        contact_payload = self._build_contact_payload(payload, company_name=company.name)
        contact = self._find_existing_contact(contacts, company_id=company.id, payload=contact_payload)
        created_contact = False
        if contact is None:
            contact = await self._contact_repo.create(
                ContactCreate(
                    name=contact_payload["name"],
                    email=contact_payload["email"],
                    phone=contact_payload["phone"],
                    position=contact_payload["position"],
                    company_id=company.id,
                )
            )
            created_contact = True

        leads = await self._lead_service.get_all(current_user=current_user)
        lead_name = payload.lead_name.strip() or payload.name
        source = f"AI 搜索中心({payload.source_label or settings.ai_search_provider})"
        lead = self._find_existing_lead(leads, company_id=company.id, lead_name=lead_name, source=source)
        created_lead = False
        if lead is None:
            lead = await self._lead_service.create(
                LeadCreate(
                    name=lead_name,
                    email="",
                    phone="",
                    source=source,
                    status="new",
                    owner_id=current_user.id,
                    owner_name=payload.owner_name or current_user.full_name or current_user.username,
                    score=0,
                    company_id=company.id,
                    contact_id=contact.id,
                ),
                current_user=current_user,
            )
            created_lead = True
        else:
            lead_update = LeadUpdate(
                contact_id=lead.contact_id or contact.id,
                owner_id=lead.owner_id or current_user.id,
                owner_name=lead.owner_name or payload.owner_name or current_user.full_name or current_user.username,
            )
            if lead_update.model_dump(exclude_unset=True):
                lead = await self._lead_service.update(lead.id, lead_update, current_user=current_user)

        need_analysis_result = dict(lead.need_analysis_result or {})
        import_context = dict(need_analysis_result.get("import_context") or {})
        import_context.update(
            {
                "source": "ai_search_import",
                "summary": payload.summary,
                "why_matched": payload.why_matched,
                "signals": payload.signals,
                "provider": payload.source_label,
                "owner_name": payload.owner_name,
                "contact_name": contact.name,
                "contact_email": contact.email,
                "contact_phone": contact.phone,
                "contact_position": contact.position,
            }
        )
        need_analysis_result["import_context"] = import_context

        summary = lead.need_analysis_summary
        if not summary.strip() or created_contact:
            summary = self._build_import_summary(payload, owner_name=payload.owner_name, contact_name=contact.name)
        lead = await self._lead_repo.update_automation_fields(
            lead,
            need_analysis_summary=summary,
            need_analysis_result=need_analysis_result,
        )

        return AISearchAddToCRMResponse(
            company_id=company.id,
            company_name=company.name,
            contact_id=contact.id,
            contact_name=contact.name,
            lead_id=lead.id,
            lead_name=lead.name,
            created_company=created_company,
            created_contact=created_contact,
            created_lead=created_lead,
            source=source,
            detail_path=f"/leads/{lead.id}",
            message="已加入 CRM" if created_company or created_contact or created_lead else "该企业已存在于 CRM，已复用现有记录",
        )

    async def batch_add_external_companies_to_crm(
        self,
        payload: AISearchBatchAddToCRMRequest,
        *,
        current_user: User,
    ) -> BatchOperationResponse:
        items: list[BatchItemResult] = []
        for item in payload.items:
            item_id = item.website.strip() or item.name.strip()
            try:
                result = await self.add_external_company_to_crm(item, current_user=current_user)
            except Exception as exc:  # noqa: BLE001
                items.append(BatchItemResult(item_id=item_id, success=False, message=str(exc)))
            else:
                items.append(BatchItemResult(item_id=item_id, success=True, message=result.message))
        return BatchOperationResponse.from_results(items)

    async def _search_knowledge(self, query: str, limit: int) -> list[AISearchKnowledgeHit]:
        try:
            results = await self._knowledge_service.search(KnowledgeSearchRequest(query=query, top_k=limit))
        except Exception:  # noqa: BLE001
            return []
        hits: list[AISearchKnowledgeHit] = []
        for item in results:
            metadata = dict(item.metadata)
            hits.append(
                AISearchKnowledgeHit(
                    id=item.id,
                    document_id=str(metadata.get("document_id", "")),
                    file_name=str(metadata.get("source_file_name", metadata.get("file_name", ""))),
                    text=item.text,
                    score=item.score,
                    semantic_score=item.semantic_score,
                    keyword_score=item.keyword_score,
                )
            )
        return hits

    async def _search_external_companies(self, query: str, limit: int) -> list[AISearchExternalCompany]:
        if settings.ai_search_provider == "api" and settings.ai_search_api_base_url.strip():
            # 预留未来真实企业搜索 API 接入点；当前无凭据时自动降级 mock。
            return self._mock_external_companies(query, limit)
        return self._mock_external_companies(query, limit)

    def _mock_external_companies(self, query: str, limit: int) -> list[AISearchExternalCompany]:
        keywords = self._extract_keywords(query)
        query_lower = query.casefold()
        seeds = self._build_external_seed_pool(query)
        scored: list[tuple[int, AISearchExternalCompany]] = []
        for seed in seeds:
            haystack = " ".join([seed.name, seed.industry, seed.company_size, seed.location, seed.summary, *seed.signals]).casefold()
            overlap = sum(1 for keyword in keywords if keyword in haystack)
            themed_bonus = 0
            if "ai" in haystack and ("ai" in query_lower or "智能" in query_lower):
                themed_bonus += 12
            if "saas" in haystack and "saas" in query_lower:
                themed_bonus += 10
            if any(token in query_lower for token in ("制造", "工厂", "工业")) and "制造" in haystack:
                themed_bonus += 12
            if any(token in query_lower for token in ("出海", "跨境", "global")) and "global" in haystack:
                themed_bonus += 12
            confidence = min(96, 58 + overlap * 9 + themed_bonus)
            why_matched = self._build_external_match_reasons(seed, query_lower, overlap)
            scored.append(
                (
                    confidence,
                    AISearchExternalCompany(
                        name=seed.name,
                        website=seed.website,
                        location=seed.location,
                        industry=seed.industry,
                        company_size=seed.company_size,
                        summary=seed.summary,
                        confidence=confidence,
                        why_matched=why_matched,
                        signals=seed.signals,
                        source_label="mock-web",
                    ),
                )
            )
        scored.sort(key=lambda item: (item[0], item[1].name), reverse=True)
        return [item for _, item in scored[:limit]]

    def _build_external_seed_pool(self, query: str) -> list[_ExternalCompanySeed]:
        base = [
            _ExternalCompanySeed(
                name="星航智能销售云",
                website="https://www.starsales-ai.example",
                location="上海",
                industry="AI SaaS",
                company_size="200-500",
                summary="聚焦销售自动化、线索评分和企业知识库检索的一体化平台厂商。",
                signals=["官网公开提到 Revenue AI", "近半年扩张销售团队", "发布了智能外呼产品"],
            ),
            _ExternalCompanySeed(
                name="海擎制造数字科技",
                website="https://www.hq-manufacturing.example",
                location="苏州",
                industry="制造业数字化",
                company_size="1000+",
                summary="提供制造企业数字营销与销售协同平台，适合 B2B 工业客户挖掘。",
                signals=["案例覆盖汽车零部件", "官网提供白皮书下载", "客户群以制造业龙头为主"],
            ),
            _ExternalCompanySeed(
                name="NorthBridge Global CRM",
                website="https://www.northbridge-global.example",
                location="深圳",
                industry="Global SaaS",
                company_size="500-1000",
                summary="面向出海企业的全球 CRM 与客户成功平台，强调多语言线索管理。",
                signals=["支持全球销售团队", "最近上线 AI prospecting", "官网展示跨境行业案例"],
            ),
            _ExternalCompanySeed(
                name="曜石工业智能",
                website="https://www.obsidian-industrial.example",
                location="杭州",
                industry="工业 AI",
                company_size="100-200",
                summary="以工业场景数据分析、商机推荐和客户维护为核心的 AI 企业服务公司。",
                signals=["官网重点强调工业客户洞察", "有 ToB 销售自动化博客", "发布过客户分层分析方案"],
            ),
            _ExternalCompanySeed(
                name="云启零售增长平台",
                website="https://www.retail-growth.example",
                location="广州",
                industry="零售科技",
                company_size="200-500",
                summary="专注零售和消费品牌增长，提供私域运营与企业客户管理工具。",
                signals=["支持客户标签自动生成", "强调客户画像", "拥有多门店连锁案例"],
            ),
            _ExternalCompanySeed(
                name="矩阵企业服务研究院",
                website="https://www.matrix-enterprise.example",
                location="北京",
                industry="企业服务研究",
                company_size="50-100",
                summary="持续发布企业服务、CRM、销售自动化相关报告，适合作为行业线索来源。",
                signals=["定期发布行业图谱", "有 SaaS 厂商数据库", "可辅助研究竞品和目标企业"],
            ),
        ]
        keywords = self._extract_keywords(query)
        dynamic = [
            _ExternalCompanySeed(
                name=f"{keywords[0].capitalize() if keywords else 'Aurora'} 企服智能网络",
                website="https://www.aurora-enterprise.example",
                location="上海",
                industry="AI 企业服务",
                company_size="300-800",
                summary="模拟全网搜索返回的潜在目标企业，强调线索挖掘、客户画像和自动化跟进。",
                signals=["公开岗位显示在扩张销售运营团队", "官网博客多次提到客户增长", "支持 API 集成"],
            )
        ]
        return [*dynamic, *base]

    def _build_external_match_reasons(
        self,
        seed: _ExternalCompanySeed,
        query_lower: str,
        overlap: int,
    ) -> list[str]:
        reasons: list[str] = []
        if overlap:
            reasons.append(f"命中 {overlap} 个查询关键词")
        if seed.industry and seed.industry.casefold() in query_lower:
            reasons.append(f"行业方向与查询一致：{seed.industry}")
        if any(token in query_lower for token in ("ceo", "vp", "销售", "增长")):
            reasons.append("官网公开信号显示其销售与增长团队活跃")
        reasons.append("模拟全网企业搜索结果，后续可切换为真实企业搜索 API")
        return reasons

    def _build_import_summary(self, payload: AISearchAddToCRMRequest, *, owner_name: str = "", contact_name: str = "") -> str:
        parts = [payload.summary.strip()]
        if payload.why_matched:
            parts.append(f"匹配原因：{'；'.join(payload.why_matched[:3])}")
        if payload.signals:
            parts.append(f"公开信号：{'；'.join(payload.signals[:3])}")
        if contact_name.strip():
            parts.append(f"联系人：{contact_name.strip()}")
        if owner_name.strip():
            parts.append(f"负责人：{owner_name.strip()}")
        summary = " ".join(part for part in parts if part).strip()
        return summary[:1000] if summary else "来自 AI 搜索中心的外部企业导入记录。"

    async def _populate_company_research(self, company: Company) -> Company:
        if not company.name.strip():
            return company
        try:
            result = await agent_registry.run(
                "research_agent",
                AgentContext(request_params={"company_name": company.name}),
            )
        except Exception:  # noqa: BLE001
            return company
        if not result.success:
            return company
        company.research_summary = str(result.data.get("summary", "")).strip()[:1000]
        report = result.data.get("report")
        company.research_result = report if isinstance(report, dict) else {}
        return await self._company_repo.save(company)

    def _extract_keywords(self, query: str) -> list[str]:
        tokens = re.split(r"[\s,，。；;、/]+", query.casefold())
        stopwords = {"找", "搜索", "企业", "公司", "客户", "相关", "的", "和", "以及", "我", "想要"}
        return [token for token in tokens if token and token not in stopwords]

    def _find_existing_company(
        self,
        companies: list,
        payload: AISearchAddToCRMRequest,
    ):
        target_name = payload.name.strip().casefold()
        target_website = payload.website.strip().casefold()
        for company in companies:
            if target_website and company.website.strip().casefold() == target_website:
                return company
            if company.name.strip().casefold() == target_name:
                return company
        return None

    def _build_contact_payload(self, payload: AISearchAddToCRMRequest, *, company_name: str) -> dict[str, str]:
        fallback_name = f"{company_name} 业务负责人".strip()
        return {
            "name": payload.contact_name.strip() or fallback_name,
            "email": payload.contact_email.strip(),
            "phone": payload.contact_phone.strip(),
            "position": payload.contact_position.strip() or "业务负责人",
        }

    def _find_existing_contact(self, contacts: list, *, company_id: int, payload: dict[str, str]):
        target_name = payload["name"].casefold()
        target_email = payload["email"].casefold()
        target_phone = payload["phone"].casefold()
        for contact in contacts:
            if contact.company_id != company_id:
                continue
            if target_email and contact.email.strip().casefold() == target_email:
                return contact
            if target_phone and contact.phone.strip().casefold() == target_phone:
                return contact
            if contact.name.strip().casefold() == target_name:
                return contact
        return None

    def _find_existing_lead(self, leads: list, *, company_id: int, lead_name: str, source: str):
        target_name = lead_name.strip().casefold()
        target_source = source.strip().casefold()
        for lead in leads:
            if lead.company_id != company_id:
                continue
            if lead.name.strip().casefold() == target_name:
                return lead
            if target_source and lead.source.strip().casefold() == target_source and lead.company_id == company_id:
                return lead
        return None

    def _build_knowledge_summary(self, results: list[AISearchKnowledgeHit]) -> str:
        if not results:
            return "当前知识库没有命中相关内容，后续上传行业报告、目标客户资料后会显著增强搜索效果。"
        top = results[0]
        return f"知识库命中 {len(results)} 条内容，最相关文档片段来自「{top.file_name or top.document_id or top.id}」。"

    def _build_external_summary(self, results: list[AISearchExternalCompany]) -> str:
        if not results:
            return "当前没有生成外部企业候选结果。"
        return f"已生成 {len(results)} 条模拟全网企业结果，当前按相关度排序展示潜在目标企业。"

    def _build_overall_summary(self, query: str, *, crm_count: int, knowledge_count: int, external_count: int) -> str:
        return (
            f"已完成统一 AI 搜索：针对“{query}”聚合了 {external_count} 条全网企业候选、"
            f"{crm_count} 条 CRM 内部匹配和 {knowledge_count} 条知识库线索。"
        )

    def _build_recommended_actions(
        self,
        *,
        query: str,
        crm_count: int,
        knowledge_count: int,
        external_count: int,
        crm_results: list,
        external_results: list[AISearchExternalCompany],
    ) -> list[AISearchRecommendedAction]:
        actions: list[AISearchRecommendedAction] = []
        if external_count:
            top_external = external_results[0]
            actions.append(
                AISearchRecommendedAction(
                    title="优先调研外部目标企业",
                    description=f"建议先整理「{top_external.name}」的官网、产品与客户案例，再决定是否录入 CRM。",
                    action_type="research",
                    target_path="/ai-search",
                )
            )
        if crm_count:
            top_crm = crm_results[0]
            actions.append(
                AISearchRecommendedAction(
                    title="跟进内部高匹配客户",
                    description=f"内部最匹配线索是「{top_crm.lead_name}」，可直接进入详情页查看评分与需求分析。",
                    action_type="open_crm",
                    target_path=f"/leads/{top_crm.lead_id}",
                )
            )
        if knowledge_count == 0:
            actions.append(
                AISearchRecommendedAction(
                    title="补充知识库资料",
                    description="建议上传行业报告、客户画像、目标企业研究文档，以便统一搜索返回更强的语义证据。",
                    action_type="upload_knowledge",
                    target_path="/knowledge",
                )
            )
        else:
            actions.append(
                AISearchRecommendedAction(
                    title="沉淀搜索结论",
                    description=f"将“{query}”对应的行业判断、客户画像和竞品观察沉淀到知识库，便于团队复用。",
                    action_type="knowledge_note",
                    target_path="/knowledge",
                )
            )
        return actions[:4]
