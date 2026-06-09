from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path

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
        if settings.ai_search_provider == "api" and settings.ai_search_api_base_url.strip():
            # 预留未来真实企业搜索 API 接入点；当前仍优先复用本地公开线索库做低成本增强。
            return self._merge_external_results([*dataset_results, *self._mock_external_companies(query, limit * 2)], limit)
        if settings.ai_search_provider == "hybrid":
            return self._merge_external_results([*dataset_results, *self._mock_external_companies(query, limit * 2)], limit)
        return self._merge_external_results([*dataset_results, *self._mock_external_companies(query, limit * 2)], limit)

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
                        source_label=seed.source_label or default_source_label,
                    ),
                )
            )
        scored.sort(key=lambda item: (item[0], item[1].name), reverse=True)
        return [item for _, item in scored[:limit]]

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
        return _ExternalCompanySeed(
            name=pick("name", "company_name", "company"),
            website=pick("website", "site", "url"),
            location=pick("location", "country", "city", "region"),
            industry=pick("industry", "category", "segment"),
            company_size=pick("company_size", "size", "employee_range"),
            summary=pick("summary", "description", "profile"),
            signals=signals,
            source_label=pick("source_label", "source") or default_source_label,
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
        return " ".join([seed.name, seed.industry, seed.company_size, seed.location, seed.summary, *seed.signals, *region_tokens]).casefold()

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
