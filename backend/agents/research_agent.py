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
            "description": f"{company_name}大概率属于{industry}相关企业，当前处于{stage}发展阶段，值得评估其设备升级、产线扩容或耗材合作机会。",
            "business_focus": self._infer_business_focus(industry),
        }

    def _build_industry_insights(self, company_name: str, industry: str) -> list[dict[str, str]]:
        common_insights = [
            {
                "topic": "设备升级",
                "insight": f"{industry}企业通常会围绕产能、色彩稳定性和交付效率推进设备升级。",
            },
            {
                "topic": "耗材复购",
                "insight": f"{industry}行业通常存在墨水、介质、配件等耗材持续补货需求，适合长期跟进。",
            },
            {
                "topic": "海外服务",
                "insight": f"{company_name}所在行业更关注交付周期、本地售后、安装培训和备件供应能力。",
            },
        ]

        industry_specific = {
            "广告喷绘/展示制作": {
                "topic": "大幅面输出",
                "insight": "广告喷绘企业更关注大幅面设备速度、色彩一致性和户外应用材料兼容性。",
            },
            "包装印刷": {
                "topic": "短版包装",
                "insight": "包装印刷厂通常更关注短版订单、换单效率、自动化衔接和稳定交货能力。",
            },
            "标签印刷": {
                "topic": "卷对卷生产",
                "insight": "标签企业通常重视可变数据、连续生产稳定性和长期耗材供应保障。",
            },
            "设备代理/经销": {
                "topic": "区域代理合作",
                "insight": "渠道商更关注品牌授权、利润空间、备件供应和本地售后支持体系。",
            },
            "纺织印花": {
                "topic": "工业连续生产",
                "insight": "纺织印花企业更看重打印速度、颜色还原和转印耗材的稳定供应。",
            },
        }

        extra = industry_specific.get(industry)
        if extra is not None:
            common_insights.append(extra)
        return common_insights

    def _build_competitors(self, company_name: str, industry: str) -> list[dict[str, str]]:
        competitor_map = {
            "广告喷绘/展示制作": ["Mimaki", "Roland DG", "Epson", "HP Latex"],
            "包装印刷": ["HP Indigo", "Canon", "Xeikon", "Heidelberg"],
            "标签印刷": ["Mark Andy", "Domino", "Durst", "Konica Minolta"],
            "设备代理/经销": ["Mimaki", "Epson", "Canon", "Roland DG"],
            "纺织印花": ["Kornit", "Mimaki", "EFI Reggiani", "Epson"],
        }
        names = competitor_map.get(industry, ["Mimaki", "Epson", "HP Indigo", "Canon"])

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
            "广告喷绘/展示制作": [
                "可突出大幅面打印设备速度、稳定性、色彩表现和户外材料兼容能力。",
                "可强调样机打样、安装培训和耗材长期供应能力。",
            ],
            "包装印刷": [
                "可突出短版包装、快换单和多应用场景覆盖能力。",
                "可强调设备方案与耗材配套打包交付能力。",
            ],
            "标签印刷": [
                "可突出卷对卷标签、可变数据和高速稳定生产能力。",
                "可强调墨水、介质和备件的持续供应保障。",
            ],
            "设备代理/经销": [
                "可突出渠道授权、区域开发支持、备件供应与售后培训体系。",
                "可强调样机展示、联合市场开发和利润空间设计。",
            ],
            "纺织印花": [
                "可突出工业打印效率、色彩稳定性和转印耗材适配能力。",
                "可强调长期耗材补货与本地服务响应能力。",
            ],
        }
        return opportunities_map.get(
            industry,
            [
                "可突出设备稳定性、应用适配和售后服务响应能力。",
                "可强调样机测试、备件支持和耗材长期合作价值。",
            ],
        )

    def _build_risks(self, industry: str) -> list[str]:
        common_risks = [
            "客户可能已在使用其他打印设备品牌，替换或追加采购需要较强样机证明。",
            "若缺乏明确采购或设备负责人，项目推进节奏可能偏慢。",
            "需求可能从单台设备开始，但最终会延伸到耗材、备件和本地服务体系。",
        ]

        if industry == "设备代理/经销":
            common_risks.append("渠道商通常更关注授权政策、价格保护和区域独家合作条件。")
        elif industry == "包装印刷":
            common_risks.append("包装客户常涉及打样验证和产线适配，成交周期可能偏长。")
        elif industry == "广告喷绘/展示制作":
            common_risks.append("广告客户更关注交付速度和画面效果，对设备稳定性要求较高。")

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
            f"可优先对标{competitor_name}等厂商，并评估其设备升级、渠道合作或耗材补货机会。"
        )

    def _infer_industry(self, company_name: str) -> str:
        normalized = company_name.lower()
        if any(keyword in normalized for keyword in ("广告", "喷绘", "写真", "display", "sign")):
            return "广告喷绘/展示制作"
        if any(keyword in normalized for keyword in ("包装", "彩盒", "纸箱", "瓦楞", "pack")):
            return "包装印刷"
        if any(keyword in normalized for keyword in ("标签", "label", "sticker")):
            return "标签印刷"
        if any(keyword in normalized for keyword in ("代理", "经销", "渠道", "distributor", "dealer")):
            return "设备代理/经销"
        if any(keyword in normalized for keyword in ("纺织", "印花", "textile", "garment")):
            return "纺织印花"
        return "印刷制造/综合加工"

    def _infer_stage(self, company_name: str) -> str:
        normalized = company_name.lower()
        if any(keyword in normalized for keyword in ("集团", "控股", "股份", "有限公司")):
            return "规模化经营期"
        if any(keyword in normalized for keyword in ("global", "international", "export", "海外")):
            return "国际拓展期"
        return "稳定经营期"

    def _infer_size(self, company_name: str) -> str:
        normalized = company_name.lower()
        if any(keyword in normalized for keyword in ("集团", "控股", "股份")):
            return "中大型工厂或集团客户"
        if any(keyword in normalized for keyword in ("global", "international", "代理", "经销")):
            return "中型区域渠道商"
        return "中小型生产或加工企业"

    def _infer_business_focus(self, industry: str) -> list[str]:
        focus_map = {
            "广告喷绘/展示制作": ["大幅面输出", "喷绘写真", "展示制作", "快速交付"],
            "包装印刷": ["短版包装", "彩盒印刷", "瓦楞纸箱", "多批次换单"],
            "标签印刷": ["卷对卷标签", "可变数据", "稳定耗材供应", "高频复购"],
            "设备代理/经销": ["区域分销", "品牌代理", "售后服务", "备件供应"],
            "纺织印花": ["工业印花", "色彩管理", "连续生产", "转印耗材"],
        }
        return focus_map.get(industry, ["设备采购", "产线升级", "耗材补货"])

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
