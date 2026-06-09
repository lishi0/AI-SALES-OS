"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { PageHeader } from "@/components/common";
import { useAuth } from "@/components/auth-provider";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Select } from "@/components/ui";
import { api, type Lead } from "@/lib/api";
import { addDaysDateTimeLocal, appendTaskHistory, getFollowUpState, getFollowUpStateLabel, formatDate, extractErrorMessage, getTaskCompletionRate, isLongPendingTask } from "@/lib/utils";

type TaskScope = "mine" | "all";

export default function TasksPage() {
  const { session, isAdmin } = useAuth();
  const [leads, setLeads] = useState<Lead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [keyword, setKeyword] = useState("");
  const [scope, setScope] = useState<TaskScope>("mine");
  const [stateFilter, setStateFilter] = useState("all");
  const [taskStatusFilter, setTaskStatusFilter] = useState("open");
  const [actingLeadId, setActingLeadId] = useState<number | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api
      .getLeads()
      .then((response) => {
        if (!active) return;
        setLeads(response.data);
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
  }, []);

  const filteredLeads = useMemo(() => {
    const lowerKeyword = keyword.trim().toLowerCase();
    return leads
      .filter((lead) => {
        const matchesScope =
          scope === "all" || !session?.fullName
            ? true
            : (lead.owner_name || "").trim() === session.fullName.trim() || (lead.owner_name || "").trim() === session.username.trim();
        const followUpState = getFollowUpState(lead.next_follow_up_at);
        const matchesState = stateFilter === "all" || followUpState === stateFilter;
        const matchesTaskStatus = taskStatusFilter === "all" || lead.follow_up_task_status === taskStatusFilter;
        const matchesKeyword =
          !lowerKeyword ||
          [lead.name, lead.owner_name, lead.next_action, lead.follow_stage, lead.customer_type, lead.target_market].join(" ").toLowerCase().includes(lowerKeyword);
        return matchesScope && matchesState && matchesTaskStatus && matchesKeyword;
      })
      .sort((a, b) => {
        const priorityOrder = { overdue: 0, today: 1, upcoming: 2, scheduled: 3, none: 4 } as const;
        const stateA = getFollowUpState(a.next_follow_up_at);
        const stateB = getFollowUpState(b.next_follow_up_at);
        if (priorityOrder[stateA] !== priorityOrder[stateB]) {
          return priorityOrder[stateA] - priorityOrder[stateB];
        }
        return (new Date(a.next_follow_up_at || 0).getTime() || 0) - (new Date(b.next_follow_up_at || 0).getTime() || 0);
      });
  }, [keyword, leads, scope, session?.fullName, session?.username, stateFilter, taskStatusFilter]);

  const summary = useMemo(() => {
    const myLeads = filteredLeads;
    return {
      overdue: myLeads.filter((lead) => getFollowUpState(lead.next_follow_up_at) === "overdue").length,
      today: myLeads.filter((lead) => getFollowUpState(lead.next_follow_up_at) === "today").length,
      upcoming: myLeads.filter((lead) => getFollowUpState(lead.next_follow_up_at) === "upcoming").length,
      completionRate: getTaskCompletionRate(myLeads)
    };
  }, [filteredLeads]);

  const ownerPerformance = useMemo(() => {
    const map = new Map<string, Lead[]>();
    for (const lead of filteredLeads) {
      const key = lead.owner_name || "未分配";
      map.set(key, [...(map.get(key) ?? []), lead]);
    }
    return Array.from(map.entries())
      .map(([ownerName, items]) => ({
        ownerName,
        total: items.length,
        completed: items.filter((item) => item.follow_up_task_status === "completed").length,
        overdue: items.filter((item) => getFollowUpState(item.next_follow_up_at) === "overdue").length,
        completionRate: getTaskCompletionRate(items)
      }))
      .sort((a, b) => b.completionRate - a.completionRate || a.overdue - b.overdue)
      .slice(0, 6);
  }, [filteredLeads]);

  async function handleTaskAction(lead: Lead, mode: "complete" | "postpone-1" | "postpone-3") {
    setActingLeadId(lead.id);
    setError(null);
    setSuccess(null);
    try {
      const note = mode === "complete" ? "已在今日待办页完成任务" : mode === "postpone-1" ? "已在今日待办页延后 1 天" : "已在今日待办页延后 3 天";
      await api.updateLead(lead.id, {
        follow_up_task_status: mode === "complete" ? "completed" : "open",
        last_follow_up_at: mode === "complete" ? new Date().toISOString() : lead.last_follow_up_at,
        last_follow_up_note: note,
        next_follow_up_at: mode === "complete" ? "" : mode === "postpone-1" ? addDaysDateTimeLocal(1) : addDaysDateTimeLocal(3),
        task_history: appendTaskHistory(lead.task_history, { action: mode === "complete" ? "完成任务" : mode === "postpone-1" ? "延后1天" : "延后3天", note, created_at: new Date().toISOString() })
      });
      const response = await api.getLeads();
      setLeads(response.data);
      setSuccess(mode === "complete" ? `已完成「${lead.name}」任务。` : `已调整「${lead.name}」的跟进时间。`);
    } catch (taskError) {
      setError(extractErrorMessage(taskError));
    } finally {
      setActingLeadId(null);
    }
  }

  async function handleAdminRemindCopy() {
    setError(null);
    setSuccess(null);
    try {
      const overdueItems = filteredLeads.filter((lead) => getFollowUpState(lead.next_follow_up_at) === "overdue");
      const message =
        overdueItems.length === 0
          ? "当前没有超期任务。"
          : overdueItems
              .map((lead) => `- ${lead.owner_name || "未分配"}：${lead.name}｜动作：${lead.next_action || "未设置"}｜应跟进：${lead.next_follow_up_at || "未设置"}`)
              .join("\n");
      await navigator.clipboard.writeText(message);
      setSuccess(overdueItems.length === 0 ? "当前没有超期任务，已复制空提醒。" : `已复制 ${overdueItems.length} 条管理员催办文案。`);
    } catch (copyError) {
      setError(extractErrorMessage(copyError));
    }
  }

  async function handleOwnerDigestCopy() {
    setError(null);
    setSuccess(null);
    try {
      const digestGroups = new Map<string, Lead[]>();
      for (const lead of filteredLeads.filter((item) => item.follow_up_task_status !== "completed")) {
        const key = lead.owner_name || "未分配";
        digestGroups.set(key, [...(digestGroups.get(key) ?? []), lead]);
      }
      const text =
        digestGroups.size === 0
          ? "当前没有待处理任务。"
          : Array.from(digestGroups.entries())
              .map(([owner, items]) => {
                const overdue = items.filter((item) => getFollowUpState(item.next_follow_up_at) === "overdue").length;
                const today = items.filter((item) => getFollowUpState(item.next_follow_up_at) === "today").length;
                return [`负责人：${owner}`, `待处理：${items.length} 条`, `超期：${overdue} 条`, `今日：${today} 条`, ...items.slice(0, 5).map((item) => `- ${item.name}｜${item.next_action || "未设置动作"}｜${item.next_follow_up_at || "未设置时间"}`)].join("\n");
              })
              .join("\n\n");
      await navigator.clipboard.writeText(text);
      setSuccess("已复制负责人待办摘要。");
    } catch (copyError) {
      setError(extractErrorMessage(copyError));
    }
  }

  async function handleWeeklyReportCopy() {
    setError(null);
    setSuccess(null);
    try {
      const total = filteredLeads.length;
      const completed = filteredLeads.filter((item) => item.follow_up_task_status === "completed").length;
      const overdue = filteredLeads.filter((item) => getFollowUpState(item.next_follow_up_at) === "overdue").length;
      const longPending = filteredLeads.filter((item) => isLongPendingTask(item)).length;
      const report = [
        "销售任务周报",
        `任务总数：${total}`,
        `已完成：${completed}`,
        `完成率：${getTaskCompletionRate(filteredLeads)}%`,
        `超期未跟进：${overdue}`,
        `长期未处理：${longPending}`,
        "",
        "负责人绩效：",
        ...ownerPerformance.map((item) => `- ${item.ownerName}｜完成率 ${item.completionRate}%｜已完成 ${item.completed}/${item.total}｜超期 ${item.overdue}`)
      ].join("\n");
      await navigator.clipboard.writeText(report);
      setSuccess("已复制管理员周报文案。");
    } catch (copyError) {
      setError(extractErrorMessage(copyError));
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="今日待办"
        description="集中查看销售待跟进任务，默认优先展示我的超期、今日待办和即将到期线索。"
        action={
          <Link href="/leads">
            <Button variant="outline">返回线索管理</Button>
          </Link>
        }
      />

      {error ? <Alert tone="danger">{error}</Alert> : null}
      {success ? <Alert tone="success">{success}</Alert> : null}

      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardContent className="py-6">
            <div className="text-sm text-slate-500">超期未跟进</div>
            <div className="mt-2 text-3xl font-semibold text-red-600">{summary.overdue}</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="py-6">
            <div className="text-sm text-slate-500">今日待办</div>
            <div className="mt-2 text-3xl font-semibold text-sky-700">{summary.today}</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="py-6">
            <div className="text-sm text-slate-500">3天内到期</div>
            <div className="mt-2 text-3xl font-semibold text-amber-600">{summary.upcoming}</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="py-6">
            <div className="text-sm text-slate-500">任务完成率</div>
            <div className="mt-2 text-3xl font-semibold text-emerald-600">{summary.completionRate}%</div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardContent className="grid gap-3 py-6 md:grid-cols-4">
          <Input value={keyword} onChange={(event) => setKeyword(event.target.value)} placeholder="搜索线索、负责人、下一步动作或市场" />
          <Select value={scope} onChange={(event) => setScope(event.target.value as TaskScope)}>
            <option value="mine">我的待办</option>
            <option value="all" disabled={!isAdmin}>
              全部待办{!isAdmin ? "（仅管理员）" : ""}
            </option>
          </Select>
          <Select value={stateFilter} onChange={(event) => setStateFilter(event.target.value)}>
            <option value="all">全部状态</option>
            <option value="overdue">超期未跟进</option>
            <option value="today">今日待跟进</option>
            <option value="upcoming">3天内到期</option>
            <option value="scheduled">已安排</option>
            <option value="none">未设置时间</option>
          </Select>
          <Select value={taskStatusFilter} onChange={(event) => setTaskStatusFilter(event.target.value)}>
            <option value="open">仅看待处理</option>
            <option value="completed">仅看已完成</option>
            <option value="all">全部任务状态</option>
          </Select>
        </CardContent>
      </Card>

      <div className="flex flex-wrap justify-end gap-2">
        <Button variant="ghost" onClick={() => void handleOwnerDigestCopy()}>
          复制负责人摘要
        </Button>
        {isAdmin ? (
          <>
            <Button variant="outline" onClick={() => void handleAdminRemindCopy()}>
              复制管理员催办文案
            </Button>
            <Button variant="outline" onClick={() => void handleWeeklyReportCopy()}>
              复制管理员周报
            </Button>
          </>
        ) : null}
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">任务列表</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {loading ? (
              <div className="text-sm text-slate-500">加载中...</div>
            ) : filteredLeads.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-8 text-sm text-slate-500">当前筛选条件下没有待办任务。</div>
            ) : (
              filteredLeads.map((lead) => {
                const state = getFollowUpState(lead.next_follow_up_at);
                return (
                  <div key={lead.id} className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-4">
                    <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
                      <div className="space-y-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <div className="font-medium text-slate-900">{lead.name}</div>
                          <Badge tone={state === "overdue" ? "danger" : state === "today" ? "info" : state === "upcoming" ? "warning" : "default"}>
                            {getFollowUpStateLabel(state)}
                          </Badge>
                          {lead.follow_up_task_status === "completed" ? <Badge tone="success">已完成</Badge> : null}
                          {isLongPendingTask(lead) ? <Badge tone="warning">长期未处理</Badge> : null}
                        </div>
                        <div className="text-sm text-slate-600">
                          {lead.owner_name || "未分配负责人"} · {lead.follow_stage || "未设置阶段"} · {lead.next_action || "未设置下一步动作"}
                        </div>
                        <div className="text-xs text-slate-500">
                          跟进时间：{lead.next_follow_up_at ? formatDate(lead.next_follow_up_at) : "未设置"} · 最近备注：{lead.last_follow_up_note || "暂无"}
                        </div>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        <Button variant="secondary" onClick={() => void handleTaskAction(lead, "complete")} disabled={actingLeadId === lead.id}>
                          {actingLeadId === lead.id ? "处理中..." : "完成任务"}
                        </Button>
                        <Button variant="ghost" onClick={() => void handleTaskAction(lead, "postpone-1")} disabled={actingLeadId === lead.id}>
                          延后1天
                        </Button>
                        <Button variant="ghost" onClick={() => void handleTaskAction(lead, "postpone-3")} disabled={actingLeadId === lead.id}>
                          延后3天
                        </Button>
                        <Link href={`/leads/${lead.id}`}>
                          <Button variant="secondary">打开详情</Button>
                        </Link>
                        <Link href="/leads">
                          <Button variant="outline">在线索页处理</Button>
                        </Link>
                      </div>
                    </div>
                  </div>
                );
              })
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">负责人绩效</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            {ownerPerformance.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-slate-500">当前没有绩效数据</div>
            ) : (
              ownerPerformance.map((item) => (
                <div key={item.ownerName} className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-4">
                  <div className="flex items-center justify-between gap-3">
                    <div className="font-medium text-slate-900">{item.ownerName}</div>
                    <Badge tone={item.completionRate >= 70 ? "success" : item.completionRate >= 40 ? "warning" : "danger"}>{item.completionRate}%</Badge>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-2">
                    <Badge>总任务 {item.total}</Badge>
                    <Badge tone="success">已完成 {item.completed}</Badge>
                    <Badge tone={item.overdue > 0 ? "danger" : "default"}>超期 {item.overdue}</Badge>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
