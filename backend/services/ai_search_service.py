from __future__ import annotations

import csv
import asyncio
from datetime import UTC, datetime
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib import parse, request
from urllib.error import URLError

from agents import AgentContext, agent_registry
from core.config import settings
from llm.factory import LLMFactory
from llm.provider import LLMProviderError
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
    AISearchVerificationResponse,
)
from schemas.common import BatchItemResult, BatchOperationResponse
from schemas.contact import ContactCreate, ContactUpdate
from schemas.company import CompanyCreate, CompanyUpdate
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
    source_label: str = "mock-web"
    source_url: str = ""
    verified_at: str = ""
    social_links: dict[str, str] | None = None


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
        search_mode = self._resolve_external_mode()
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
            mode=search_mode,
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
                "external_search": search_mode,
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
        profile = self._infer_import_profile(payload)
        companies = await self._company_repo.get_all()
        company = self._find_existing_company(companies, payload)
        created_company = False
        if company is None:
            company = await self._company_repo.create(
                CompanyCreate(
                    name=payload.name,
                    industry=payload.industry,
                    size=payload.company_size,
                    customer_type=profile["customer_type"],
                    application_scenario=profile["application_scenario"],
                    target_market=profile["target_market"],
                    equipment_interest=profile["equipment_interest"],
                    consumables_interest=profile["consumables_interest"],
                    website=payload.website,
                    address=payload.location,
                )
            )
            company = await self._populate_company_research(company)
            created_company = True
        else:
            company_update = CompanyUpdate(
                customer_type=company.customer_type or profile["customer_type"],
                application_scenario=company.application_scenario or profile["application_scenario"],
                target_market=company.target_market or profile["target_market"],
                equipment_interest=company.equipment_interest or profile["equipment_interest"],
                consumables_interest=company.consumables_interest or profile["consumables_interest"],
            )
            if company_update.model_dump(exclude_unset=True):
                company = await self._company_repo.update(company, company_update)

        company = await self._persist_company_public_profile(company, payload)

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
                    decision_role=profile["decision_role"],
                    responsibility_area=profile["responsibility_area"],
                    preferred_language=profile["preferred_language"],
                    company_id=company.id,
                )
            )
            created_contact = True
        else:
            contact_update = ContactUpdate(
                decision_role=contact.decision_role or profile["decision_role"],
                responsibility_area=contact.responsibility_area or profile["responsibility_area"],
                preferred_language=contact.preferred_language or profile["preferred_language"],
            )
            if contact_update.model_dump(exclude_unset=True):
                contact = await self._contact_repo.update(contact, contact_update)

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
                    customer_type=profile["customer_type"],
                    application_scenario=profile["application_scenario"],
                    interested_equipment=profile["equipment_interest"],
                    interested_consumables=profile["consumables_interest"],
                    target_market=profile["target_market"],
                    purchase_cycle=profile["purchase_cycle"],
                    sample_required=profile["sample_required"],
                    follow_stage=profile["follow_stage"],
                    competitor_brand="",
                    expected_close_date="",
                    sample_records=[],
                    quote_records=[],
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
                customer_type=lead.customer_type or profile["customer_type"],
                application_scenario=lead.application_scenario or profile["application_scenario"],
                interested_equipment=lead.interested_equipment or profile["equipment_interest"],
                interested_consumables=lead.interested_consumables or profile["consumables_interest"],
                target_market=lead.target_market or profile["target_market"],
                purchase_cycle=lead.purchase_cycle or profile["purchase_cycle"],
                sample_required=lead.sample_required or profile["sample_required"],
                follow_stage=lead.follow_stage or profile["follow_stage"],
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
                "social_links": payload.social_links,
                "provider": payload.source_label,
                "owner_name": payload.owner_name,
                "contact_name": contact.name,
                "contact_email": contact.email,
                "contact_phone": contact.phone,
                "contact_position": contact.position,
                "customer_type": profile["customer_type"],
                "application_scenario": profile["application_scenario"],
                "target_market": profile["target_market"],
                "equipment_interest": profile["equipment_interest"],
                "consumables_interest": profile["consumables_interest"],
                "purchase_cycle": profile["purchase_cycle"],
                "sample_required": profile["sample_required"],
                "follow_stage": profile["follow_stage"],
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

    async def verify_external_company(
        self,
        company: AISearchExternalCompany,
        *,
        query: str = "",
    ) -> AISearchVerificationResponse:
        evidence: list[str] = []
        risks: list[str] = []
        score = 20

        if company.website.startswith(("http://", "https://")):
            score += 20
            evidence.append(f"存在标准官网链接：{company.website}")
        else:
            risks.append("缺少标准官网 URL，需要人工确认企业真实性")

        if company.source_url.startswith(("http://", "https://")):
            score += 15
            evidence.append(f"存在公开来源链接：{company.source_url}")
        elif company.source_label != "mock-web":
            score += 8
            evidence.append(f"来源标记为：{company.source_label}")
        else:
            risks.append("候选来源为系统样本，不能直接视为真实企业")

        if company.verified_at:
            score += 8
            evidence.append(f"来源核验日期：{company.verified_at}")

        social_links = {k: v for k, v in company.social_links.items() if v.startswith(("http://", "https://"))}
        if social_links:
            score += min(12, len(social_links) * 4)
            evidence.append("发现企业公开社媒：" + "、".join(social_links.keys()))
        else:
            risks.append("未发现已整理的官方社媒链接")

        if company.signals:
            score += min(15, len(company.signals) * 3)
            evidence.extend(company.signals[:4])
        else:
            risks.append("缺少公开业务信号")

        keywords = set(self._extract_keywords(query))
        if keywords:
            haystack = " ".join([company.name, company.industry, company.summary, *company.signals]).casefold()
            overlap = [keyword for keyword in keywords if keyword in haystack]
            if overlap:
                score += min(10, len(overlap) * 3)
                evidence.append("与搜索意图匹配：" + "、".join(overlap[:5]))
            else:
                risks.append("与当前搜索意图的关键词重合较少")

        score = max(0, min(100, score))
        if score >= 75:
            status = "verified"
            action = "建议加入客户池，并优先由销售确认采购/设备负责人。"
        elif score >= 50:
            status = "needs_review"
            action = "建议先人工复核官网和社媒，再加入客户池。"
        else:
            status = "rejected"
            action = "暂不建议自动加入客户池，可补充公开来源后重新背调。"

        heuristic_result = AISearchVerificationResponse(
            company=company,
            verification_score=score,
            status=status,
            summary=f"{company.name} 背调评分 {score}，状态为 {status}。",
            evidence=evidence,
            risks=risks,
            recommended_action=action,
            can_add_to_crm=score >= 50,
            used_ai=False,
            verifier="heuristic",
        )
        ai_result = await self._verify_external_company_with_llm(
            company,
            query=query,
            heuristic_result=heuristic_result,
        )
        return ai_result or heuristic_result

    async def _verify_external_company_with_llm(
        self,
        company: AISearchExternalCompany,
        *,
        query: str,
        heuristic_result: AISearchVerificationResponse,
    ) -> AISearchVerificationResponse | None:
        if not self._has_llm_configured():
            return None
        try:
            provider = LLMFactory.create()
            raw = await provider.chat(
                [
                    {
                        "role": "system",
                        "content": (
                            "You are an independent B2B due-diligence verifier for an AI sales CRM. "
                            "Return only compact JSON. Do not invent facts beyond the provided candidate, "
                            "public source fields, website, social links, and signals. Use Chinese for user-facing text."
                        ),
                    },
                    {
                        "role": "user",
                        "content": self._build_verification_prompt(
                            company,
                            query=query,
                            heuristic_result=heuristic_result,
                        ),
                    },
                ],
                temperature=0.1,
                max_tokens=700,
            )
            payload = self._extract_json_object(raw)
            score = int(payload.get("verification_score", heuristic_result.verification_score))
            score = max(0, min(100, score))
            status = str(payload.get("status", heuristic_result.status)).strip() or heuristic_result.status
            if status not in {"verified", "needs_review", "rejected"}:
                status = "verified" if score >= 75 else "needs_review" if score >= 50 else "rejected"
            evidence = self._string_list(payload.get("evidence")) or heuristic_result.evidence
            risks = self._string_list(payload.get("risks")) or heuristic_result.risks
            recommended_action = str(payload.get("recommended_action", "")).strip() or heuristic_result.recommended_action
            summary = str(payload.get("summary", "")).strip() or heuristic_result.summary
            can_add_to_crm = bool(payload.get("can_add_to_crm", score >= 50 and status != "rejected"))
            return AISearchVerificationResponse(
                company=company,
                verification_score=score,
                status=status,
                summary=summary,
                evidence=evidence[:8],
                risks=risks[:6],
                recommended_action=recommended_action,
                can_add_to_crm=can_add_to_crm,
                used_ai=True,
                verifier=f"llm:{provider.chat_model}",
            )
        except (LLMProviderError, ValueError, json.JSONDecodeError, TypeError):
            return None

    def _has_llm_configured(self) -> bool:
        provider = settings.llm_provider
        if provider == "openai":
            return bool(settings.openai_api_key.strip())
        if provider == "anthropic":
            return bool(settings.anthropic_api_key.strip())
        if provider == "gemini":
            return bool(settings.gemini_api_key.strip())
        return False

    def _build_verification_prompt(
        self,
        company: AISearchExternalCompany,
        *,
        query: str,
        heuristic_result: AISearchVerificationResponse,
    ) -> str:
        payload = {
            "search_query": query,
            "candidate": company.model_dump(),
            "heuristic_review": {
                "verification_score": heuristic_result.verification_score,
                "status": heuristic_result.status,
                "evidence": heuristic_result.evidence,
                "risks": heuristic_result.risks,
                "recommended_action": heuristic_result.recommended_action,
            },
            "required_json_schema": {
                "verification_score": "integer 0-100",
                "status": "verified | needs_review | rejected",
                "summary": "Chinese one sentence",
                "evidence": ["Chinese evidence bullet"],
                "risks": ["Chinese risk bullet"],
                "recommended_action": "Chinese next action",
                "can_add_to_crm": "boolean",
            },
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    def _extract_json_object(self, raw: str) -> dict[str, Any]:
        text = raw.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
            text = re.sub(r"\s*```$", "", text)
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, flags=re.S)
            if not match:
                raise
            parsed = json.loads(match.group(0))
        if not isinstance(parsed, dict):
            raise ValueError("verification response must be a JSON object")
        return parsed

    def _string_list(self, value: object) -> list[str]:
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if isinstance(value, str) and value.strip():
            return [value.strip()]
        return []

    def _infer_import_profile(self, payload: AISearchAddToCRMRequest) -> dict[str, str | bool]:
        text = " ".join(
            [
                payload.industry,
                payload.location,
                payload.summary,
                *payload.why_matched,
                *payload.signals,
            ]
        ).casefold()

        customer_type = "终端工厂"
        if any(token in text for token in ("代理", "经销", "dealer", "distributor", "channel")):
            customer_type = "代理商/经销商"
        elif any(token in text for token in ("标签", "label")):
            customer_type = "标签印刷厂"
        elif any(token in text for token in ("广告", "喷绘", "sign", "display")):
            customer_type = "广告喷绘公司"
        elif any(token in text for token in ("包装", "彩盒", "packaging", "carton")):
            customer_type = "包装印刷厂"

        application_scenario = "综合印刷"
        if any(token in text for token in ("标签", "label")):
            application_scenario = "标签印刷"
        elif any(token in text for token in ("广告", "喷绘", "写真", "display", "sign")):
            application_scenario = "广告喷绘"
        elif any(token in text for token in ("包装", "彩盒", "瓦楞", "packaging", "carton")):
            application_scenario = "包装印刷"
        elif any(token in text for token in ("纺织", "印花", "textile", "garment")):
            application_scenario = "纺织印花"

        equipment_interest = "数码打印设备"
        if any(token in text for token in ("uv", "平板")):
            equipment_interest = "UV 平板机"
        elif any(token in text for token in ("label", "标签")):
            equipment_interest = "标签数码机"
        elif any(token in text for token in ("wide format", "喷绘", "写真", "latex")):
            equipment_interest = "大幅面喷绘设备"
        elif any(token in text for token in ("packaging", "包装", "carton", "彩盒")):
            equipment_interest = "包装数码印刷设备"

        consumables_interest = "通用墨水与打印介质"
        if any(token in text for token in ("ink", "墨水")):
            consumables_interest = "工业墨水"
        elif any(token in text for token in ("label", "标签")):
            consumables_interest = "标签材料与墨水"
        elif any(token in text for token in ("喷绘", "banner", "vinyl", "pvc")):
            consumables_interest = "喷绘介质与墨水"
        elif any(token in text for token in ("textile", "转印", "fabric")):
            consumables_interest = "转印纸与纺织墨水"

        target_market = self._infer_target_market(payload.location)
        purchase_cycle = "待确认"
        if any(token in text for token in ("urgent", "紧急", "近期", "immediate")):
            purchase_cycle = "1个月内"
        elif any(token in text for token in ("quarter", "季度", "本季")):
            purchase_cycle = "季度内"
        elif any(token in text for token in ("sample", "打样", "proof", "测试")):
            purchase_cycle = "打样后评估"

        sample_required = any(token in text for token in ("sample", "打样", "proof", "测试"))
        follow_stage = "初步接触"
        if customer_type == "代理商/经销商":
            follow_stage = "渠道洽谈"
        if sample_required:
            follow_stage = "打样跟进"
        decision_role = "影响者"
        responsibility_area = "采购"
        if "代理商/经销商" in customer_type:
            decision_role = "决策人"
            responsibility_area = "渠道"
        elif any(token in text for token in ("factory", "工厂", "生产", "产线")):
            responsibility_area = "生产"

        preferred_language = self._infer_language(target_market)

        customer_type = payload.customer_type_override.strip() or customer_type
        if payload.sample_required_override is not None:
            sample_required = payload.sample_required_override
        purchase_cycle = payload.purchase_cycle_override.strip() or purchase_cycle
        follow_stage = payload.follow_stage_override.strip() or follow_stage

        return {
            "customer_type": customer_type,
            "application_scenario": application_scenario,
            "target_market": target_market,
            "equipment_interest": equipment_interest,
            "consumables_interest": consumables_interest,
            "purchase_cycle": purchase_cycle,
            "sample_required": sample_required,
            "follow_stage": follow_stage,
            "decision_role": decision_role,
            "responsibility_area": responsibility_area,
            "preferred_language": preferred_language,
        }

    def _infer_target_market(self, location: str) -> str:
        normalized = location.casefold()
        if any(token in normalized for token in ("德国", "法国", "西班牙", "意大利", "europe", "germany", "hamburg")):
            return "欧洲"
        if any(token in normalized for token in ("mexico", "墨西哥", "latam", "拉美", "colombia", "哥伦比亚")):
            return "拉美"
        if any(token in normalized for token in ("dubai", "阿联酋", "middle east", "中东")):
            return "中东"
        if any(token in normalized for token in ("singapore", "新加坡", "malaysia", "thailand", "vietnam", "东南亚")):
            return "东南亚"
        if any(token in normalized for token in ("australia", "悉尼", "南非", "africa")):
            return "海外其他区域"
        return "待确认"

    def _infer_language(self, target_market: str) -> str:
        if target_market == "拉美":
            return "西班牙语"
        if target_market == "欧洲":
            return "英文"
        if target_market == "中东":
            return "英文"
        return "中文"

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
        dataset_results = self._search_local_dataset_companies(query, limit=max(limit * 3, limit))
        web_results = await self._search_web_companies(query, limit=max(limit * 2, limit))
        real_results = [*dataset_results, *web_results]
        mock_results = self._mock_external_companies(query, limit * 2) if settings.ai_search_include_mock else []
        if not real_results and settings.ai_search_include_mock:
            return self._merge_external_results(mock_results, limit)
        if settings.ai_search_provider == "api" and settings.ai_search_api_base_url.strip():
            return self._merge_external_results([*real_results, *mock_results], limit)
        if settings.ai_search_provider == "hybrid":
            return self._merge_external_results([*real_results, *mock_results], limit)
        return self._merge_external_results([*real_results, *mock_results], limit)

    async def _search_web_companies(self, query: str, limit: int) -> list[AISearchExternalCompany]:
        if settings.ai_search_web_provider == "none" or not settings.ai_search_web_api_key.strip():
            return []
        if settings.ai_search_web_provider == "brave":
            seeds = await self._search_brave_companies(query, limit)
        else:
            seeds = []
        if not seeds:
            return []
        return self._score_external_candidates(
            seeds,
            query,
            limit,
            default_source_label=f"{settings.ai_search_web_provider}-web",
        )

    async def _search_brave_companies(self, query: str, limit: int) -> list[_ExternalCompanySeed]:
        def run_request() -> list[_ExternalCompanySeed]:
            params = parse.urlencode(
                {
                    "q": f"{query} company official website LinkedIn packaging printing label",
                    "count": min(max(limit, 1), 20),
                    "search_lang": "en",
                    "safesearch": "moderate",
                }
            )
            base_url = settings.ai_search_web_base_url.strip() or "https://api.search.brave.com/res/v1/web/search"
            req = request.Request(
                f"{base_url}?{params}",
                headers={
                    "Accept": "application/json",
                    "X-Subscription-Token": settings.ai_search_web_api_key.strip(),
                },
                method="GET",
            )
            try:
                with request.urlopen(req, timeout=15) as response:  # noqa: S310
                    payload = json.loads(response.read().decode("utf-8"))
            except (OSError, URLError, json.JSONDecodeError):
                return []

            items = payload.get("web", {}).get("results", [])
            if not isinstance(items, list):
                return []

            seeds: list[_ExternalCompanySeed] = []
            verified_at = datetime.now(UTC).date().isoformat()
            for item in items:
                if not isinstance(item, dict):
                    continue
                title = str(item.get("title", "")).strip()
                url = str(item.get("url", "")).strip()
                description = str(item.get("description", "")).strip()
                if not title or not url.startswith(("http://", "https://")):
                    continue
                company_name = self._clean_search_result_title(title)
                if not company_name:
                    continue
                seeds.append(
                    _ExternalCompanySeed(
                        name=company_name,
                        website=url,
                        location="",
                        industry="待 AI 背调确认",
                        company_size="",
                        summary=description[:1000],
                        signals=[description] if description else ["Brave Search 返回的公开网页结果"],
                        source_label="brave-web-search",
                        source_url=url,
                        verified_at=verified_at,
                    )
                )
            return seeds

        return await asyncio.to_thread(run_request)

    def _mock_external_companies(self, query: str, limit: int) -> list[AISearchExternalCompany]:
        seeds = self._build_external_seed_pool(query)
        return self._score_external_candidates(seeds, query, limit, default_source_label="mock-web")

    def _search_local_dataset_companies(self, query: str, limit: int) -> list[AISearchExternalCompany]:
        seeds = self._load_external_dataset_records()
        if not seeds:
            return []
        return self._score_external_candidates(seeds, query, limit, default_source_label="public-dataset")

    def _score_external_candidates(
        self,
        seeds: list[_ExternalCompanySeed],
        query: str,
        limit: int,
        *,
        default_source_label: str,
    ) -> list[AISearchExternalCompany]:
        keywords = self._extract_keywords(query)
        query_lower = query.casefold()
        scored: list[tuple[int, AISearchExternalCompany]] = []
        for seed in seeds:
            haystack = self._build_external_search_context(seed)
            overlap = sum(1 for keyword in keywords if keyword in haystack)
            confidence = self._calculate_external_confidence(seed, query_lower=query_lower, overlap=overlap)
            if confidence < settings.ai_search_min_confidence:
                continue
            why_matched = self._build_external_match_reasons(seed, query_lower, overlap)
            signals = list(seed.signals)
            if seed.source_url:
                signals.append(f"公开来源：{seed.source_url}")
            if seed.verified_at:
                signals.append(f"核验日期：{seed.verified_at}")
            social_links = dict(seed.social_links or {})
            for platform, url in social_links.items():
                signals.append(f"社媒 {platform}：{url}")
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
                        signals=signals,
                        source_label=seed.source_label or default_source_label,
                        source_url=seed.source_url,
                        verified_at=seed.verified_at,
                        social_links=social_links,
                    ),
                )
            )
        scored.sort(key=lambda item: (item[0], item[1].name), reverse=True)
        return [item for _, item in scored[:limit]]

    def _clean_search_result_title(self, title: str) -> str:
        cleaned = re.sub(r"<[^>]+>", "", title)
        cleaned = re.sub(r"\s+", " ", cleaned).strip(" -|")
        cleaned = re.sub(r"\s*[-|]\s*(official site|official website|home|linkedin|facebook|youtube).*$", "", cleaned, flags=re.I)
        cleaned = re.sub(r"\s*\|\s*(official site|official website|home|linkedin|facebook|youtube).*$", "", cleaned, flags=re.I)
        return cleaned[:255].strip()

    def _calculate_external_confidence(self, seed: _ExternalCompanySeed, *, query_lower: str, overlap: int) -> int:
        haystack = self._build_external_search_context(seed)
        confidence = 36 + overlap * 8
        asks_dealer = any(token in query_lower for token in ("代理", "经销", "渠道", "dealer", "distributor"))
        matches_dealer = any(token in haystack for token in ("代理", "经销", "渠道", "dealer", "distributor", "channel"))
        asks_label = any(token in query_lower for token in ("标签", "label"))
        matches_label = any(token in haystack for token in ("标签", "label"))
        asks_packaging = any(token in query_lower for token in ("包装", "彩盒", "瓦楞", "packaging", "carton"))
        matches_packaging = any(token in haystack for token in ("包装", "彩盒", "瓦楞", "packaging", "carton"))
        asks_middle_east = any(token in query_lower for token in ("中东", "海湾", "middle east", "gulf"))
        matches_middle_east = any(
            token in haystack for token in ("中东", "海湾", "middle east", "gulf", "沙特", "阿联酋", "迪拜", "利雅得", "沙迦")
        )
        asks_latam = any(token in query_lower for token in ("拉美", "latam", "南美"))
        matches_latam = any(token in haystack for token in ("拉美", "latam", "南美", "巴西", "智利", "秘鲁", "哥伦比亚", "墨西哥"))
        asks_europe = any(token in query_lower for token in ("欧洲", "europe", "欧盟"))
        matches_europe = any(
            token in haystack for token in ("欧洲", "europe", "eu", "德国", "意大利", "西班牙", "波兰", "米兰", "瓦伦西亚", "汉堡")
        )
        if seed.website.strip():
            confidence += 8
        if seed.location.strip():
            confidence += 4
        if seed.industry.strip():
            confidence += 6
        if any(token in haystack for token in ("import", "进口", "buyer", "采购", "procurement", "sourcing")):
            confidence += 10
        if any(token in haystack for token in ("export", "出口", "trade", "global", "overseas", "跨境")):
            confidence += 8
        if any(token in haystack for token in ("印刷", "包装", "喷绘", "标签", "printer", "printing")) and any(
            token in query_lower for token in ("印刷", "包装", "喷绘", "标签", "广告", "printer", "printing")
        ):
            confidence += 12
        if any(token in haystack for token in ("代理", "经销", "dealer", "distributor")) and any(
            token in query_lower for token in ("代理", "经销", "渠道", "dealer", "distributor")
        ):
            confidence += 8
        if any(token in query_lower for token in ("中东", "海湾", "middle east", "gulf")) and any(
            token in haystack for token in ("中东", "海湾", "middle east", "gulf", "沙特", "阿联酋", "迪拜", "利雅得", "沙迦")
        ):
            confidence += 10
        if any(token in query_lower for token in ("拉美", "latam", "南美")) and any(
            token in haystack for token in ("拉美", "latam", "南美", "巴西", "智利", "秘鲁", "哥伦比亚", "墨西哥")
        ):
            confidence += 10
        if any(token in query_lower for token in ("欧洲", "europe", "欧盟")) and any(
            token in haystack for token in ("欧洲", "europe", "德国", "意大利", "西班牙", "波兰", "米兰", "瓦伦西亚", "汉堡")
        ):
            confidence += 10
        if any(token in query_lower for token in ("售后", "安装", "备件", "渠道")) and any(
            token in haystack for token in ("售后", "安装", "备件", "channel", "dealer", "distributor", "spare parts")
        ):
            confidence += 8
        if asks_dealer and not matches_dealer:
            confidence -= 18
        if asks_label and not matches_label:
            confidence -= 12
        if asks_packaging and not matches_packaging:
            confidence -= 10
        if asks_middle_east and not matches_middle_east:
            confidence -= 18
        if asks_latam and not matches_latam:
            confidence -= 18
        if asks_europe and not matches_europe:
            confidence -= 18
        if any(token in seed.source_label.casefold() for token in ("custom", "海关")):
            confidence += 10
        elif any(token in seed.source_label.casefold() for token in ("exhibition", "expo", "展会")):
            confidence += 6
        elif any(token in seed.source_label.casefold() for token in ("directory", "yellow", "黄页")):
            confidence += 4
        return max(20, min(98, confidence))

    def _merge_external_results(
        self,
        candidates: list[AISearchExternalCompany],
        limit: int,
    ) -> list[AISearchExternalCompany]:
        deduped: dict[str, AISearchExternalCompany] = {}
        for item in candidates:
            key = self._normalize_company_key(item.name, item.website)
            current = deduped.get(key)
            if current is None or item.confidence > current.confidence:
                deduped[key] = item
        ranked = sorted(deduped.values(), key=lambda item: (item.confidence, item.name), reverse=True)
        return ranked[:limit]

    def _normalize_company_key(self, name: str, website: str) -> str:
        if website.strip():
            return website.strip().casefold()
        return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", name.casefold())

    def _load_external_dataset_records(self) -> list[_ExternalCompanySeed]:
        root = Path(settings.ai_search_data_dir)
        if not root.exists():
            return []
        seeds: list[_ExternalCompanySeed] = []
        for file_path in sorted(root.glob("*")):
            if file_path.name.endswith("_template.csv"):
                continue
            if file_path.suffix.lower() == ".json":
                seeds.extend(self._read_external_json(file_path))
            elif file_path.suffix.lower() == ".csv":
                seeds.extend(self._read_external_csv(file_path))
        return seeds

    def _read_external_json(self, file_path: Path) -> list[_ExternalCompanySeed]:
        try:
            raw = json.loads(file_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return []
        records = raw.get("items", []) if isinstance(raw, dict) else raw
        if not isinstance(records, list):
            return []
        return [
            seed
            for item in records
            if isinstance(item, dict)
            for seed in [self._seed_from_record(item, default_source_label=file_path.stem)]
            if seed.name.strip()
        ]

    def _read_external_csv(self, file_path: Path) -> list[_ExternalCompanySeed]:
        try:
            with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                return [
                    seed
                    for row in reader
                    for seed in [self._seed_from_record(dict(row), default_source_label=file_path.stem)]
                    if seed.name.strip()
                ]
        except Exception:  # noqa: BLE001
            return []

    def _seed_from_record(self, record: dict[str, object], *, default_source_label: str) -> _ExternalCompanySeed:
        def pick(*keys: str) -> str:
            for key in keys:
                value = record.get(key)
                if value is None:
                    continue
                text = str(value).strip()
                if text:
                    return text
            return ""

        raw_signals = record.get("signals") or record.get("evidence") or record.get("tags") or []
        if isinstance(raw_signals, str):
            signals = [item.strip() for item in re.split(r"[|,，;；]", raw_signals) if item.strip()]
        elif isinstance(raw_signals, list):
            signals = [str(item).strip() for item in raw_signals if str(item).strip()]
        else:
            signals = []
        raw_social_links = record.get("social_links") or record.get("socials") or {}
        social_links: dict[str, str] = {}
        if isinstance(raw_social_links, dict):
            social_links = {
                str(platform).strip(): str(url).strip()
                for platform, url in raw_social_links.items()
                if str(platform).strip() and str(url).strip()
            }
        elif isinstance(raw_social_links, list):
            for item in raw_social_links:
                if not isinstance(item, dict):
                    continue
                platform = str(item.get("platform", "")).strip()
                url = str(item.get("url", "")).strip()
                if platform and url:
                    social_links[platform] = url
        return _ExternalCompanySeed(
            name=pick("name", "company_name", "company"),
            website=pick("website", "site", "url"),
            location=pick("location", "country", "city", "region"),
            industry=pick("industry", "category", "segment"),
            company_size=pick("company_size", "size", "employee_range"),
            summary=pick("summary", "description", "profile"),
            signals=signals,
            source_label=pick("source_label", "source") or default_source_label,
            source_url=pick("source_url", "source_link", "reference_url", "url_source"),
            verified_at=pick("verified_at", "verified_date", "crawled_at"),
            social_links=social_links,
        )

    def _resolve_external_mode(self) -> str:
        dataset_available = bool(self._load_external_dataset_records())
        if settings.ai_search_provider == "api" and settings.ai_search_api_base_url.strip():
            return "api+public-dataset" if dataset_available else "api"
        if dataset_available:
            return "hybrid-public-dataset"
        return "mock-seed"

    def _build_external_seed_pool(self, query: str) -> list[_ExternalCompanySeed]:
        base = [
            _ExternalCompanySeed(
                name="VisionWide Advertising Print LLC",
                website="https://www.visionwide-print.example",
                location="阿联酋迪拜",
                industry="广告喷绘",
                company_size="200-500",
                summary="主营户外广告喷绘、商场展示和会展画面制作，具备大幅面打印设备升级需求。",
                signals=["官网展示大幅面广告案例", "持续采购喷绘材料", "在中东有多城市交付能力"],
            ),
            _ExternalCompanySeed(
                name="EuroPack Digital Packaging GmbH",
                website="https://www.europack-digital.example",
                location="德国汉堡",
                industry="包装印刷",
                company_size="1000+",
                summary="专注彩盒、瓦楞纸箱和短版包装印刷，适合跟进数码印刷设备、后道方案与配套耗材。",
                signals=["官网强调短版包装生产", "有多条包装印刷产线", "持续关注高效率换单生产"],
            ),
            _ExternalCompanySeed(
                name="LabelWorks LATAM S.A.",
                website="https://www.labelworks-latam.example",
                location="墨西哥城",
                industry="标签印刷",
                company_size="500-1000",
                summary="服务食品、日化和物流行业标签订单，具备标签印刷设备、墨水和材料持续采购场景。",
                signals=["官网展示卷对卷标签案例", "覆盖饮料与物流客户", "强调稳定耗材供应"],
            ),
            _ExternalCompanySeed(
                name="Andes Textile Print Factory",
                website="https://www.andes-textile-print.example",
                location="哥伦比亚波哥大",
                industry="纺织印花",
                company_size="100-200",
                summary="主营运动服和家纺印花，存在工业打印机与转印耗材采购机会。",
                signals=["对外发布数码印花样品", "重点展示柔性生产能力", "有持续色彩管理需求"],
            ),
            _ExternalCompanySeed(
                name="Africa Print Distribution Hub",
                website="https://www.africa-print-distribution.example",
                location="南非约翰内斯堡",
                industry="设备代理/经销",
                company_size="200-500",
                summary="覆盖非洲多国的打印设备代理和耗材分销，适合跟进渠道合作和备件补货。",
                signals=["拥有本地安装服务团队", "同时经营设备和耗材", "覆盖多国经销网络"],
            ),
            _ExternalCompanySeed(
                name="Pacific Sign & Display Pty",
                website="https://www.pacific-sign-display.example",
                location="澳大利亚悉尼",
                industry="广告喷绘/展示制作",
                company_size="50-100",
                summary="面向零售连锁和商业空间提供展示制作，适合切入 UV 打印设备和展示材料供应。",
                signals=["官网展示商超与展会项目", "存在样机打样需求", "重视色彩稳定与交付速度"],
            ),
        ]
        keywords = self._extract_keywords(query)
        dynamic = [
            _ExternalCompanySeed(
                name=f"{keywords[0].capitalize() if keywords else 'Global'} Print Solutions Network",
                website="https://www.global-print-solutions.example",
                location="新加坡",
                industry="包装印刷/渠道合作",
                company_size="300-800",
                summary="模拟全网搜索返回的潜在印刷行业客户，聚焦设备升级、样机测试和耗材供应合作。",
                signals=["公开展示多国项目交付案例", "官网出现设备升级与色彩管理关键词", "支持海外渠道合作"],
            )
        ]
        return [*dynamic, *base]

    def _build_external_search_context(self, seed: _ExternalCompanySeed) -> str:
        region_tokens: list[str] = []
        location = seed.location.casefold()
        if any(token in location for token in ("dubai", "riyadh", "sharjah", "阿联酋", "沙特", "中东")):
            region_tokens.extend(["中东", "middle east", "gulf", "海湾"])
        if any(token in location for token in ("mexico", "colombia", "peru", "brazil", "chile", "拉美", "巴西", "智利", "秘鲁", "哥伦比亚", "墨西哥")):
            region_tokens.extend(["拉美", "latam", "south america", "南美"])
        if any(token in location for token in ("germany", "italy", "spain", "poland", "德国", "意大利", "西班牙", "波兰", "欧洲")):
            region_tokens.extend(["欧洲", "europe", "eu"])
        return " ".join(
            [
                seed.name,
                seed.industry,
                seed.company_size,
                seed.location,
                seed.summary,
                seed.source_label,
                seed.source_url,
                *seed.signals,
                *region_tokens,
            ]
        ).casefold()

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
        if any(token in query_lower for token in ("采购", "设备", "打印机", "耗材", "样机", "代理", "经销")):
            reasons.append("官网公开信号显示其存在设备采购、渠道合作或耗材补货场景")
        if any(token in seed.source_label.casefold() for token in ("custom", "海关")):
            reasons.append("来源包含海关/贸易类线索，可作为高价值买家候选")
        elif any(token in seed.source_label.casefold() for token in ("exhibition", "expo", "展会")):
            reasons.append("来源包含展会/参展商名录，适合优先开发")
        elif any(token in seed.source_label.casefold() for token in ("directory", "yellow", "黄页")):
            reasons.append("来源包含行业黄页/目录，适合作为低成本初筛线索")
        elif seed.source_label != "mock-web":
            reasons.append(f"来源于公开线索库：{seed.source_label}")
        else:
            reasons.append("当前由系统内置行业样本补充，后续可叠加海关、展会或黄页数据文件")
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

    async def _persist_company_public_profile(self, company: Company, payload: AISearchAddToCRMRequest) -> Company:
        research_result = dict(company.research_result or {})
        public_profile = dict(research_result.get("public_profile") or {})
        public_profile.update(
            {
                "source": "ai_search_public_profile",
                "source_label": payload.source_label,
                "source_url": payload.source_url,
                "verified_at": payload.verified_at,
                "website": payload.website,
                "summary": payload.summary,
                "signals": payload.signals,
                "why_matched": payload.why_matched,
                "social_links": payload.social_links,
            }
        )
        research_result["public_profile"] = public_profile
        company.research_result = research_result
        if payload.summary.strip() and not company.research_summary.strip():
            company.research_summary = payload.summary.strip()[:1000]
        return await self._company_repo.save(company)

    def _extract_keywords(self, query: str) -> list[str]:
        query_lower = query.casefold()
        tokens = re.split(r"[\s,，。；;、/]+", query_lower)
        stopwords = {"找", "搜索", "企业", "公司", "客户", "相关", "的", "和", "以及", "我", "想要"}
        keywords = [token for token in tokens if token and token not in stopwords]
        phrase_keywords = {
            "包装": ["包装", "packaging", "package", "carton", "folding carton", "corrugated"],
            "彩盒": ["彩盒", "carton", "folding carton", "packaging"],
            "瓦楞": ["瓦楞", "corrugated", "carton", "packaging"],
            "标签": ["标签", "label", "labels", "labeling"],
            "标贴": ["标贴", "label", "labels"],
            "印刷": ["印刷", "printing", "print"],
            "喷绘": ["喷绘", "wide format", "sign", "display"],
            "广告": ["广告", "sign", "display", "wide format"],
            "代理": ["代理", "dealer", "distributor", "channel"],
            "经销": ["经销", "dealer", "distributor", "channel"],
            "渠道": ["渠道", "channel", "dealer", "distributor"],
            "中东": ["中东", "middle east", "gulf", "dubai", "riyadh"],
            "拉美": ["拉美", "latam", "latin america", "south america", "mexico", "brazil"],
            "欧洲": ["欧洲", "europe", "eu", "germany", "italy", "spain"],
            "食品": ["食品", "food", "beverage"],
            "饮料": ["饮料", "beverage", "drink"],
            "医药": ["医药", "pharma", "pharmaceutical", "healthcare"],
            "化妆品": ["化妆品", "cosmetic", "beauty"],
        }
        for marker, expanded in phrase_keywords.items():
            if marker in query_lower:
                keywords.extend(expanded)
        return list(dict.fromkeys(keyword for keyword in keywords if keyword and keyword not in stopwords))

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
        fallback_name = f"{company_name} 采购负责人".strip()
        return {
            "name": payload.contact_name.strip() or fallback_name,
            "email": payload.contact_email.strip(),
            "phone": payload.contact_phone.strip(),
            "position": payload.contact_position.strip() or "采购负责人",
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
            return "当前知识库没有命中产品手册、应用案例或行业资料，后续上传后会显著增强搜索效果。"
        top = results[0]
        return f"知识库命中 {len(results)} 条内容，最相关资料来自「{top.file_name or top.document_id or top.id}」。"

    def _build_external_summary(self, results: list[AISearchExternalCompany]) -> str:
        if not results:
            return "当前没有生成外部行业客户候选结果。建议补充海关名录、展会名单或行业黄页 CSV/JSON 数据。"
        dataset_hits = sum(1 for item in results if item.source_label != "mock-web")
        return (
            f"已生成 {len(results)} 条外部企业候选，其中 {dataset_hits} 条来自公开线索库，"
            f"{len(results) - dataset_hits} 条来自系统行业样本补全，当前按证据完整度与行业相关度排序。"
        )

    def _build_overall_summary(self, query: str, *, crm_count: int, knowledge_count: int, external_count: int) -> str:
        return (
            f"已完成统一 AI 搜索：针对“{query}”聚合了 {external_count} 条外部客户候选、"
            f"{crm_count} 条 CRM 内部匹配和 {knowledge_count} 条产品知识线索。"
            "当前外部结果优先使用公开线索库（海关/展会/黄页/官网整理文件），再用系统行业样本补全。"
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
                    title="优先调研目标印刷客户",
                    description=f"建议先整理「{top_external.name}」的产线、应用场景和渠道结构，再决定是否录入 CRM。",
                    action_type="research",
                    target_path="/ai-search",
                )
            )
        if crm_count:
            top_crm = crm_results[0]
            actions.append(
                AISearchRecommendedAction(
                    title="跟进内部高匹配客户",
                    description=f"内部最匹配线索是「{top_crm.lead_name}」，可直接查看设备需求、评分与需求分析。",
                    action_type="open_crm",
                    target_path=f"/leads/{top_crm.lead_id}",
                )
            )
        if knowledge_count == 0:
            actions.append(
                AISearchRecommendedAction(
                    title="补充产品知识资料",
                    description="建议上传产品手册、样机参数、耗材说明和行业案例，以便统一搜索返回更强的语义证据。",
                    action_type="upload_knowledge",
                    target_path="/knowledge",
                )
            )
        else:
            actions.append(
                AISearchRecommendedAction(
                    title="沉淀客户开发结论",
                    description=f"将“{query}”对应的客户画像、设备需求和竞品观察沉淀到知识库，便于团队复用。",
                    action_type="knowledge_note",
                    target_path="/knowledge",
                )
            )
        return actions[:4]
