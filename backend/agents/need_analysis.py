from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from agents import AgentContext, AgentResult, BaseAgent, register_agent


@register_agent
class NeedAnalysisAgent(BaseAgent):
    """分析客户对话，提取需求、痛点、预算和决策周期。"""

    name = "need_analysis"
    description = "Analyze customer conversations and extract needs, pain points, budget, and timeline"

    async def run(self, context: AgentContext) -> AgentResult:
        turns = self._resolve_turns(context.request_params)
        if not turns:
            return AgentResult(success=False, data={}, message="conversation text is required")

        customer_turns = self._select_customer_turns(turns)
        analysis_text = "\n".join(turn["content"] for turn in customer_turns) or "\n".join(
            turn["content"] for turn in turns
        )

        needs = self._extract_needs(customer_turns, analysis_text)
        pain_points = self._extract_pain_points(customer_turns, analysis_text)
        budget = self._extract_budget(customer_turns, analysis_text)
        decision_cycle = self._extract_decision_cycle(customer_turns, analysis_text)
        summary = self._build_summary(needs, pain_points, budget, decision_cycle)

        confidence = self._calculate_confidence(needs, pain_points, budget, decision_cycle)

        return AgentResult(
            success=True,
            data={
                "turn_count": len(turns),
                "customer_turn_count": len(customer_turns),
                "summary": summary,
                "confidence": confidence,
                "structured_report": {
                    "customer_needs": needs,
                    "pain_points": pain_points,
                    "budget": budget,
                    "decision_cycle": decision_cycle,
                },
            },
            message="success",
        )

    def _resolve_turns(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        raw_conversation = (
            payload.get("conversation")
            or payload.get("dialogue")
            or payload.get("messages")
            or payload.get("text")
            or payload.get("content")
        )

        if isinstance(raw_conversation, str):
            return self._parse_conversation_text(raw_conversation)
        if isinstance(raw_conversation, list):
            return self._parse_conversation_list(raw_conversation)
        return []

    def _parse_conversation_text(self, text: str) -> list[dict[str, Any]]:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        turns: list[dict[str, Any]] = []
        for index, line in enumerate(lines):
            role, content = self._split_role_and_content(line)
            turns.append({"index": index, "role": role, "content": content})
        return turns

    def _parse_conversation_list(self, conversation: list[Any]) -> list[dict[str, Any]]:
        turns: list[dict[str, Any]] = []
        for index, item in enumerate(conversation):
            if isinstance(item, str):
                role, content = self._split_role_and_content(item)
                turns.append({"index": index, "role": role, "content": content})
                continue
            if isinstance(item, Mapping):
                content = self._normalize_text(item.get("content") or item.get("text"))
                if not content:
                    continue
                role = self._normalize_role(item.get("role") or item.get("speaker"))
                turns.append({"index": index, "role": role, "content": content})
        return turns

    def _split_role_and_content(self, line: str) -> tuple[str, str]:
        parts = re.split(r"[:：]\s*", line, maxsplit=1)
        if len(parts) == 2:
            role = self._normalize_role(parts[0])
            if role != "unknown":
                return role, parts[1].strip()
        return "unknown", line

    def _normalize_role(self, role: Any) -> str:
        normalized = self._normalize_text(role).lower()
        if normalized in {"客户", "customer", "client", "prospect", "user", "买方"}:
            return "customer"
        if normalized in {"销售", "顾问", "advisor", "assistant", "agent", "seller", "bd"}:
            return "sales"
        return "unknown"

    def _select_customer_turns(self, turns: list[dict[str, Any]]) -> list[dict[str, Any]]:
        customer_turns = [turn for turn in turns if turn["role"] == "customer"]
        if customer_turns:
            return customer_turns
        return turns

    def _extract_needs(self, turns: list[dict[str, Any]], analysis_text: str) -> list[dict[str, Any]]:
        sentences = self._split_sentences(analysis_text)
        patterns = {
            "crm_management": ("crm", "客户管理", "线索管理", "客户信息", "商机管理", "销售管理"),
            "automation": ("自动化", "自动跟进", "工作流", "提醒", "自动分配", "自动打分"),
            "data_analysis": ("报表", "分析", "看板", "数据统计", "业绩分析", "转化分析"),
            "integration": ("集成", "对接", "接口", "同步", "企业微信", "邮件", "erp"),
            "ai_capability": ("ai", "智能", "总结", "推荐", "预测", "助手", "知识库"),
        }

        found: list[dict[str, Any]] = []
        seen_categories: set[str] = set()
        for sentence in sentences:
            lowered = sentence.lower()
            if not any(keyword in sentence for keyword in ("需要", "想要", "希望", "关注", "计划", "需求")) and not any(
                keyword in lowered for keyword in ("need", "want", "looking for", "require")
            ):
                continue

            for category, keywords in patterns.items():
                if category in seen_categories:
                    continue
                if any(keyword in lowered or keyword in sentence for keyword in keywords):
                    found.append(
                        {
                            "category": category,
                            "detail": sentence,
                            "evidence": sentence,
                        },
                    )
                    seen_categories.add(category)

        if not found:
            for sentence in sentences[:3]:
                if any(keyword in sentence for keyword in ("需要", "想要", "希望", "关注", "计划")):
                    found.append({"category": "general_need", "detail": sentence, "evidence": sentence})

        return found

    def _extract_pain_points(self, turns: list[dict[str, Any]], analysis_text: str) -> list[dict[str, Any]]:
        sentences = self._split_sentences(analysis_text)
        pain_keywords = {
            "efficiency": ("效率低", "跟进不及时", "手工", "手动", "太慢", "重复录入", "流程复杂"),
            "data_fragmentation": ("数据分散", "信息分散", "表格", "excel", "看不到全局", "不统一"),
            "conversion_management": ("转化低", "漏单", "丢线索", "跟进断层", "成单难", "转化率"),
            "reporting": ("报表麻烦", "统计困难", "分析困难", "看板不清晰", "无法统计"),
            "collaboration": ("协作困难", "交接不清", "多人跟进", "部门协同", "沟通成本高"),
        }

        found: list[dict[str, Any]] = []
        seen_categories: set[str] = set()
        for sentence in sentences:
            lowered = sentence.lower()
            if not any(
                keyword in sentence
                for keyword in ("痛点", "问题", "麻烦", "困难", "低", "混乱", "无法", "不能", "漏", "丢")
            ) and not any(keyword in lowered for keyword in ("problem", "issue", "difficult", "manual", "slow")):
                continue

            for category, keywords in pain_keywords.items():
                if category in seen_categories:
                    continue
                if any(keyword in lowered or keyword in sentence for keyword in keywords):
                    found.append(
                        {
                            "category": category,
                            "detail": sentence,
                            "evidence": sentence,
                        },
                    )
                    seen_categories.add(category)

        return found

    def _extract_budget(self, turns: list[dict[str, Any]], analysis_text: str) -> dict[str, Any]:
        sentences = self._split_sentences(analysis_text)
        budget_pattern = re.compile(
            r"(?P<amount>\d+(?:\.\d+)?)\s*(?P<unit>万|万元|元|w|k|千)?\s*(?P<currency>人民币|rmb|块|元)?"
        )

        for sentence in sentences:
            lowered = sentence.lower()
            if not any(keyword in sentence for keyword in ("预算", "费用", "报价", "价格", "成本")) and not any(
                keyword in lowered for keyword in ("budget", "price", "cost", "pricing")
            ):
                continue

            match = budget_pattern.search(sentence)
            if match:
                amount = match.group("amount") or ""
                unit = match.group("unit") or ""
                currency = match.group("currency") or "CNY"
                return {
                    "status": "identified",
                    "amount": f"{amount}{unit}",
                    "currency": currency,
                    "detail": sentence,
                    "evidence": sentence,
                }

            if any(keyword in sentence for keyword in ("还没定", "暂不明确", "待确认", "先了解")):
                return {
                    "status": "pending",
                    "amount": "",
                    "currency": "",
                    "detail": sentence,
                    "evidence": sentence,
                }

        return {
            "status": "unknown",
            "amount": "",
            "currency": "",
            "detail": "对话中未明确提及预算信息。",
            "evidence": "",
        }

    def _extract_decision_cycle(self, turns: list[dict[str, Any]], analysis_text: str) -> dict[str, Any]:
        sentences = self._split_sentences(analysis_text)
        explicit_pattern = re.compile(r"(\d+)\s*(天|周|个月|月|季度)")

        for sentence in sentences:
            lowered = sentence.lower()
            if not any(keyword in sentence for keyword in ("周期", "上线", "决定", "决策", "采购", "签约", "落地")) and not any(
                keyword in lowered for keyword in ("timeline", "decision", "launch", "purchase", "sign")
            ):
                continue

            explicit_match = explicit_pattern.search(sentence)
            if explicit_match:
                return {
                    "status": "identified",
                    "cycle": explicit_match.group(0),
                    "urgency": self._detect_urgency(sentence),
                    "detail": sentence,
                    "evidence": sentence,
                }

            if any(keyword in sentence for keyword in ("尽快", "马上", "本月", "这个月", "近期", "越快越好")):
                return {
                    "status": "identified",
                    "cycle": "近期",
                    "urgency": "high",
                    "detail": sentence,
                    "evidence": sentence,
                }

            if any(keyword in sentence for keyword in ("下季度", "今年内", "后面再看", "明年")):
                return {
                    "status": "identified",
                    "cycle": "中长期",
                    "urgency": "medium",
                    "detail": sentence,
                    "evidence": sentence,
                }

        return {
            "status": "unknown",
            "cycle": "",
            "urgency": "unknown",
            "detail": "对话中未明确提及决策周期。",
            "evidence": "",
        }

    def _build_summary(
        self,
        needs: list[dict[str, Any]],
        pain_points: list[dict[str, Any]],
        budget: dict[str, Any],
        decision_cycle: dict[str, Any],
    ) -> str:
        need_count = len(needs)
        pain_count = len(pain_points)
        budget_status = budget.get("status", "unknown")
        cycle_status = decision_cycle.get("status", "unknown")
        return (
            f"已识别 {need_count} 项客户需求、{pain_count} 项主要痛点，"
            f"预算状态为 {budget_status}，决策周期状态为 {cycle_status}。"
        )

    def _calculate_confidence(
        self,
        needs: list[dict[str, Any]],
        pain_points: list[dict[str, Any]],
        budget: dict[str, Any],
        decision_cycle: dict[str, Any],
    ) -> int:
        score = 40
        score += min(len(needs) * 15, 30)
        score += min(len(pain_points) * 10, 20)
        if budget.get("status") == "identified":
            score += 5
        if decision_cycle.get("status") == "identified":
            score += 5
        return min(score, 100)

    def _detect_urgency(self, text: str) -> str:
        if any(keyword in text for keyword in ("尽快", "马上", "本周", "本月", "越快越好")):
            return "high"
        if any(keyword in text for keyword in ("近期", "下个月", "下月", "这个季度")):
            return "medium"
        return "low"

    def _split_sentences(self, text: str) -> list[str]:
        parts = re.split(r"[。\n!?！？；;]", text)
        return [part.strip() for part in parts if part.strip()]

    def _normalize_text(self, value: Any) -> str:
        if value is None:
            return ""
        return str(value).strip()
