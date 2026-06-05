"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { EmptyState, PageHeader } from "@/components/common";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle } from "@/components/ui";
import { api, type Activity, type Company, type Contact, type Lead, type Opportunity } from "@/lib/api";
import { getLeadStatusLabel, getMailStatusLabel } from "@/lib/labels";
import { extractErrorMessage, formatCurrency, formatDate } from "@/lib/utils";

function scoreTone(score: number) {
  if (score >= 80) return "success";
  if (score >= 60) return "info";
  if (score >= 40) return "warning";
  return "danger";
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
                  <div className="text-slate-500">负责人</div>
                  <div className="mt-1 font-medium text-slate-900">{lead.owner_name || "-"}</div>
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
