"use client";

import { useEffect, useMemo, useState } from "react";

import { LoadingCards, PageHeader, SimpleBarChart, StatCard } from "@/components/common";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, Input } from "@/components/ui";
import { api, type Company, type CustomerSearchResponse, type KnowledgeDocumentList, type Lead, type Opportunity } from "@/lib/api";
import { getHealthStatusLabel, getLeadStatusLabel } from "@/lib/labels";
import { extractErrorMessage, formatCurrency, formatDate, getFollowUpState, getFollowUpStateLabel, getTaskCompletionRate, getTaskPriorityScore, isLongPendingTask } from "@/lib/utils";

type DashboardState = {
  leads: Lead[];
  opportunities: Opportunity[];
  companies: Company[];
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
    Promise.all([api.getLeads(), api.getOpportunities(), api.getCompanies(), api.getKnowledgeDocuments(), api.getAgents(), api.getHealth()])
      .then(([leads, opportunities, companies, knowledge, agents, health]) => {
        if (!active) return;
        setData({
          leads: leads.data,
          opportunities: opportunities.data,
          companies: companies.data,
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
    const companies = data?.companies ?? [];
    const totalAmount = opportunities.reduce((sum, item) => sum + Number(item.amount ?? 0), 0);
    const converted = leads.length ? Math.round((opportunities.filter((item) => item.lead_id).length / leads.length) * 100) : 0;
    const qualified = leads.filter((item) => item.score >= 70).length;
    const packagingCustomers = companies.filter((item) => [item.customer_type, item.application_scenario, item.industry].join(" ").includes("包装")).length;
    const channelCustomers = companies.filter((item) => [item.customer_type, item.industry].join(" ").match(/代理|经销|渠道/)).length;
    const sampleRequiredCount = leads.filter((item) => item.sample_required).length;
    const expectedOrderAmount = leads.reduce((sum, item) => sum + Number(item.expected_order_amount ?? 0), 0);
    const overdueLeads = leads.filter((item) => {
      return getFollowUpState(item.next_follow_up_at) === "overdue";
    });
    const todayLeads = leads.filter((item) => getFollowUpState(item.next_follow_up_at) === "today");
    const upcomingLeads = leads.filter((item) => getFollowUpState(item.next_follow_up_at) === "upcoming");
    const completedTasks = leads.filter((item) => item.follow_up_task_status === "completed");
    const longPendingLeads = leads.filter((item) => isLongPendingTask(item));
    const highPriorityOverdue = overdueLeads
      .filter((item) => item.score >= 70)
      .sort((a, b) => getTaskPriorityScore(b) - getTaskPriorityScore(a))
      .slice(0, 5);
    const quoteStageCount = leads.filter((item) => (item.follow_stage || "").includes("报价")).length;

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

    const marketCount = new Map<string, number>();
    for (const company of companies) {
      const key = company.target_market || "待确认";
      marketCount.set(key, (marketCount.get(key) ?? 0) + 1);
    }

    const equipmentCount = new Map<string, number>();
    const purchaseCycleCount = new Map<string, number>();
    const ownerCount = new Map<string, number>();
    for (const lead of leads) {
      const equipmentKey = lead.interested_equipment || "未设置设备";
      equipmentCount.set(equipmentKey, (equipmentCount.get(equipmentKey) ?? 0) + 1);
      const purchaseKey = lead.purchase_cycle || "待确认";
      purchaseCycleCount.set(purchaseKey, (purchaseCycleCount.get(purchaseKey) ?? 0) + 1);
      const ownerKey = lead.owner_name || "未分配";
      ownerCount.set(ownerKey, (ownerCount.get(ownerKey) ?? 0) + 1);
    }

    const followStageCount = new Map<string, number>();
    for (const lead of leads) {
      const key = lead.follow_stage || "未设置阶段";
      followStageCount.set(key, (followStageCount.get(key) ?? 0) + 1);
    }

    const ownerWorkbench = Array.from(ownerCount.keys())
      .map((ownerName) => {
        const ownerLeads = leads.filter((lead) => (lead.owner_name || "未分配") === ownerName);
        return {
          ownerName,
          overdue: ownerLeads.filter((lead) => getFollowUpState(lead.next_follow_up_at) === "overdue").length,
          today: ownerLeads.filter((lead) => getFollowUpState(lead.next_follow_up_at) === "today").length,
          upcoming: ownerLeads.filter((lead) => getFollowUpState(lead.next_follow_up_at) === "upcoming").length,
          total: ownerLeads.length,
          completed: ownerLeads.filter((lead) => lead.follow_up_task_status === "completed").length,
          completionRate: getTaskCompletionRate(ownerLeads)
        };
      })
      .sort((a, b) => (b.completionRate - a.completionRate) || (b.overdue - a.overdue) || (b.today - a.today) || (b.upcoming - a.upcoming))
      .slice(0, 6);

    return {
      totalAmount,
      converted,
      qualified,
      packagingCustomers,
      channelCustomers,
      sampleRequiredCount,
      expectedOrderAmount,
      overdueCount: overdueLeads.length,
      todayCount: todayLeads.length,
      upcomingCount: upcomingLeads.length,
      completedTaskCount: completedTasks.length,
      longPendingCount: longPendingLeads.length,
      taskCompletionRate: getTaskCompletionRate(leads),
      quoteStageCount,
      leadStatusData: Array.from(statusCount.entries()).map(([label, value]) => ({ label: getLeadStatusLabel(label), value })),
      stageData: Array.from(stageCount.entries()).map(([label, value]) => ({ label, value })),
      followStageData: Array.from(followStageCount.entries()).map(([label, value]) => ({ label, value })),
      marketData: Array.from(marketCount.entries()).map(([label, value]) => ({ label, value })),
      equipmentData: Array.from(equipmentCount.entries()).map(([label, value]) => ({ label, value })).slice(0, 6),
      purchaseCycleData: Array.from(purchaseCycleCount.entries()).map(([label, value]) => ({ label, value })),
      ownerData: Array.from(ownerCount.entries()).map(([label, value]) => ({ label, value })).slice(0, 6),
      overdueLeads: overdueLeads
        .sort((a, b) => (new Date(a.next_follow_up_at || 0).getTime() || 0) - (new Date(b.next_follow_up_at || 0).getTime() || 0))
        .slice(0, 5),
      highPriorityOverdue,
      longPendingLeads: longPendingLeads.slice(0, 5),
      todayLeads: todayLeads.slice(0, 5),
      upcomingLeads: upcomingLeads.slice(0, 5),
      dailyChecklist: [...overdueLeads, ...todayLeads]
        .sort((a, b) => getTaskPriorityScore(b) - getTaskPriorityScore(a))
        .slice(0, 6),
      ownerWorkbench,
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
        description="集中查看设备销售线索、包装客户、渠道客户、样机需求和区域市场分布。所有数据均来自当前后端接口的实时聚合。"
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
                  placeholder="例如：找欧洲包装印刷厂、需要标签设备或样机打样的客户"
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
            <StatCard title="包装客户数" value={`${summary.packagingCustomers}`} hint="包装印刷和彩盒相关客户数量" accent="emerald" />
            <StatCard title="渠道客户数" value={`${summary.channelCustomers}`} hint="代理商、经销商和渠道伙伴数量" accent="violet" />
            <StatCard title="需打样线索" value={`${summary.sampleRequiredCount}`} hint="当前标记为需要样机打样的线索数量" accent="amber" />
          </div>

          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <StatCard title="高质量线索" value={`${summary.qualified}`} hint="评分大于等于 70 分" accent="sky" />
            <StatCard title="商机金额" value={formatCurrency(summary.totalAmount)} hint="当前商机金额合计" accent="emerald" />
            <StatCard title="转化率" value={`${summary.converted}%`} hint="商机数 / 线索数" accent="violet" />
            <StatCard title="公司总量" value={`${data?.companies.length ?? 0}`} hint="系统内全部公司档案数" accent="amber" />
          </div>

          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <StatCard title="待跟进提醒" value={`${summary.overdueCount}`} hint="已超过下次跟进时间的线索" accent="amber" />
            <StatCard title="今日待办" value={`${summary.todayCount}`} hint="今天需要跟进的线索数量" accent="sky" />
            <StatCard title="即将到期" value={`${summary.upcomingCount}`} hint="3天内需要跟进的线索数量" accent="violet" />
            <StatCard title="报价推进线索" value={`${summary.quoteStageCount}`} hint="当前处于报价相关阶段的线索数量" accent="violet" />
          </div>

          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <StatCard title="预计订单金额" value={formatCurrency(summary.expectedOrderAmount)} hint="线索层面填写的预计订单金额合计" accent="emerald" />
            <StatCard title="重点推进线索" value={`${summary.topLeads.length}`} hint="按评分排序的重点线索数量" accent="sky" />
            <StatCard title="任务完成率" value={`${summary.taskCompletionRate}%`} hint="当前线索任务的完成占比" accent="amber" />
            <StatCard title="已完成任务" value={`${summary.completedTaskCount}`} hint="已标记完成的跟进任务数量" accent="emerald" />
          </div>

          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <StatCard title="长期未处理" value={`${summary.longPendingCount}`} hint="7天以上未处理的待办任务数量" accent="amber" />
            <StatCard title="高质超期任务" value={`${summary.highPriorityOverdue.length}`} hint="评分70分以上且已超期的优先任务" accent="violet" />
            <StatCard title="今日清单" value={`${summary.dailyChecklist.length}`} hint="系统自动整理的今日优先处理清单" accent="sky" />
            <StatCard title="负责人绩效人数" value={`${summary.ownerWorkbench.length}`} hint="当前纳入绩效排行的负责人数量" accent="emerald" />
          </div>

          <div className="grid gap-6 xl:grid-cols-[1.3fr_1fr]">
            <SimpleBarChart title="线索状态分布" data={summary.leadStatusData} />
            <SimpleBarChart title="商机阶段分布" data={summary.stageData} />
          </div>

          <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
            <SimpleBarChart title="目标市场分布" data={summary.marketData} />
            <Card>
              <CardHeader>
                <CardTitle className="text-base">行业经营提示</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-600">
                <div className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3">包装客户 {summary.packagingCustomers} 家，适合优先推进包装数码印刷与耗材配套方案。</div>
                <div className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3">渠道客户 {summary.channelCustomers} 家，可重点筛选代理授权、备件支持和区域合作机会。</div>
                <div className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3">需打样线索 {summary.sampleRequiredCount} 条，建议优先安排样机测试和效果验证。</div>
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-6 xl:grid-cols-[1fr_1fr]">
            <SimpleBarChart title="意向设备分布" data={summary.equipmentData} />
            <SimpleBarChart title="采购周期分布" data={summary.purchaseCycleData} />
          </div>

          <div className="grid gap-6 xl:grid-cols-[1fr_1fr]">
            <SimpleBarChart title="负责人分布" data={summary.ownerData} />
            <SimpleBarChart title="跟进阶段分布" data={summary.followStageData} />
          </div>

          <div className="grid gap-6 xl:grid-cols-[1fr_1fr]">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">成交推进提示</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-600">
                <div className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3">高质量线索 {summary.qualified} 条，建议优先安排报价和样机验证。</div>
                <div className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3">若“未分配”负责人占比偏高，可先在管理员页补全销售负责人并做批量分配。</div>
                <div className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3">采购周期集中在短期的线索更适合优先推进报价、竞品对比和成交计划。</div>
                <div className="rounded-2xl border border-slate-100 bg-red-50 px-4 py-3 text-red-700">当前有 {summary.overdueCount} 条线索已超期未跟进，建议优先清理。</div>
                <div className="rounded-2xl border border-slate-100 bg-sky-50 px-4 py-3 text-sky-700">今天有 {summary.todayCount} 条线索需要跟进，建议先完成今日待办。</div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">超期未跟进线索</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {summary.overdueLeads.length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">当前没有超期未跟进线索</div>
                ) : (
                  summary.overdueLeads.map((lead) => (
                    <div key={lead.id} className="rounded-2xl border border-red-100 bg-red-50 px-4 py-4">
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <div className="font-medium text-slate-900">{lead.name}</div>
                          <div className="mt-1 text-xs text-slate-500">{lead.owner_name || "未分配负责人"} · {lead.next_action || "未填写下一步动作"}</div>
                        </div>
                        <Badge tone="danger">超期</Badge>
                      </div>
                      <div className="mt-2 text-slate-600">应跟进时间：{lead.next_follow_up_at || "-"}</div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-6 xl:grid-cols-[1fr_1fr]">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">高质量超期优先队列</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {summary.highPriorityOverdue.length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">当前没有高质量超期任务</div>
                ) : (
                  summary.highPriorityOverdue.map((lead) => (
                    <div key={lead.id} className="rounded-2xl border border-red-100 bg-red-50 px-4 py-4">
                      <div className="flex items-center justify-between gap-3">
                        <div className="font-medium text-slate-900">{lead.name}</div>
                        <Badge tone="danger">优先级 {getTaskPriorityScore(lead)}</Badge>
                      </div>
                      <div className="mt-2 text-xs text-slate-500">{lead.owner_name || "未分配负责人"} · 评分 {lead.score} · {lead.next_action || "未设置动作"}</div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">长期未处理识别</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {summary.longPendingLeads.length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">当前没有长期未处理任务</div>
                ) : (
                  summary.longPendingLeads.map((lead) => (
                    <div key={lead.id} className="rounded-2xl border border-amber-100 bg-amber-50 px-4 py-4">
                      <div className="font-medium text-slate-900">{lead.name}</div>
                      <div className="mt-2 text-xs text-slate-500">{lead.owner_name || "未分配负责人"} · 最近处理：{lead.last_follow_up_at ? formatDate(lead.last_follow_up_at) : "暂无"} </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-6 xl:grid-cols-[1fr_1fr_1fr]">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">今日待跟进</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {summary.todayLeads.length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">今天暂无待跟进线索</div>
                ) : (
                  summary.todayLeads.map((lead) => (
                    <div key={lead.id} className="rounded-2xl border border-sky-100 bg-sky-50 px-4 py-4">
                      <div className="font-medium text-slate-900">{lead.name}</div>
                      <div className="mt-1 text-xs text-slate-500">{lead.owner_name || "未分配负责人"} · {lead.next_action || "未设置动作"}</div>
                      <div className="mt-2 text-slate-600">{formatDate(lead.next_follow_up_at)}</div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">3天内到期</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {summary.upcomingLeads.length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">当前没有即将到期的线索</div>
                ) : (
                  summary.upcomingLeads.map((lead) => (
                    <div key={lead.id} className="rounded-2xl border border-amber-100 bg-amber-50 px-4 py-4">
                      <div className="font-medium text-slate-900">{lead.name}</div>
                      <div className="mt-1 text-xs text-slate-500">{lead.owner_name || "未分配负责人"} · {getFollowUpStateLabel(getFollowUpState(lead.next_follow_up_at))}</div>
                      <div className="mt-2 text-slate-600">{lead.next_action || "未设置动作"}</div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">负责人绩效</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {summary.ownerWorkbench.length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">暂无负责人待办数据</div>
                ) : (
                  summary.ownerWorkbench.map((owner) => (
                    <div key={owner.ownerName} className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-4">
                      <div className="flex items-center justify-between gap-3">
                        <div className="font-medium text-slate-900">{owner.ownerName}</div>
                        <Badge tone={owner.completionRate >= 70 ? "success" : owner.completionRate >= 40 ? "warning" : "danger"}>{owner.completionRate}%</Badge>
                      </div>
                      <div className="mt-2 flex flex-wrap gap-2">
                        <Badge tone={owner.overdue > 0 ? "danger" : "default"}>超期 {owner.overdue}</Badge>
                        <Badge tone={owner.today > 0 ? "info" : "default"}>今日 {owner.today}</Badge>
                        <Badge tone={owner.upcoming > 0 ? "warning" : "default"}>即将到期 {owner.upcoming}</Badge>
                        <Badge tone="success">已完成 {owner.completed}</Badge>
                      </div>
                      <div className="mt-2 text-xs text-slate-500">名下线索总数：{owner.total}</div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">每日跟进清单</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              {summary.dailyChecklist.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">今天没有需要优先处理的跟进任务</div>
              ) : (
                summary.dailyChecklist.map((lead) => (
                  <div key={lead.id} className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-4">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div>
                        <div className="font-medium text-slate-900">{lead.name}</div>
                        <div className="mt-1 text-xs text-slate-500">{lead.owner_name || "未分配负责人"} · {lead.next_action || "未设置动作"}</div>
                      </div>
                      <Badge tone={getFollowUpState(lead.next_follow_up_at) === "overdue" ? "danger" : "info"}>
                        {getFollowUpStateLabel(getFollowUpState(lead.next_follow_up_at))}
                      </Badge>
                    </div>
                    <div className="mt-2 text-slate-600">跟进时间：{lead.next_follow_up_at ? formatDate(lead.next_follow_up_at) : "未设置"}</div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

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
