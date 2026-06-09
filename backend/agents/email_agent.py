from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from agents import AgentContext, AgentResult, BaseAgent, register_agent


@register_agent
class EmailAgent(BaseAgent):
    """根据线索信息和需求分析结果生成个性化开发信。"""

    name = "email_agent"
    description = "Generate personalized outreach emails from lead data and need analysis"

    async def run(self, context: AgentContext) -> AgentResult:
        payload = context.request_params
        lead = self._resolve_lead_payload(payload)
        if lead is None:
            return AgentResult(success=False, data={}, message="lead payload is required")

        analysis = self._resolve_need_analysis(payload)
        scene = self._resolve_scene(payload, analysis)

        lead_name = self._first_non_empty(self._extract_value(lead, "name"), "您好")
        source = self._first_non_empty(self._extract_value(lead, "source"))
        company = self._extract_value(lead, "company")
        contact = self._extract_value(lead, "contact")

        company_name = self._first_non_empty(
            self._extract_value(company, "name"),
            self._extract_value(lead, "company_name"),
            self._extract_value(lead, "companyName"),
        )
        industry = self._first_non_empty(
            self._extract_value(company, "industry"),
            self._extract_value(lead, "industry"),
        )
        contact_name = self._first_non_empty(
            self._extract_value(contact, "name"),
            self._extract_value(lead, "contact_name"),
            self._extract_value(lead, "contactName"),
            lead_name,
        )
        contact_position = self._first_non_empty(
            self._extract_value(contact, "position"),
            self._extract_value(lead, "position"),
            self._extract_value(lead, "contact_position"),
            self._extract_value(lead, "contactPosition"),
        )

        structured_report = self._extract_value(analysis, "structured_report") or {}
        needs = self._as_list(self._extract_value(structured_report, "customer_needs"))
        pain_points = self._as_list(self._extract_value(structured_report, "pain_points"))
        budget = self._as_mapping(self._extract_value(structured_report, "budget"))
        decision_cycle = self._as_mapping(self._extract_value(structured_report, "decision_cycle"))
        analysis_summary = self._first_non_empty(
            self._extract_value(analysis, "summary"),
            self._extract_value(payload, "need_summary"),
        )

        primary_need = self._pick_detail(needs, "客户需求")
        primary_pain_point = self._pick_detail(pain_points, "当前业务痛点")
        budget_status = self._first_non_empty(budget.get("status"), "unknown")
        budget_amount = self._first_non_empty(budget.get("amount"))
        cycle_value = self._first_non_empty(decision_cycle.get("cycle"))
        urgency = self._first_non_empty(decision_cycle.get("urgency"), "unknown")

        template = self._build_template(
            scene=scene,
            contact_name=contact_name,
            company_name=company_name,
            industry=industry,
            contact_position=contact_position,
            source=source,
            primary_need=primary_need,
            primary_pain_point=primary_pain_point,
            budget_status=budget_status,
            budget_amount=budget_amount,
            cycle_value=cycle_value,
            urgency=urgency,
            analysis_summary=analysis_summary,
        )

        return AgentResult(
            success=True,
            data={
                "lead_id": self._extract_value(lead, "id"),
                "lead_name": lead_name,
                "scene": scene,
                "template_name": template["template_name"],
                "subject": template["subject"],
                "body": template["body"],
                "structured_email": {
                    "greeting": template["greeting"],
                    "opening": template["opening"],
                    "value_proposition": template["value_proposition"],
                    "call_to_action": template["call_to_action"],
                    "closing": template["closing"],
                },
                "personalization": {
                    "contact_name": contact_name,
                    "contact_position": contact_position,
                    "company_name": company_name,
                    "industry": industry,
                    "source": source,
                    "primary_need": primary_need,
                    "primary_pain_point": primary_pain_point,
                    "budget_status": budget_status,
                    "budget_amount": budget_amount,
                    "decision_cycle": cycle_value,
                    "urgency": urgency,
                },
            },
            message="success",
        )

    def _resolve_lead_payload(self, payload: dict[str, Any]) -> Any:
        lead = payload.get("lead")
        if lead is not None:
            return lead
        return payload if payload else None

    def _resolve_need_analysis(self, payload: dict[str, Any]) -> Any:
        return payload.get("need_analysis") or payload.get("analysis_result") or payload.get("analysis") or {}

    def _resolve_scene(self, payload: dict[str, Any], analysis: Any) -> str:
        requested = self._first_non_empty(payload.get("scene"), payload.get("template"))
        if requested:
            return requested.lower()

        structured_report = self._extract_value(analysis, "structured_report") or {}
        budget = self._as_mapping(self._extract_value(structured_report, "budget"))
        decision_cycle = self._as_mapping(self._extract_value(structured_report, "decision_cycle"))
        pain_points = self._as_list(self._extract_value(structured_report, "pain_points"))
        source = self._first_non_empty(payload.get("source"), self._extract_value(payload.get("lead"), "source")).lower()
        industry = self._first_non_empty(
            self._extract_value(self._extract_value(payload.get("lead"), "company"), "industry"),
            payload.get("industry"),
        ).lower()
        need_text = " ".join(
            self._first_non_empty(item.get("detail"), item.get("category"))
            for item in pain_points
            if isinstance(item, Mapping)
        ).lower()

        if budget.get("status") == "identified" and decision_cycle.get("urgency") == "high":
            return "quotation_followup"
        if any(keyword in source for keyword in ("代理", "经销", "渠道", "distributor", "dealer")) or any(
            keyword in industry for keyword in ("代理", "经销", "渠道")
        ):
            return "channel_partnership"
        if any(keyword in source for keyword in ("打样", "样机", "demo", "官网咨询", "询盘", "表单", "inbound")):
            return "sample_invitation"
        if any(keyword in need_text for keyword in ("墨水", "耗材", "材料", "介质", "配件", "ink")):
            return "consumables_followup"
        return "equipment_intro"

    def _build_template(
        self,
        *,
        scene: str,
        contact_name: str,
        company_name: str,
        industry: str,
        contact_position: str,
        source: str,
        primary_need: str,
        primary_pain_point: str,
        budget_status: str,
        budget_amount: str,
        cycle_value: str,
        urgency: str,
        analysis_summary: str,
    ) -> dict[str, str]:
        company_ref = company_name or "贵公司"
        position_ref = f"{contact_position}" if contact_position else "业务负责人"
        industry_ref = industry or "相关行业"
        greeting = f"{contact_name}，您好："
        closing = "如果您方便，我可以根据贵司现状整理一版更具体的落地建议，期待您的回复。"
        closing = "如果您方便，我可以根据贵司现有应用场景整理更具体的机型、样机或耗材建议，期待您的回复。"

        if scene == "quotation_followup" or scene == "proposal_followup":
            template_name = "quotation_followup"
            subject = f"{company_ref}关于{primary_need}的设备与报价建议"
            opening = (
                f"结合您当前提到的{primary_need}需求，以及{cycle_value or '近期'}推进节奏，"
                f"我整理了一些适合{company_ref}的设备与耗材配置建议。"
            )
            value_proposition = (
                f"针对您关注的{primary_pain_point}，我们可以优先从设备速度、稳定性、色彩表现和后续耗材供应入手，"
                f"帮助{position_ref}更快推进内部评估。"
            )
            call_to_action = (
                f"如果您这边近期正在做预算或方案比较，我可以在本周提供一版简要报价与配置说明。"
                f"{' 当前预算信息为' + budget_amount if budget_amount else ''}"
            )
        elif scene == "channel_partnership":
            template_name = "channel_partnership"
            subject = f"{company_ref}渠道合作沟通：设备代理与耗材供应支持"
            opening = (
                f"了解到{company_ref}在{industry_ref}领域具备渠道或区域服务能力，"
                f"我们希望进一步交流打印设备代理、备件支持和长期耗材合作的可能性。"
            )
            value_proposition = (
                f"围绕您关注的{primary_need}，我们可以提供设备方案、样机支持、区域推广协同以及售后培训，"
                f"帮助{position_ref}更快评估渠道合作价值。"
            )
            call_to_action = "如果您愿意，我们可以先安排一次简短沟通，确认区域市场、授权模式和样机计划。"
        elif scene == "sample_invitation" or scene == "demo_invitation":
            template_name = "sample_invitation"
            subject = f"{contact_name}，关于{company_ref}的需求，我们可安排样机打样"
            opening = (
                f"感谢您此前通过{source or '线上渠道'}与我们取得联系。"
                f"结合{company_ref}当前关注的{primary_need}，我们建议先用样机打样快速验证效果。"
            )
            value_proposition = (
                f"打样会重点围绕{primary_pain_point}、设备适配、色彩表现以及材料兼容性展开，"
                f"帮助{position_ref}快速判断是否符合实际生产要求。"
            )
            call_to_action = "如果您这周有时间，我可以根据贵司应用场景准备一版更贴近实际的打样建议。"
        elif scene == "consumables_followup" or scene == "pain_point_followup":
            template_name = "consumables_followup"
            subject = f"{company_ref}关于{primary_need}的耗材与长期供应建议"
            opening = (
                f"了解到{company_ref}目前在{primary_pain_point}方面存在明显挑战，"
                f"这类问题在{industry_ref}企业的设备运行与补货管理中较为常见。"
            )
            value_proposition = (
                f"围绕您提到的{primary_need}，我们通常会从墨水、材料、备件和供应稳定性入手，"
                f"帮助团队降低停机风险并保持交付一致性。"
            )
            call_to_action = "如果您愿意，我可以结合一个典型应用场景，给您发一版更具体的耗材搭配建议。"
        else:
            template_name = "equipment_intro"
            subject = f"{contact_name}，想和您交流一下{company_ref}的打印设备升级机会"
            opening = (
                f"关注到{company_ref}所在的{industry_ref}行业，很多团队都在提升打印效率、色彩稳定性和交付能力。"
            )
            value_proposition = (
                f"如果您也在关注{primary_need}，我们可以提供更适合实际生产场景的设备与耗材方案，"
                f"尤其在解决{primary_pain_point}方面会比较直接。"
            )
            call_to_action = "如果您感兴趣，我可以先发您一版简短介绍或机型建议，看看是否值得进一步交流。"

        if analysis_summary:
            value_proposition = f"{value_proposition} {analysis_summary}"

        if urgency == "high":
            call_to_action = f"{call_to_action} 考虑到您当前节奏较快，我们也可以优先安排快速沟通。"

        body = "\n\n".join(
            [
                greeting,
                opening,
                value_proposition,
                call_to_action,
                closing,
            ],
        )

        return {
            "template_name": template_name,
            "subject": subject,
            "body": body,
            "greeting": greeting,
            "opening": opening,
            "value_proposition": value_proposition,
            "call_to_action": call_to_action,
            "closing": closing,
        }

    def _extract_value(self, source: Any, key: str) -> Any:
        if source is None:
            return None
        if isinstance(source, Mapping):
            return source.get(key)
        return getattr(source, key, None)

    def _pick_detail(self, items: list[Any], fallback: str) -> str:
        for item in items:
            if isinstance(item, Mapping):
                detail = self._first_non_empty(item.get("detail"), item.get("category"))
                if detail:
                    return detail
        return fallback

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

    def _as_list(self, value: Any) -> list[Any]:
        if isinstance(value, list):
            return value
        return []

    def _as_mapping(self, value: Any) -> dict[str, Any]:
        if isinstance(value, Mapping):
            return dict(value)
        return {}
