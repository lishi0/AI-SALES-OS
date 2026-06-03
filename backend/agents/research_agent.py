from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from agents import AgentContext, AgentResult, BaseAgent, register_agent


@register_agent
class ResearchAgent(BaseAgent):
    """根据公司名称生成结构化企业调研报告。"""

    name = "research_agent"
    description = "Research a company and generate structured market and competitor insights"

    async def run(self, context: AgentContext) -> AgentResult:
        company_name = self._resolve_company_name(context.request_params)
        if not company_name:
            return AgentResult(success=False, data={}, message="company name is required")

        company_profile = self._build_company_profile(company_name)
        industry_insights = self._build_industry_insights(company_name, company_profile["industry"])
        competitors = self._build_competitors(company_name, company_profile["industry"])
        opportunities = self._build_opportunities(company_profile["industry"])
        risks = self._build_risks(company_profile["industry"])
        summary = self._build_summary(company_name, company_profile["industry"], industry_insights, competitors)

        return AgentResult(
            success=True,
            data={
                "company_name": company_name,
                "summary": summary,
                "report": {
                    "company_profile": company_profile,
                    "industry_insights": industry_insights,
                    "competitors": competitors,
                    "opportunities": opportunities,
                    "risks": risks,
                    "search_metadata": {
                        "mode": "mock",
                        "search_api_enabled": False,
                        "note": "当前为模拟数据模式，后续可替换为真实搜索引擎 API。",
                    },
                },
            },
            message="success",
        )

    def _resolve_company_name(self, payload: dict[str, Any]) -> str:
        direct = self._first_non_empty(
            payload.get("company_name"),
            payload.get("name"),
            payload.get("company"),
            payload.get("query"),
            payload.get("text"),
        )
        if direct:
            return direct

        company = payload.get("company")
        if isinstance(company, Mapping):
            return self._first_non_empty(company.get("name"))
        return ""

    def _build_company_profile(self, company_name: str) -> dict[str, Any]:
        industry = self._infer_industry(company_name)
        stage = self._infer_stage(company_name)
        size = self._infer_size(company_name)

        return {
            "name": company_name,
            "industry": industry,
            "stage": stage,
            "size_estimate": size,
            "description": f"{company_name}大概率属于{industry}相关企业，当前处于{stage}发展阶段。",
            "business_focus": self._infer_business_focus(industry),
        }

    def _build_industry_insights(self, company_name: str, industry: str) -> list[dict[str, str]]:
        common_insights = [
            {
                "topic": "数字化升级",
                "insight": f"{industry}企业普遍在推进流程数字化，希望提升销售、运营与客户管理效率。",
            },
            {
                "topic": "AI 应用",
                "insight": f"{industry}行业正在逐步引入 AI 能力，用于自动分析、内容生成和经营预测。",
            },
            {
                "topic": "数据整合",
                "insight": f"{company_name}所在行业对系统集成和数据统一管理的需求持续增强。",
            },
        ]

        industry_specific = {
            "SaaS/软件": {
                "topic": "订阅增长",
                "insight": "SaaS 企业更关注线索转化效率、续费率和客户生命周期价值。",
            },
            "制造业": {
                "topic": "渠道协同",
                "insight": "制造企业通常面临渠道管理复杂、销售过程分散和跨部门协同成本高的问题。",
            },
            "零售/电商": {
                "topic": "私域运营",
                "insight": "零售与电商企业更重视客户标签、复购运营和营销自动化效率。",
            },
            "金融服务": {
                "topic": "合规与效率",
                "insight": "金融服务企业通常在合规前提下追求更高的客户触达效率和服务标准化。",
            },
            "企业服务": {
                "topic": "销售管理",
                "insight": "企业服务公司更依赖标准化销售流程、商机推进节奏和团队协作机制。",
            },
        }

        extra = industry_specific.get(industry)
        if extra is not None:
            common_insights.append(extra)
        return common_insights

    def _build_competitors(self, company_name: str, industry: str) -> list[dict[str, str]]:
        competitor_map = {
            "SaaS/软件": ["销售易", "纷享销客", "HubSpot", "Zoho CRM"],
            "制造业": ["用友", "金蝶", "Salesforce", "纷享销客"],
            "零售/电商": ["有赞", "微盟", "Shopify", "HubSpot"],
            "金融服务": ["Salesforce", "微软 Dynamics", "用友", "金蝶"],
            "企业服务": ["销售易", "Salesforce", "HubSpot", "微软 Dynamics"],
        }
        names = competitor_map.get(industry, ["Salesforce", "HubSpot", "用友", "金蝶"])

        results: list[dict[str, str]] = []
        for name in names:
            results.append(
                {
                    "name": name,
                    "relation": "潜在竞品",
                    "comparison_hint": f"{name}在{industry}相关场景中具备一定品牌或方案竞争力，值得重点关注。",
                },
            )
        return results

    def _build_opportunities(self, industry: str) -> list[str]:
        opportunities_map = {
            "SaaS/软件": [
                "可突出销售自动化、客户生命周期管理和数据分析能力。",
                "可强调 AI 驱动的线索评分、邮件生成和知识库检索能力。",
            ],
            "制造业": [
                "可突出渠道线索管理、商机协同和跨部门流程打通能力。",
                "可强调销售过程标准化与客户资料统一沉淀能力。",
            ],
            "零售/电商": [
                "可突出客户标签管理、复购运营和营销自动化能力。",
                "可强调多渠道客户数据统一与精细化运营能力。",
            ],
            "金融服务": [
                "可突出高质量客户跟进、流程留痕和数据可视化能力。",
                "可强调服务流程规范化与客户洞察能力。",
            ],
            "企业服务": [
                "可突出从线索到商机的全流程管理和团队协同能力。",
                "可强调跟进效率提升和销售漏斗透明化能力。",
            ],
        }
        return opportunities_map.get(
            industry,
            [
                "可突出客户数据统一、销售流程规范化与自动化协同能力。",
                "可强调 AI 分析和经营洞察对业务增长的帮助。",
            ],
        )

    def _build_risks(self, industry: str) -> list[str]:
        common_risks = [
            "客户可能已在使用现有 CRM 或内部系统，切换成本较高。",
            "若缺乏明确业务负责人，项目推进节奏可能偏慢。",
            "需求可能从单点问题开始，但最终会扩展到系统集成和流程改造。",
        ]

        if industry == "金融服务":
            common_risks.append("金融类客户通常更关注数据安全、权限控制与合规要求。")
        elif industry == "制造业":
            common_risks.append("制造企业常涉及复杂组织结构，实施周期可能较长。")
        elif industry == "零售/电商":
            common_risks.append("零售业务变化快，客户更关注短期可见的运营收益。")

        return common_risks

    def _build_summary(
        self,
        company_name: str,
        industry: str,
        industry_insights: list[dict[str, str]],
        competitors: list[dict[str, str]],
    ) -> str:
        insight_topic = industry_insights[0]["topic"] if industry_insights else "行业趋势"
        competitor_name = competitors[0]["name"] if competitors else "主流厂商"
        return (
            f"{company_name}初步判断属于{industry}领域，当前更值得关注的方向是{insight_topic}，"
            f"对标竞品可优先参考{competitor_name}等厂商。"
        )

    def _infer_industry(self, company_name: str) -> str:
        normalized = company_name.lower()
        if any(keyword in normalized for keyword in ("软件", "saas", "科技", "智能", "网络", "云", "信息")):
            return "SaaS/软件"
        if any(keyword in normalized for keyword in ("制造", "机械", "工业", "装备", "材料")):
            return "制造业"
        if any(keyword in normalized for keyword in ("零售", "商贸", "电商", "百货", "消费")):
            return "零售/电商"
        if any(keyword in normalized for keyword in ("银行", "证券", "保险", "金融", "资本")):
            return "金融服务"
        return "企业服务"

    def _infer_stage(self, company_name: str) -> str:
        normalized = company_name.lower()
        if any(keyword in normalized for keyword in ("集团", "控股", "股份", "有限公司")):
            return "成长成熟期"
        if any(keyword in normalized for keyword in ("科技", "智能", "创新", "创业")):
            return "高速成长期"
        return "稳定发展期"

    def _infer_size(self, company_name: str) -> str:
        normalized = company_name.lower()
        if any(keyword in normalized for keyword in ("集团", "控股", "股份")):
            return "中大型企业"
        if any(keyword in normalized for keyword in ("科技", "智能", "网络", "软件")):
            return "中型成长企业"
        return "中小型企业"

    def _infer_business_focus(self, industry: str) -> list[str]:
        focus_map = {
            "SaaS/软件": ["客户获取", "订阅转化", "续费增长", "销售自动化"],
            "制造业": ["渠道管理", "项目跟进", "客户沉淀", "跨部门协同"],
            "零售/电商": ["用户运营", "复购增长", "多渠道整合", "数据分析"],
            "金融服务": ["客户服务", "顾问式销售", "线索质量管理", "合规流程"],
            "企业服务": ["线索管理", "商机推进", "客户成功", "团队协作"],
        }
        return focus_map.get(industry, ["客户管理", "销售流程", "数据分析"])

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
