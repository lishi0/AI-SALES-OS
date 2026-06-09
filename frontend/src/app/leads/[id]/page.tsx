"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { EmptyState, PageHeader } from "@/components/common";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Label, Textarea } from "@/components/ui";
import { api, type Activity, type Company, type Contact, type Lead, type Opportunity } from "@/lib/api";
import { getLeadStatusLabel, getMailStatusLabel } from "@/lib/labels";
import { addDaysDateTimeLocal, appendTaskHistory, extractErrorMessage, formatCurrency, formatDate, getFollowUpState, getFollowUpStateLabel, toDateTimeLocalValue } from "@/lib/utils";

function scoreTone(score: number) {
  if (score >= 80) return "success";
  if (score >= 60) return "info";
  if (score >= 40) return "warning";
  return "danger";
}

type FollowUpFormState = {
  follow_stage: string;
  competitor_brand: string;
  expected_close_date: string;
  deal_probability: string;
  expected_order_amount: string;
  next_action: string;
  next_follow_up_at: string;
  sample_records_text: string;
  quote_records_text: string;
  last_follow_up_note: string;
};

function recordTextFromList(records: Array<Record<string, unknown>> | undefined) {
  return (records ?? [])
    .map((item) => {
      const label = String(item.label ?? "").trim();
      const detail = String(item.detail ?? "").trim();
      return [label, detail].filter(Boolean).join("：");
    })
    .filter(Boolean)
    .join("\n");
}

function parseRecordText(value: string, defaultLabel: string) {
  return value
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line, index) => {
      const parts = line.split(/[：:]/);
      if (parts.length >= 2) {
        return { label: parts[0].trim(), detail: parts.slice(1).join(":").trim() };
      }
      return { label: `${defaultLabel}${index + 1}`, detail: line };
    });
}

function buildHistoryEntry(action: string, note: string) {
  return {
    action,
    note,
    created_at: new Date().toISOString()
  };
}

export default function LeadDetailPage() {
  const params = useParams<{ id: string }>();
  const leadId = Number(params.id);

  const [lead, setLead] = useState<Lead | null>(null);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [activities, setActivities] = useState<Activity[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saveSuccess, setSaveSuccess] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [followUpForm, setFollowUpForm] = useState<FollowUpFormState>({
    follow_stage: "",
    competitor_brand: "",
    expected_close_date: "",
    deal_probability: "0",
    expected_order_amount: "0",
    next_action: "",
    next_follow_up_at: "",
    sample_records_text: "",
    quote_records_text: "",
    last_follow_up_note: ""
  });

  useEffect(() => {
    let active = true;
    Promise.all([
      api.getLeadById(leadId),
      api.getCompanies(),
      api.getContacts(),
      api.getOpportunities(),
      api.getActivities()
    ])
      .then(([leadRes, companyRes, contactRes, opportunityRes, activityRes]) => {
        if (!active) return;
        setLead(leadRes.data);
        setCompanies(companyRes.data);
        setContacts(contactRes.data);
        setOpportunities(opportunityRes.data);
        setActivities(activityRes.data);
      })
      .catch((loadError) => {
        if (!active) return;
        setError(extractErrorMessage(loadError));
      })
      .finally(() => {
        if (!active) return;
        setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [leadId]);

  const company = useMemo(() => companies.find((item) => item.id === lead?.company_id) ?? null, [companies, lead]);
  const contact = useMemo(() => contacts.find((item) => item.id === lead?.contact_id) ?? null, [contacts, lead]);
  const relatedOpportunities = useMemo(
    () => opportunities.filter((item) => item.lead_id === lead?.id),
    [opportunities, lead]
  );
  const relatedActivities = useMemo(() => activities.filter((item) => item.lead_id === lead?.id), [activities, lead]);

  const inferredEmails = useMemo(() => {
    if (!lead || !lead.email || lead.score < 70) return [];
    return [
      {
        subject: "自动化开发信已触发",
        status: "mock",
        message: "当前系统已自动触发邮件任务；若未配置 SMTP/Mailtrap，则以模拟发送模式完成。",
        time: lead.updated_at
      }
    ];
  }, [lead]);

  useEffect(() => {
    if (!lead) return;
    setFollowUpForm({
      follow_stage: lead.follow_stage || "",
      competitor_brand: lead.competitor_brand || "",
      expected_close_date: lead.expected_close_date || "",
      deal_probability: String(lead.deal_probability ?? 0),
      expected_order_amount: String(lead.expected_order_amount ?? 0),
      next_action: lead.next_action || "",
      next_follow_up_at: toDateTimeLocalValue(lead.next_follow_up_at),
      sample_records_text: recordTextFromList(lead.sample_records),
      quote_records_text: recordTextFromList(lead.quote_records),
      last_follow_up_note: lead.last_follow_up_note || ""
    });
  }, [lead]);

  async function handleSaveFollowUp() {
    if (!lead) return;
    setSaving(true);
    setSaveError(null);
    setSaveSuccess(null);
    try {
      const response = await api.updateLead(lead.id, {
        follow_stage: followUpForm.follow_stage,
        competitor_brand: followUpForm.competitor_brand,
        expected_close_date: followUpForm.expected_close_date,
        deal_probability: Number(followUpForm.deal_probability || 0),
        expected_order_amount: Number(followUpForm.expected_order_amount || 0),
        next_action: followUpForm.next_action,
        next_follow_up_at: followUpForm.next_follow_up_at,
        follow_up_task_status: followUpForm.next_follow_up_at ? "open" : lead.follow_up_task_status,
        last_follow_up_note: followUpForm.last_follow_up_note,
        task_history: appendTaskHistory(lead.task_history, buildHistoryEntry("保存推进信息", followUpForm.last_follow_up_note || "已更新销售推进信息")),
        sample_records: parseRecordText(followUpForm.sample_records_text, "打样记录"),
        quote_records: parseRecordText(followUpForm.quote_records_text, "报价记录")
      });
      setLead(response.data);
      setSaveSuccess("销售推进信息已更新。");
    } catch (saveLeadError) {
      setSaveError(extractErrorMessage(saveLeadError));
    } finally {
      setSaving(false);
    }
  }

  async function handleTaskAction(mode: "complete" | "postpone-1" | "postpone-3") {
    if (!lead) return;
    setSaving(true);
    setSaveError(null);
    setSaveSuccess(null);
    try {
      const now = new Date().toISOString();
      const payload =
        mode === "complete"
          ? {
              follow_up_task_status: "completed",
              last_follow_up_at: now,
              last_follow_up_note: followUpForm.last_follow_up_note || "已完成本次跟进",
              next_follow_up_at: "",
              task_history: appendTaskHistory(
                lead.task_history,
                buildHistoryEntry("完成任务", followUpForm.last_follow_up_note || "已完成本次跟进")
              ),
            }
          : {
              follow_up_task_status: "open",
              next_follow_up_at: mode === "postpone-1" ? addDaysDateTimeLocal(1) : addDaysDateTimeLocal(3),
              last_follow_up_note: followUpForm.last_follow_up_note || (mode === "postpone-1" ? "任务已延后 1 天" : "任务已延后 3 天"),
              task_history: appendTaskHistory(
                lead.task_history,
                buildHistoryEntry(mode === "postpone-1" ? "延后1天" : "延后3天", followUpForm.last_follow_up_note || (mode === "postpone-1" ? "任务已延后 1 天" : "任务已延后 3 天"))
              ),
            };
      const response = await api.updateLead(lead.id, payload);
      setLead(response.data);
      setSaveSuccess(mode === "complete" ? "已将本次跟进标记为完成。" : mode === "postpone-1" ? "已延后 1 天。" : "已延后 3 天。");
    } catch (taskError) {
      setSaveError(extractErrorMessage(taskError));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={lead ? `${lead.name} · 线索详情` : "线索详情"}
        description="查看线索的基础信息、关联联系人、评分结果、需求分析、邮件历史和活动记录。"
        action={
          <div className="flex flex-wrap gap-2">
            <Link href="/lead-assignment">
              <Button variant="ghost">进入线索分配</Button>
            </Link>
            <Link href="/leads">
              <Button variant="outline">返回线索列表</Button>
            </Link>
          </div>
        }
      />

      {error ? <Alert tone="danger">{error}</Alert> : null}
      {saveError ? <Alert tone="danger">{saveError}</Alert> : null}
      {saveSuccess ? <Alert tone="success">{saveSuccess}</Alert> : null}
      {lead && getFollowUpState(lead.next_follow_up_at) === "overdue" ? <Alert tone="danger">该线索已超过下次跟进时间，请优先处理：{formatDate(lead.next_follow_up_at)}</Alert> : null}
      {lead && getFollowUpState(lead.next_follow_up_at) === "today" ? <Alert tone="default">该线索今天需要跟进：{formatDate(lead.next_follow_up_at)}</Alert> : null}

      {loading ? (
        <div className="grid gap-6 lg:grid-cols-2">
          {Array.from({ length: 4 }).map((_, index) => (
            <Card key={index}>
              <CardContent className="space-y-3 py-6">
                <div className="h-5 w-32 animate-pulse rounded bg-slate-200/70" />
                <div className="h-4 w-full animate-pulse rounded bg-slate-200/70" />
                <div className="h-4 w-4/5 animate-pulse rounded bg-slate-200/70" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : !lead ? (
        <EmptyState title="未找到该线索" description="该线索可能已被删除，或链接中的 ID 无效。" />
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-[1.05fr_0.95fr]">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center justify-between">
                  <span>线索基本信息</span>
                  <Badge tone={scoreTone(lead.score)}>{lead.score} 分</Badge>
                </CardTitle>
              </CardHeader>
              <CardContent className="grid gap-4 text-sm sm:grid-cols-2">
                <div>
                  <div className="text-slate-500">姓名</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.name}</div>
                </div>
                <div>
                  <div className="text-slate-500">状态</div>
                  <div className="mt-1 font-medium text-slate-900">{getLeadStatusLabel(lead.status)}</div>
                </div>
                <div>
                  <div className="text-slate-500">邮箱</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.email || "-"}</div>
                </div>
                <div>
                  <div className="text-slate-500">电话</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.phone || "-"}</div>
                </div>
                <div>
                  <div className="text-slate-500">来源</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.source || "-"}</div>
                </div>
                <div>
                  <div className="text-slate-500">跟进阶段</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.follow_stage || "-"}</div>
                </div>
                <div>
                  <div className="text-slate-500">负责人</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.owner_name || "-"}</div>
                </div>
                <div>
                  <div className="text-slate-500">竞品品牌</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.competitor_brand || "-"}</div>
                </div>
                <div>
                  <div className="text-slate-500">预计成交时间</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.expected_close_date || "-"}</div>
                </div>
                <div>
                  <div className="text-slate-500">成交概率</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.deal_probability ?? 0}%</div>
                </div>
                <div>
                  <div className="text-slate-500">预计订单金额</div>
                  <div className="mt-1 font-medium text-slate-900">{formatCurrency(lead.expected_order_amount)}</div>
                </div>
                <div>
                  <div className="text-slate-500">下一步动作</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.next_action || "-"}</div>
                </div>
                <div>
                  <div className="text-slate-500">下次跟进时间</div>
                  <div className={`mt-1 font-medium ${getFollowUpState(lead.next_follow_up_at) === "overdue" ? "text-red-600" : "text-slate-900"}`}>{lead.next_follow_up_at ? formatDate(lead.next_follow_up_at) : "-"}</div>
                </div>
                <div>
                  <div className="text-slate-500">跟进提醒状态</div>
                  <div className="mt-1 font-medium text-slate-900">{getFollowUpStateLabel(getFollowUpState(lead.next_follow_up_at))}</div>
                </div>
                <div>
                  <div className="text-slate-500">任务状态</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.follow_up_task_status === "completed" ? "已完成" : "待处理"}</div>
                </div>
                <div>
                  <div className="text-slate-500">最近跟进时间</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.last_follow_up_at ? formatDate(lead.last_follow_up_at) : "-"}</div>
                </div>
                <div>
                  <div className="text-slate-500">最近跟进备注</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.last_follow_up_note || "-"}</div>
                </div>
                <div>
                  <div className="text-slate-500">更新时间</div>
                  <div className="mt-1 font-medium text-slate-900">{formatDate(lead.updated_at)}</div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>联系人与公司</CardTitle>
              </CardHeader>
              <CardContent className="space-y-5 text-sm">
                <div>
                  <div className="text-slate-500">联系人信息</div>
                  <div className="mt-2 rounded-2xl border border-slate-100 bg-slate-50 p-4">
                    {contact ? (
                      <div className="space-y-2">
                        <div className="font-medium text-slate-900">{contact.name}</div>
                        <div>职位：{contact.position || "-"}</div>
                        <div>决策角色：{contact.decision_role || "-"}</div>
                        <div>负责领域：{contact.responsibility_area || "-"}</div>
                        <div>邮箱：{contact.email || "-"}</div>
                        <div>电话：{contact.phone || "-"}</div>
                      </div>
                    ) : (
                      <div className="text-slate-500">未关联联系人</div>
                    )}
                  </div>
                </div>
                <div>
                  <div className="text-slate-500">公司信息</div>
                  <div className="mt-2 rounded-2xl border border-slate-100 bg-slate-50 p-4">
                    {company ? (
                      <div className="space-y-2">
                        <div className="font-medium text-slate-900">{company.name}</div>
                        <div>行业：{company.industry || "-"}</div>
                        <div>规模：{company.size || "-"}</div>
                        <div>客户类型：{company.customer_type || "-"}</div>
                        <div>应用场景：{company.application_scenario || "-"}</div>
                        <div>目标市场：{company.target_market || "-"}</div>
                        <div>官网：{company.website || "-"}</div>
                        <div>地址：{company.address || "-"}</div>
                      </div>
                    ) : (
                      <div className="text-slate-500">未关联公司</div>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-[1fr_1fr]">
            <Card>
              <CardHeader>
                <CardTitle>评分结果与摘要</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                <div className="rounded-2xl border border-sky-100 bg-sky-50 p-4">
                  <div className="text-slate-500">评分</div>
                  <div className="mt-1 text-3xl font-semibold text-sky-700">{lead.score}</div>
                </div>
                <div className="rounded-2xl border border-slate-100 bg-slate-50 p-4 leading-6 text-slate-600">
                  {lead.need_analysis_summary || "该线索暂无需求分析摘要。"}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>需求分析详情</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                <div>
                  <div className="mb-2 font-medium text-slate-900">客户需求</div>
                  <div className="space-y-2">
                    {(lead.need_analysis_result?.structured_report?.customer_needs ?? []).length === 0 ? (
                      <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-3 text-slate-500">暂无识别结果</div>
                    ) : (
                      (lead.need_analysis_result?.structured_report?.customer_needs ?? []).map((item, index) => (
                        <div key={index} className="rounded-2xl border border-slate-100 px-4 py-3 text-slate-600">
                          {item.detail || item.category || "未命名需求"}
                        </div>
                      ))
                    )}
                  </div>
                </div>
                <div>
                  <div className="mb-2 font-medium text-slate-900">痛点</div>
                  <div className="space-y-2">
                    {(lead.need_analysis_result?.structured_report?.pain_points ?? []).length === 0 ? (
                      <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-3 text-slate-500">暂无识别结果</div>
                    ) : (
                      (lead.need_analysis_result?.structured_report?.pain_points ?? []).map((item, index) => (
                        <div key={index} className="rounded-2xl border border-slate-100 px-4 py-3 text-slate-600">
                          {item.detail || item.category || "未命名痛点"}
                        </div>
                      ))
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-[1fr_1fr]">
            <Card>
              <CardHeader>
                <CardTitle>销售推进面板</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <Label>跟进阶段</Label>
                    <Input value={followUpForm.follow_stage} onChange={(event) => setFollowUpForm((prev) => ({ ...prev, follow_stage: event.target.value }))} placeholder="例如：初步接触 / 打样跟进 / 报价沟通" />
                  </div>
                  <div className="space-y-2">
                    <Label>竞品品牌</Label>
                    <Input value={followUpForm.competitor_brand} onChange={(event) => setFollowUpForm((prev) => ({ ...prev, competitor_brand: event.target.value }))} placeholder="例如：Mimaki / Epson / HP" />
                  </div>
                  <div className="space-y-2 md:col-span-2">
                    <Label>预计成交时间</Label>
                    <Input value={followUpForm.expected_close_date} onChange={(event) => setFollowUpForm((prev) => ({ ...prev, expected_close_date: event.target.value }))} placeholder="例如：2026-09 / 第四季度 / 展会后一个月" />
                  </div>
                  <div className="space-y-2">
                    <Label>成交概率</Label>
                    <Input type="number" min="0" max="100" value={followUpForm.deal_probability} onChange={(event) => setFollowUpForm((prev) => ({ ...prev, deal_probability: event.target.value }))} placeholder="0-100" />
                  </div>
                  <div className="space-y-2">
                    <Label>预计订单金额</Label>
                    <Input type="number" min="0" value={followUpForm.expected_order_amount} onChange={(event) => setFollowUpForm((prev) => ({ ...prev, expected_order_amount: event.target.value }))} placeholder="例如：500000" />
                  </div>
                  <div className="space-y-2">
                    <Label>下一步动作</Label>
                    <Input value={followUpForm.next_action} onChange={(event) => setFollowUpForm((prev) => ({ ...prev, next_action: event.target.value }))} placeholder="例如：发送正式报价 / 安排样机视频会议" />
                  </div>
                  <div className="space-y-2">
                    <Label>下次跟进时间</Label>
                    <Input type="datetime-local" value={followUpForm.next_follow_up_at} onChange={(event) => setFollowUpForm((prev) => ({ ...prev, next_follow_up_at: event.target.value }))} />
                  </div>
                  <div className="space-y-2 md:col-span-2">
                    <Label>本次跟进备注</Label>
                    <Textarea value={followUpForm.last_follow_up_note} onChange={(event) => setFollowUpForm((prev) => ({ ...prev, last_follow_up_note: event.target.value }))} placeholder="例如：已电话沟通，客户要求补充报价和样机视频" />
                  </div>
                  <div className="space-y-2">
                    <Label>打样记录</Label>
                    <Textarea
                      value={followUpForm.sample_records_text}
                      onChange={(event) => setFollowUpForm((prev) => ({ ...prev, sample_records_text: event.target.value }))}
                      placeholder={"每行一条，支持“标题：内容”格式\n例如：第一次打样：客户认可色彩表现\n第二次打样：等待确认材料适配"}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>报价记录</Label>
                    <Textarea
                      value={followUpForm.quote_records_text}
                      onChange={(event) => setFollowUpForm((prev) => ({ ...prev, quote_records_text: event.target.value }))}
                      placeholder={"每行一条，支持“标题：内容”格式\n例如：首轮报价：已发送 UV 平板机方案\n复报价：增加耗材与备件说明"}
                    />
                  </div>
                </div>
                <div className="flex flex-wrap justify-end gap-2">
                  <Button variant="secondary" onClick={() => void handleTaskAction("complete")} disabled={saving}>
                    标记完成
                  </Button>
                  <Button variant="outline" onClick={() => void handleTaskAction("postpone-1")} disabled={saving}>
                    延后 1 天
                  </Button>
                  <Button variant="outline" onClick={() => void handleTaskAction("postpone-3")} disabled={saving}>
                    延后 3 天
                  </Button>
                  <Button onClick={() => void handleSaveFollowUp()} disabled={saving}>
                    {saving ? "保存中..." : "保存销售推进信息"}
                  </Button>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>邮件历史</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {inferredEmails.length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">
                    当前系统未持久化独立邮件历史，若评分未达阈值或未触发自动邮件，则此处为空。
                  </div>
                ) : (
                  inferredEmails.map((item, index) => (
                    <div key={index} className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-4">
                      <div className="flex items-center justify-between gap-3">
                        <div className="font-medium text-slate-900">{item.subject}</div>
                        <Badge tone="warning">{getMailStatusLabel(item.status)}</Badge>
                      </div>
                      <div className="mt-2 text-slate-600">{item.message}</div>
                      <div className="mt-2 text-xs text-slate-500">{formatDate(item.time)}</div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>活动记录</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {relatedActivities.length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">暂无活动记录</div>
                ) : (
                  relatedActivities.map((activity) => (
                    <div key={activity.id} className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-4">
                      <div className="flex items-center justify-between gap-3">
                        <div className="font-medium text-slate-900">{activity.type}</div>
                        <div className="text-xs text-slate-500">{formatDate(activity.date)}</div>
                      </div>
                      <div className="mt-2 text-slate-600">{activity.description || "暂无描述"}</div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-[1fr_1fr]">
            <Card>
              <CardHeader>
                <CardTitle>任务处理历史</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {(lead.task_history ?? []).length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">暂无任务处理历史</div>
                ) : (
                  [...(lead.task_history ?? [])]
                    .slice()
                    .reverse()
                    .map((item, index) => (
                      <div key={index} className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-4">
                        <div className="flex items-center justify-between gap-3">
                          <div className="font-medium text-slate-900">{String(item.action ?? "任务记录")}</div>
                          <div className="text-xs text-slate-500">{formatDate(String(item.created_at ?? ""))}</div>
                        </div>
                        <div className="mt-2 text-slate-600">{String(item.note ?? "-")}</div>
                      </div>
                    ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>打样记录</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {(lead.sample_records ?? []).length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">暂无打样记录</div>
                ) : (
                  (lead.sample_records ?? []).map((item, index) => (
                    <div key={index} className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-4">
                      <div className="font-medium text-slate-900">{String(item.label ?? `打样记录${index + 1}`)}</div>
                      <div className="mt-2 text-slate-600">{String(item.detail ?? "-")}</div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>报价记录</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {(lead.quote_records ?? []).length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">暂无报价记录</div>
                ) : (
                  (lead.quote_records ?? []).map((item, index) => (
                    <div key={index} className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-4">
                      <div className="font-medium text-slate-900">{String(item.label ?? `报价记录${index + 1}`)}</div>
                      <div className="mt-2 text-slate-600">{String(item.detail ?? "-")}</div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>相关商机</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              {relatedOpportunities.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">暂无关联商机</div>
              ) : (
                relatedOpportunities.map((opportunity) => (
                  <div key={opportunity.id} className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-4">
                    <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                      <div className="font-medium text-slate-900">{opportunity.name}</div>
                      <div className="text-sm font-semibold text-violet-700">{formatCurrency(opportunity.amount)}</div>
                    </div>
                    <div className="mt-2 flex flex-wrap gap-2">
                      <Badge tone="info">{opportunity.stage || "未设置阶段"}</Badge>
                      <Badge>{opportunity.probability}%</Badge>
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
