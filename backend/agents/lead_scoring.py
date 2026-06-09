from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from agents import AgentContext, AgentResult, BaseAgent, register_agent


@register_agent
class LeadScoringAgent(BaseAgent):
    """根据线索、公司和联系人信息计算线索质量分。"""

    name = "lead_scoring"
    description = "Score lead quality based on company, industry, contact role, and source"

    async def run(self, context: AgentContext) -> AgentResult:
        lead = self._resolve_lead_payload(context.request_params)
        if lead is None:
            return AgentResult(
                success=False,
                data={},
                message="lead payload is required",
            )

        company = self._extract_value(lead, "company")
        contact = self._extract_value(lead, "contact")

        company_size = self._first_non_empty(
            self._extract_value(company, "size"),
            self._extract_value(lead, "company_size"),
            self._extract_value(lead, "companySize"),
        )
        industry = self._first_non_empty(
            self._extract_value(company, "industry"),
            " / ".join(
                item
                for item in [
                    self._extract_value(company, "customer_type"),
                    self._extract_value(company, "application_scenario"),
                    self._extract_value(lead, "customer_type"),
                    self._extract_value(lead, "application_scenario"),
                    self._extract_value(lead, "target_market"),
                ]
                if self._normalize_text(item)
            ),
            self._extract_value(lead, "industry"),
        )
        contact_position = self._first_non_empty(
            self._extract_value(contact, "position"),
            " / ".join(
                item
                for item in [
                    self._extract_value(contact, "decision_role"),
                    self._extract_value(contact, "responsibility_area"),
                ]
                if self._normalize_text(item)
            ),
            self._extract_value(lead, "position"),
            self._extract_value(lead, "contact_position"),
            self._extract_value(lead, "contactPosition"),
        )
        source = self._first_non_empty(
            " / ".join(
                item
                for item in [
                    self._extract_value(lead, "source"),
                    self._extract_value(lead, "interested_equipment"),
                    self._extract_value(lead, "interested_consumables"),
                    "样机需求" if self._extract_value(lead, "sample_required") else "",
                ]
                if self._normalize_text(item)
            )
        )

        company_size_score, company_size_reason = self._score_company_size(company_size)
        industry_score, industry_reason = self._score_industry_fit(industry)
        contact_score, contact_reason = self._score_contact_position(contact_position)
        source_score, source_reason = self._score_source_quality(source)

        total_score = max(0, min(100, company_size_score + industry_score + contact_score + source_score))
        reasons = [
            company_size_reason,
            industry_reason,
            contact_reason,
            source_reason,
        ]

        return AgentResult(
            success=True,
            data={
                "lead_id": self._extract_value(lead, "id"),
                "lead_name": self._extract_value(lead, "name"),
                "score": total_score,
                "grade": self._to_grade(total_score),
                "summary": self._build_summary(total_score),
                "reasons": reasons,
                "dimensions": {
                    "company_size": {
                        "score": company_size_score,
                        "max_score": 25,
                        "value": company_size,
                        "reason": company_size_reason,
                    },
                    "industry_fit": {
                        "score": industry_score,
                        "max_score": 25,
                        "value": industry,
                        "reason": industry_reason,
                    },
                    "contact_position": {
                        "score": contact_score,
                        "max_score": 25,
                        "value": contact_position,
                        "reason": contact_reason,
                    },
                    "source_quality": {
                        "score": source_score,
                        "max_score": 25,
                        "value": source,
                        "reason": source_reason,
                    },
                },
            },
            message="success",
        )

    def _resolve_lead_payload(self, payload: dict[str, Any]) -> Any:
        lead = payload.get("lead")
        if lead is not None:
            return lead
        if payload:
            return payload
        return None

    def _extract_value(self, source: Any, key: str) -> Any:
        if source is None:
            return None
        if isinstance(source, Mapping):
            return source.get(key)
        return getattr(source, key, None)

    def _first_non_empty(self, *values: Any) -> str:
        for value in values:
            normalized = self._normalize_text(value)
            if normalized:
                return normalized
        return ""

    def _normalize_text(self, value: Any) -> str:
        if value is None:
            return ""
        return str(value).strip()

    def _score_company_size(self, size: str) -> tuple[int, str]:
        normalized = size.lower()
        if not normalized:
            return 6, "公司规模信息缺失，暂按较低基础分处理。"

        high_keywords = ("大型", "enterprise", "large", "1000+", "1001", "5000", "上市")
        medium_keywords = ("中型", "medium", "200-999", "201-500", "501-1000", "100-500")
        growth_keywords = ("成长", "small", "startup", "初创", "50-199", "51-200", "11-50")
        micro_keywords = ("微型", "1-10", "1-49", "个体")

        if any(keyword in normalized for keyword in high_keywords):
            return 25, "公司规模较大，通常具备更强的设备采购与持续补货能力。"
        if any(keyword in normalized for keyword in medium_keywords):
            return 21, "公司规模中等，适合推进设备升级或渠道合作。"
        if any(keyword in normalized for keyword in growth_keywords):
            return 15, "公司处于成长阶段，存在设备升级机会但预算可能受限。"
        if any(keyword in normalized for keyword in micro_keywords):
            return 8, "公司规模较小，设备采购与本地服务能力可能有限。"

        numbers = [int(item) for item in re.findall(r"\d+", normalized)]
        if numbers:
            highest = max(numbers)
            if highest >= 1000:
                return 25, "公司人数区间较大，属于高价值设备采购线索。"
            if highest >= 200:
                return 21, "公司人数区间中等，具备不错的设备销售机会。"
            if highest >= 50:
                return 15, "公司人数偏成长型，值得继续跟进设备升级和耗材合作。"
            return 8, "公司人数较少，预计客单价和决策资源有限。"

        return 12, "公司规模信息可识别度一般，按中低分处理。"

    def _score_industry_fit(self, industry: str) -> tuple[int, str]:
        normalized = industry.lower()
        if not normalized:
            return 8, "行业信息缺失，无法判断其是否属于打印设备目标客户。"

        high_match_keywords = (
            "广告",
            "喷绘",
            "写真",
            "包装",
            "印刷",
            "标签",
            "label",
            "printing",
            "printer",
            "packaging",
            "展示",
            "标识",
            "纺织印花",
        )
        medium_match_keywords = (
            "制造",
            "纸品",
            "纸箱",
            "瓦楞",
            "塑料包装",
            "礼品定制",
            "建材装饰",
            "经销",
            "代理",
            "渠道",
            "贸易",
            "出口",
        )
        low_match_keywords = (
            "政府",
            "公益",
            "农业",
            "采矿",
            "教育",
            "医疗",
        )

        if any(keyword in normalized for keyword in high_match_keywords):
            return 25, "行业与打印设备、耗材或印刷应用场景高度匹配。"
        if any(keyword in normalized for keyword in medium_match_keywords):
            return 18, "行业具备设备升级、渠道合作或耗材供应机会。"
        if any(keyword in normalized for keyword in low_match_keywords):
            return 10, "行业与当前打印设备目标市场匹配度一般，转化周期可能较长。"
        return 14, "行业存在一定潜力，但暂未体现出明确的设备采购信号。"

    def _score_contact_position(self, position: str) -> tuple[int, str]:
        normalized = position.lower()
        if not normalized:
            return 6, "联系人职位缺失，难以判断其采购或设备决策影响力。"

        decision_maker_keywords = (
            "ceo",
            "founder",
            "owner",
            "managing director",
            "plant manager",
            "vp",
            "president",
            "总裁",
            "创始人",
            "合伙人",
            "副总",
            "总经理",
            "负责人",
            "总监",
            "厂长",
            "采购总监",
            "设备总监",
            "生产总监",
        )
        manager_keywords = (
            "manager",
            "head",
            "lead",
            "procurement",
            "purchase",
            "sourcing",
            "equipment",
            "production",
            "factory",
            "经理",
            "主管",
            "负责人",
            "director",
            "采购",
            "设备",
            "生产",
            "技术",
            "渠道",
        )
        staff_keywords = (
            "specialist",
            "associate",
            "assistant",
            "专员",
            "助理",
            "顾问",
            "销售助理",
            "跟单",
            "文员",
        )

        if any(keyword in normalized for keyword in decision_maker_keywords):
            return 25, "联系人位于采购、生产或经营决策层，推进设备成交效率更高。"
        if any(keyword in normalized for keyword in manager_keywords):
            return 18, "联系人具备较强影响力，适合作为设备方案或打样推进入口。"
        if any(keyword in normalized for keyword in staff_keywords):
            return 11, "联系人更偏执行层，后续可能需要继续上探采购或老板层。"
        return 14, "联系人职位存在一定影响力，但设备采购决策权尚不明确。"

    def _score_source_quality(self, source: str) -> tuple[int, str]:
        normalized = source.lower()
        if not normalized:
            return 8, "线索来源缺失，先按较低可信度处理。"

        high_quality_keywords = (
            "referral",
            "recommend",
            "转介绍",
            "推荐",
            "官网咨询",
            "官网询盘",
            "demo",
            "样机",
            "打样",
            "展会",
            "inbound",
            "表单",
            "whatsapp",
            "代理推荐",
        )
        medium_quality_keywords = (
            "官网",
            "内容营销",
            "公众号",
            "社媒",
            "广告投放",
            "linkedin",
            "alibaba",
            "行业目录",
            "campaign",
            "渠道开发",
        )
        low_quality_keywords = (
            "cold call",
            "cold email",
            "外呼",
            "陌拜",
            "采购名单",
            "list",
            "爬取",
        )

        if any(keyword in normalized for keyword in high_quality_keywords):
            return 25, "线索来源质量高，通常具备更强的设备采购或代理合作意愿。"
        if any(keyword in normalized for keyword in medium_quality_keywords):
            return 17, "线索来源较稳定，但仍需进一步验证设备需求强度。"
        if any(keyword in normalized for keyword in low_quality_keywords):
            return 8, "线索来源偏冷启动，设备项目转化效率通常较低。"
        return 12, "线索来源可用，但采购质量信号不够明确。"

    def _to_grade(self, score: int) -> str:
        if score >= 85:
            return "A"
        if score >= 70:
            return "B"
        if score >= 55:
            return "C"
        return "D"

    def _build_summary(self, score: int) -> str:
        if score >= 85:
            return "高质量打印设备线索，建议优先推进打样、报价或代理沟通。"
        if score >= 70:
            return "较高质量线索，建议尽快确认设备需求、应用场景和采购周期。"
        if score >= 55:
            return "中等质量线索，建议补充设备型号、产能和耗材需求后继续培育。"
        return "低质量线索，建议谨慎投入销售资源。"
