"use client";

import { useEffect, useMemo, useState } from "react";

import { LoadingCards, PageHeader, SimpleBarChart, StatCard } from "@/components/common";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, Input } from "@/components/ui";
import { api, type CustomerSearchResponse, type KnowledgeDocumentList, type Lead, type Opportunity } from "@/lib/api";
import { getHealthStatusLabel, getLeadStatusLabel } from "@/lib/labels";
import { extractErrorMessage, formatCurrency } from "@/lib/utils";

type DashboardState = {
  leads: Lead[];
  opportunities: Opportunity[];
  knowledge: KnowledgeDocumentList;
  agents: string[];
  health: { status: string; app: string; env: string };
};

export default function HomePage() {
  const [data, setData] = useState<DashboardState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [aiQuery, setAiQuery] = useState("");
  const [aiLoading, setAiLoading] = useState(false);
  const [aiResult, setAiResult] = useState<CustomerSearchResponse | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([api.getLeads(), api.getOpportunities(), api.getKnowledgeDocuments(), api.getAgents(), api.getHealth()])
      .then(([leads, opportunities, knowledge, agents, health]) => {
        if (!active) return;
        setData({
          leads: leads.data,
          opportunities: opportunities.data,
          knowledge: knowledge.data,
          agents: agents.data,
          health: health.data
        });
      })
      .catch((e: unknown) => {
        if (!active) return;
        setError(extractErrorMessage(e));
      })
      .finally(() => {
        if (!active) return;
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const summary = useMemo(() => {
    const leads = data?.leads ?? [];
    const opportunities = data?.opportunities ?? [];
    const totalAmount = opportunities.reduce((sum, item) => sum + Number(item.amount ?? 0), 0);
    const converted = leads.length ? Math.round((opportunities.filter((item) => item.lead_id).length / leads.length) * 100) : 0;
    const qualified = leads.filter((item) => item.score >= 70).length;

    const statusCount = new Map<string, number>();
    for (const lead of leads) {
      const key = lead.status || "未设置";
      statusCount.set(key, (statusCount.get(key) ?? 0) + 1);
    }

    const stageCount = new Map<string, number>();
    for (const opportunity of opportunities) {
      const key = opportunity.stage || "未设置";
      stageCount.set(key, (stageCount.get(key) ?? 0) + 1);
    }

    return {
      totalAmount,
      converted,
      qualified,
      leadStatusData: Array.from(statusCount.entries()).map(([label, value]) => ({ label: getLeadStatusLabel(label), value })),
      stageData: Array.from(stageCount.entries()).map(([label, value]) => ({ label, value })),
      topLeads: [...leads].sort((a, b) => b.score - a.score).slice(0, 5)
    };
  }, [data]);

  async function handleAiSearch() {
    if (!aiQuery.trim()) return;
    setAiLoading(true);
    setError(null);
    try {
      const response = await api.searchCustomers({ query: aiQuery, limit: 6 });
      setAiResult(response.data);
    } catch (searchError) {
      setError(extractErrorMessage(searchError));
    } finally {
      setAiLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="销售经营仪表盘"
        description="集中查看线索数量、商机金额、转化率与系统运行状态。所有数据均来自当前后端接口的实时聚合。"
      />

      {error ? <Alert tone="danger">{error}</Alert> : null}

      {loading ? (
        <LoadingCards />
      ) : (
        <>
          <Card className="overflow-hidden border-sky-100 bg-gradient-to-br from-white via-sky-50 to-cyan-50">
            <CardHeader>
              <CardTitle className="text-base">AI 客户搜索</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-3 lg:grid-cols-[1.4fr_auto]">
                <Input
                  value={aiQuery}
                  onChange={(event) => setAiQuery(event.target.value)}
                  placeholder="例如：找制造业、100人以上、最近评分高于70分的客户"
                />
                <Button onClick={() => void handleAiSearch()} disabled={!aiQuery.trim() || aiLoading}>
                  {aiLoading ? "搜索中..." : "AI 搜索"}
                </Button>
              </div>
              {aiResult ? (
                <div className="space-y-4">
                  <div className="rounded-2xl border border-sky-100 bg-white/80 p-4 text-sm text-slate-700">
                    <div className="font-medium text-slate-900">搜索总结</div>
                    <div className="mt-2">{aiResult.summary}</div>
                    <div className="mt-2 text-xs text-slate-500">解析结果：{aiResult.interpreted_query || "-"}</div>
                  </div>
                  <div className="grid gap-3 xl:grid-cols-2">
                    {aiResult.items.length === 0 ? (
                      <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-8 text-sm text-slate-500">
                        当前没有找到匹配客户，建议放宽行业、规模或评分条件。
                      </div>
                    ) : (
                      aiResult.items.map((item) => (
                        <div key={item.lead_id} className="rounded-2xl border border-white/80 bg-white p-4 shadow-sm">
                          <div className="flex items-start justify-between gap-3">
                            <div>
                              <div className="font-semibold text-slate-900">{item.lead_name}</div>
                              <div className="mt-1 text-xs text-slate-500">
                                {item.company_name || "未关联公司"} · {item.contact_name || "未关联联系人"}
                              </div>
                            </div>
                            <Badge tone="info">{item.match_score} 分</Badge>
                          </div>
                          <div className="mt-3 flex flex-wrap gap-2">
                            <Badge>{item.company_industry || "未设置行业"}</Badge>
                            <Badge>{item.company_size || "未设置规模"}</Badge>
                            <Badge tone={item.lead_score >= 70 ? "success" : "default"}>线索评分 {item.lead_score}</Badge>
                          </div>
                          <div className="mt-3 text-sm leading-6 text-slate-600">
                            {item.need_analysis_summary || "该客户暂未生成需求分析摘要。"}
                          </div>
                          <div className="mt-3 text-xs text-slate-500">
                            匹配原因：{item.match_reasons.join("；")}
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              ) : (
                <div className="text-sm text-slate-500">输入自然语言条件后，系统会自动解析条件并返回相关客户。</div>
              )}
            </CardContent>
          </Card>

          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <StatCard title="线索总量" value={`${data?.leads.length ?? 0}`} hint="系统内全部线索数量" accent="sky" />
            <StatCard title="高质量线索" value={`${summary.qualified}`} hint="评分大于等于 70 分" accent="emerald" />
            <StatCard title="商机金额" value={formatCurrency(summary.totalAmount)} hint="当前商机金额合计" accent="violet" />
            <StatCard title="转化率" value={`${summary.converted}%`} hint="商机数 / 线索数" accent="amber" />
          </div>

          <div className="grid gap-6 xl:grid-cols-[1.3fr_1fr]">
            <SimpleBarChart title="线索状态分布" data={summary.leadStatusData} />
            <SimpleBarChart title="商机阶段分布" data={summary.stageData} />
          </div>

          <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">高分线索排行</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {summary.topLeads.length === 0 ? (
                    <div className="text-sm text-slate-500">暂无线索数据</div>
                  ) : (
                    summary.topLeads.map((lead) => (
                      <div key={lead.id} className="flex items-center justify-between rounded-2xl border border-slate-100 px-4 py-3">
                        <div>
                          <div className="font-medium text-slate-900">{lead.name}</div>
                          <div className="text-xs text-slate-500">{lead.email || lead.phone || "暂无联系方式"}</div>
                        </div>
                        <div className="text-lg font-semibold text-sky-700">{lead.score}</div>
                      </div>
                    ))
                  )}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">系统状态</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                <div className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3">
                  <div className="text-slate-500">后端健康状态</div>
                  <div className="mt-1 font-semibold text-slate-900">{getHealthStatusLabel(data?.health.status)}</div>
                </div>
                <div className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3">
                  <div className="text-slate-500">知识库文档数</div>
                  <div className="mt-1 font-semibold text-slate-900">{data?.knowledge.total ?? 0}</div>
                </div>
                <div className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3">
                  <div className="text-slate-500">已注册 Agent</div>
                  <div className="mt-1 font-semibold text-slate-900">{data?.agents.length ?? 0}</div>
                </div>
              </CardContent>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
