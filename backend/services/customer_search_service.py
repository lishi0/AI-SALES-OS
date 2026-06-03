from __future__ import annotations

import json
import re
from decimal import Decimal

from core.config import settings
from llm.factory import LLMFactory
from llm.provider import LLMProviderError
from models import Company, Contact, Lead, Opportunity
from repositories import CompanyRepository, ContactRepository, LeadRepository, OpportunityRepository
from schemas.customer_search import (
    CustomerSearchCriteria,
    CustomerSearchRequest,
    CustomerSearchResponse,
    CustomerSearchResultItem,
)


class CustomerSearchService:
    def __init__(
        self,
        *,
        company_repo: CompanyRepository,
        contact_repo: ContactRepository,
        lead_repo: LeadRepository,
        opportunity_repo: OpportunityRepository,
    ) -> None:
        self._company_repo = company_repo
        self._contact_repo = contact_repo
        self._lead_repo = lead_repo
        self._opportunity_repo = opportunity_repo

    async def query(self, payload: CustomerSearchRequest) -> CustomerSearchResponse:
        companies, contacts, leads, opportunities = await self._load_entities()

        criteria, used_ai = await self._parse_query(
            payload.query,
            companies=companies,
            contacts=contacts,
            leads=leads,
        )

        items = self._score_candidates(
            query=payload.query,
            criteria=criteria,
            companies=companies,
            contacts=contacts,
            leads=leads,
            opportunities=opportunities,
            limit=payload.limit,
        )
        summary = self._build_summary(payload.query, criteria, items)
        interpreted_query = criteria.intent_summary or self._build_interpreted_query(criteria, payload.query)
        return CustomerSearchResponse(
            query=payload.query,
            interpreted_query=interpreted_query,
            used_ai=used_ai,
            total=len(items),
            applied_criteria=criteria,
            summary=summary,
            items=items,
        )

    async def _load_entities(self) -> tuple[list[Company], list[Contact], list[Lead], list[Opportunity]]:
        companies, contacts, leads, opportunities = await self._company_repo.get_all(), await self._contact_repo.get_all(), await self._lead_repo.get_all(), await self._opportunity_repo.get_all()
        return companies, contacts, leads, opportunities

    async def _parse_query(
        self,
        query: str,
        *,
        companies: list[Company],
        contacts: list[Contact],
        leads: list[Lead],
    ) -> tuple[CustomerSearchCriteria, bool]:
        heuristic = self._heuristic_parse(query, companies=companies, contacts=contacts, leads=leads)
        if not self._has_llm_configured():
            return heuristic, False

        try:
            provider = LLMFactory.create()
            prompt = self._build_parse_prompt(query, companies=companies, contacts=contacts, leads=leads)
            raw = await provider.chat(
                [
                    {
                        "role": "system",
                        "content": (
                            "你是 CRM 客户搜索查询解析助手。"
                            "请把用户的自然语言查询解析为 JSON，不能输出额外解释。"
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                max_tokens=500,
            )
            parsed = self._extract_json(raw)
            criteria = CustomerSearchCriteria.model_validate(parsed)
            if not criteria.intent_summary:
                criteria.intent_summary = self._build_interpreted_query(criteria, query)
            return self._merge_criteria(heuristic, criteria), True
        except (LLMProviderError, ValueError, json.JSONDecodeError):
            return heuristic, False

    def _score_candidates(
        self,
        *,
        query: str,
        criteria: CustomerSearchCriteria,
        companies: list[Company],
        contacts: list[Contact],
        leads: list[Lead],
        opportunities: list[Opportunity],
        limit: int,
    ) -> list[CustomerSearchResultItem]:
        company_map = {company.id: company for company in companies}
        contact_map = {contact.id: contact for contact in contacts}
        opportunities_by_lead: dict[int, list[Opportunity]] = {}
        for opportunity in opportunities:
            if opportunity.lead_id is None:
                continue
            opportunities_by_lead.setdefault(opportunity.lead_id, []).append(opportunity)

        scored: list[CustomerSearchResultItem] = []
        query_lower = query.casefold()
        explicit_constraints = self._has_explicit_constraints(criteria)

        for lead in leads:
            company = company_map.get(lead.company_id) if lead.company_id else None
            contact = contact_map.get(lead.contact_id) if lead.contact_id else None
            lead_opportunities = opportunities_by_lead.get(lead.id, [])
            candidate = self._build_candidate_item(lead, company, contact, lead_opportunities)

            result = self._evaluate_candidate(candidate, query_lower=query_lower, criteria=criteria)
            if result is None:
                continue
            if explicit_constraints and result.match_score <= 0:
                continue
            scored.append(result)

        scored.sort(key=lambda item: (item.match_score, item.lead_score, item.opportunity_count, item.lead_id), reverse=True)
        return scored[:limit]

    def _evaluate_candidate(
        self,
        candidate: CustomerSearchResultItem,
        *,
        query_lower: str,
        criteria: CustomerSearchCriteria,
    ) -> CustomerSearchResultItem | None:
        haystack_parts = [
            candidate.lead_name,
            candidate.lead_email,
            candidate.lead_phone,
            candidate.lead_status,
            candidate.lead_source,
            candidate.need_analysis_summary,
            candidate.company_name,
            candidate.company_industry,
            candidate.company_size,
            candidate.contact_name,
            candidate.contact_position,
            candidate.contact_email,
        ]
        haystack = " ".join(part for part in haystack_parts if part).casefold()
        reasons: list[str] = []
        matched_fields: list[str] = []
        score = 0

        if criteria.industries:
            matched = [
                industry
                for industry in criteria.industries
                if industry and industry.casefold() in candidate.company_industry.casefold()
            ]
            if not matched:
                return None
            score += 18
            reasons.append(f"行业匹配：{', '.join(matched)}")
            matched_fields.append("industry")

        if criteria.company_sizes:
            matched_sizes = [size for size in criteria.company_sizes if self._matches_size(candidate.company_size, size)]
            if not matched_sizes:
                return None
            score += 14
            reasons.append(f"公司规模匹配：{', '.join(matched_sizes)}")
            matched_fields.append("company_size")

        if criteria.positions:
            matched_positions = [
                position
                for position in criteria.positions
                if position and position.casefold() in candidate.contact_position.casefold()
            ]
            if not matched_positions:
                return None
            score += 14
            reasons.append(f"联系人职位匹配：{', '.join(matched_positions)}")
            matched_fields.append("contact_position")

        if criteria.sources:
            matched_sources = [source for source in criteria.sources if source and source.casefold() in candidate.lead_source.casefold()]
            if not matched_sources:
                return None
            score += 12
            reasons.append(f"线索来源匹配：{', '.join(matched_sources)}")
            matched_fields.append("lead_source")

        if criteria.statuses:
            matched_statuses = [status for status in criteria.statuses if status and status.casefold() in candidate.lead_status.casefold()]
            if not matched_statuses:
                return None
            score += 10
            reasons.append(f"线索状态匹配：{', '.join(matched_statuses)}")
            matched_fields.append("lead_status")

        if criteria.min_score is not None:
            if candidate.lead_score < criteria.min_score:
                return None
            score += min(12, max(0, candidate.lead_score - criteria.min_score) // 3 + 6)
            reasons.append(f"评分达到 {criteria.min_score} 分以上")
            matched_fields.append("lead_score")

        if criteria.max_score is not None and candidate.lead_score > criteria.max_score:
            return None

        if criteria.require_need_analysis:
            if not candidate.need_analysis_summary.strip():
                return None
            score += 10
            reasons.append("已具备需求分析结果")
            matched_fields.append("need_analysis")

        keyword_hits = 0
        for keyword in criteria.keywords:
            normalized = keyword.casefold().strip()
            if not normalized:
                continue
            if normalized in haystack:
                keyword_hits += 1
        if keyword_hits:
            score += min(22, keyword_hits * 7)
            reasons.append(f"命中 {keyword_hits} 个关键词")
            matched_fields.append("keyword")

        score += self._query_theme_bonus(query_lower, candidate)
        if score <= 0:
            return None

        unique_reasons = list(dict.fromkeys(reasons))
        unique_fields = list(dict.fromkeys(matched_fields))
        candidate.match_score = min(100, score)
        candidate.match_reasons = unique_reasons or ["与查询条件存在文本匹配"]
        candidate.matched_fields = unique_fields or ["keyword"]
        return candidate

    def _query_theme_bonus(self, query_lower: str, candidate: CustomerSearchResultItem) -> int:
        bonus = 0
        if any(token in query_lower for token in ("高质量", "优先", "重点", "高分")) and candidate.lead_score >= 70:
            bonus += 12
        if any(token in query_lower for token in ("需求", "痛点", "预算", "决策")) and candidate.need_analysis_summary:
            bonus += 10
        if "客户" in query_lower or "线索" in query_lower:
            bonus += 2
        return bonus

    def _build_candidate_item(
        self,
        lead: Lead,
        company: Company | None,
        contact: Contact | None,
        opportunities: list[Opportunity],
    ) -> CustomerSearchResultItem:
        total_amount = 0.0
        for opportunity in opportunities:
            amount = opportunity.amount
            if isinstance(amount, Decimal):
                total_amount += float(amount)
            else:
                total_amount += float(amount or 0)
        return CustomerSearchResultItem(
            lead_id=lead.id,
            lead_name=lead.name,
            lead_email=lead.email,
            lead_phone=lead.phone,
            lead_status=lead.status,
            lead_source=lead.source,
            lead_score=lead.score,
            need_analysis_summary=lead.need_analysis_summary,
            company_id=company.id if company else None,
            company_name=company.name if company else "",
            company_industry=company.industry if company else "",
            company_size=company.size if company else "",
            contact_id=contact.id if contact else None,
            contact_name=contact.name if contact else "",
            contact_position=contact.position if contact else "",
            contact_email=contact.email if contact else "",
            opportunity_count=len(opportunities),
            total_opportunity_amount=total_amount,
        )

    def _heuristic_parse(
        self,
        query: str,
        *,
        companies: list[Company],
        contacts: list[Contact],
        leads: list[Lead],
    ) -> CustomerSearchCriteria:
        query_lower = query.casefold()
        industries = self._collect_matches(query_lower, [company.industry for company in companies])
        company_sizes = self._collect_matches(query_lower, [company.size for company in companies])
        positions = self._collect_matches(query_lower, [contact.position for contact in contacts])
        sources = self._collect_matches(query_lower, [lead.source for lead in leads])
        statuses = self._collect_matches(query_lower, [lead.status for lead in leads])
        keywords = self._extract_keywords(query)
        min_score, max_score = self._extract_score_bounds(query_lower)
        require_need_analysis = any(token in query_lower for token in ("需求", "痛点", "预算", "决策", "analysis"))

        if "高质量" in query_lower or "优质" in query_lower:
            min_score = max(min_score or 0, 70)
        if "最近" in query_lower:
            keywords.append("最近")
        if "官网" in query_lower:
            sources.append("官网咨询")

        criteria = CustomerSearchCriteria(
            keywords=list(dict.fromkeys(keyword for keyword in keywords if keyword)),
            industries=industries,
            company_sizes=company_sizes,
            positions=positions,
            sources=sources,
            statuses=statuses,
            min_score=min_score,
            max_score=max_score,
            require_need_analysis=require_need_analysis,
            intent_summary="",
        )
        criteria.intent_summary = self._build_interpreted_query(criteria, query)
        return criteria

    def _build_parse_prompt(
        self,
        query: str,
        *,
        companies: list[Company],
        contacts: list[Contact],
        leads: list[Lead],
    ) -> str:
        industries = sorted({company.industry for company in companies if company.industry})
        sizes = sorted({company.size for company in companies if company.size})
        positions = sorted({contact.position for contact in contacts if contact.position})
        sources = sorted({lead.source for lead in leads if lead.source})
        statuses = sorted({lead.status for lead in leads if lead.status})
        prompt = {
            "query": query,
            "available_hints": {
                "industries": industries,
                "company_sizes": sizes,
                "positions": positions,
                "sources": sources,
                "statuses": statuses,
            },
            "output_schema": {
                "keywords": ["string"],
                "industries": ["string"],
                "company_sizes": ["string"],
                "positions": ["string"],
                "sources": ["string"],
                "statuses": ["string"],
                "min_score": 0,
                "max_score": 100,
                "require_need_analysis": False,
                "intent_summary": "一句话概括查询意图",
            },
            "rules": [
                "如果用户没有明确提到某个字段，就不要臆造。",
                "只输出 JSON。",
                "keywords 用于保留原始查询中的高价值检索词。",
            ],
        }
        return json.dumps(prompt, ensure_ascii=False)

    def _extract_json(self, raw: str) -> dict[str, object]:
        stripped = raw.strip()
        if stripped.startswith("```"):
            stripped = stripped.strip("`")
            if stripped.startswith("json"):
                stripped = stripped[4:].strip()
        match = re.search(r"\{[\s\S]*\}", stripped)
        if not match:
            raise ValueError("json not found in llm response")
        return json.loads(match.group(0))

    def _build_interpreted_query(self, criteria: CustomerSearchCriteria, query: str) -> str:
        parts: list[str] = []
        if criteria.industries:
            parts.append(f"行业：{'、'.join(criteria.industries)}")
        if criteria.company_sizes:
            parts.append(f"规模：{'、'.join(criteria.company_sizes)}")
        if criteria.positions:
            parts.append(f"职位：{'、'.join(criteria.positions)}")
        if criteria.sources:
            parts.append(f"来源：{'、'.join(criteria.sources)}")
        if criteria.statuses:
            parts.append(f"状态：{'、'.join(criteria.statuses)}")
        if criteria.min_score is not None:
            parts.append(f"评分 >= {criteria.min_score}")
        if criteria.max_score is not None:
            parts.append(f"评分 <= {criteria.max_score}")
        if criteria.require_need_analysis:
            parts.append("要求已有需求分析")
        if criteria.keywords:
            parts.append(f"关键词：{'、'.join(criteria.keywords[:4])}")
        return "；".join(parts) if parts else f"按自然语言查询“{query}”进行客户匹配"

    def _build_summary(
        self,
        query: str,
        criteria: CustomerSearchCriteria,
        items: list[CustomerSearchResultItem],
    ) -> str:
        if not items:
            return "未找到满足条件的客户，建议放宽行业、评分或职位条件后重试。"
        top = items[0]
        return (
            f"已为查询“{query}”找到 {len(items)} 条相关客户信息，"
            f"最相关的是线索「{top.lead_name}」，匹配分 {top.match_score}。"
        )

    def _collect_matches(self, query_lower: str, values: list[str]) -> list[str]:
        unique_values = []
        seen: set[str] = set()
        for value in values:
            normalized = value.strip()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            if normalized.casefold() in query_lower:
                unique_values.append(normalized)
        return unique_values

    def _extract_keywords(self, query: str) -> list[str]:
        tokens = re.split(r"[\s,，。；;、/]+", query.strip())
        stopwords = {
            "找",
            "查",
            "搜索",
            "筛选",
            "客户",
            "信息",
            "相关",
            "得到",
            "我",
            "需要",
            "帮我",
            "一下",
        }
        keywords = [token.strip() for token in tokens if token.strip() and token.strip() not in stopwords]
        if not keywords and query.strip():
            keywords.append(query.strip())
        return keywords

    def _extract_score_bounds(self, query_lower: str) -> tuple[int | None, int | None]:
        min_score: int | None = None
        max_score: int | None = None
        min_match = re.search(r"(\d{1,3})\s*分(?:以上|及以上|高于|>=|>|起)", query_lower)
        if min_match:
            min_score = min(100, int(min_match.group(1)))
        max_match = re.search(r"(\d{1,3})\s*分(?:以下|及以下|低于|<=|<)", query_lower)
        if max_match:
            max_score = min(100, int(max_match.group(1)))
        return min_score, max_score

    def _matches_size(self, actual: str, expected: str) -> bool:
        actual_normalized = actual.strip().casefold()
        expected_normalized = expected.strip().casefold()
        if not actual_normalized or not expected_normalized:
            return False
        if expected_normalized in actual_normalized or actual_normalized in expected_normalized:
            return True
        return False

    def _has_explicit_constraints(self, criteria: CustomerSearchCriteria) -> bool:
        return any(
            [
                criteria.industries,
                criteria.company_sizes,
                criteria.positions,
                criteria.sources,
                criteria.statuses,
                criteria.min_score is not None,
                criteria.max_score is not None,
                criteria.require_need_analysis,
            ]
        )

    def _has_llm_configured(self) -> bool:
        provider = settings.llm_provider
        if provider == "openai":
            return bool(settings.openai_api_key.strip())
        if provider == "anthropic":
            return bool(settings.anthropic_api_key.strip())
        if provider == "gemini":
            return bool(settings.gemini_api_key.strip())
        return False

    def _merge_criteria(
        self,
        heuristic: CustomerSearchCriteria,
        llm_criteria: CustomerSearchCriteria,
    ) -> CustomerSearchCriteria:
        return CustomerSearchCriteria(
            keywords=list(dict.fromkeys([*llm_criteria.keywords, *heuristic.keywords])),
            industries=list(dict.fromkeys([*llm_criteria.industries, *heuristic.industries])),
            company_sizes=list(dict.fromkeys([*llm_criteria.company_sizes, *heuristic.company_sizes])),
            positions=list(dict.fromkeys([*llm_criteria.positions, *heuristic.positions])),
            sources=list(dict.fromkeys([*llm_criteria.sources, *heuristic.sources])),
            statuses=list(dict.fromkeys([*llm_criteria.statuses, *heuristic.statuses])),
            min_score=llm_criteria.min_score if llm_criteria.min_score is not None else heuristic.min_score,
            max_score=llm_criteria.max_score if llm_criteria.max_score is not None else heuristic.max_score,
            require_need_analysis=llm_criteria.require_need_analysis or heuristic.require_need_analysis,
            intent_summary=llm_criteria.intent_summary or heuristic.intent_summary,
        )
