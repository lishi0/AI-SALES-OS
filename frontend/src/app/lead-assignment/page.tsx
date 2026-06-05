"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { EmptyState, PageHeader, StatCard } from "@/components/common";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Select, Table, TableBody, TableCell, TableHead, TableHeaderCell, TableInner, TableRow } from "@/components/ui";
import { api, type Lead, type User } from "@/lib/api";
import { getLeadStatusLabel } from "@/lib/labels";
import { extractErrorMessage, normalizeText } from "@/lib/utils";

type AssignmentFilter = "all" | "unassigned" | "assigned" | "high-score";

export default function LeadAssignmentPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [savingLeadId, setSavingLeadId] = useState<number | null>(null);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState<AssignmentFilter>("unassigned");
  const [selectedOwner, setSelectedOwner] = useState("");

  async function loadData() {
    setLoading(true);
    setError(null);
    try {
      const [userRes, leadRes] = await Promise.all([api.getUsers(), api.getLeads()]);
      setUsers(userRes.data);
      setLeads(leadRes.data);
      if (!selectedOwner && userRes.data[0]?.id) {
        setSelectedOwner(userRes.data[0].id);
      }
    } catch (loadError) {
      setError(extractErrorMessage(loadError));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadData();
  }, []);

  const metrics = useMemo(() => {
    const unassigned = leads.filter((lead) => !normalizeText(lead.owner_name)).length;
    const assigned = leads.length - unassigned;
    const highScore = leads.filter((lead) => lead.score >= 70).length;
    return { unassigned, assigned, highScore };
  }, [leads]);

  const filteredLeads = useMemo(() => {
    const keyword = normalizeText(search).toLowerCase();
    return [...leads]
      .filter((lead) => {
        const owner = normalizeText(lead.owner_name);
        const matchesKeyword =
          !keyword ||
          [lead.name, lead.email, lead.phone, lead.source, lead.owner_name, lead.status].join(" ").toLowerCase().includes(keyword);
        const matchesFilter =
          filter === "all" ||
          (filter === "unassigned" && !owner) ||
          (filter === "assigned" && Boolean(owner)) ||
          (filter === "high-score" && lead.score >= 70);
        return matchesKeyword && matchesFilter;
      })
      .sort((a, b) => {
        const aUnassigned = normalizeText(a.owner_name) ? 0 : 1;
        const bUnassigned = normalizeText(b.owner_name) ? 0 : 1;
        if (aUnassigned !== bUnassigned) return bUnassigned - aUnassigned;
        return b.score - a.score;
      });
  }, [filter, leads, search]);

  async function handleAssign(lead: Lead, ownerId: string) {
    if (!normalizeText(ownerId)) return;
    setSavingLeadId(lead.id);
    setError(null);
    setSuccess(null);
    try {
      const selectedUser = users.find((user) => user.id === ownerId);
      const response = await api.assignLeadOwner(lead.id, { owner_id: ownerId });
      setLeads((prev) => prev.map((item) => (item.id === lead.id ? response.data : item)));
      setSuccess(`已将线索「${lead.name}」分配给 ${selectedUser?.full_name || selectedUser?.username || "目标负责人"}。`);
    } catch (assignError) {
      setError(extractErrorMessage(assignError));
    } finally {
      setSavingLeadId(null);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="线索分配"
        description="聚焦待分配和高优先级线索，快速指定负责人并同步到线索管理页。"
        action={
          <Link href="/admin/users">
            <Button variant="outline">维护负责人名单</Button>
          </Link>
        }
      />

      {error ? <Alert tone="danger">{error}</Alert> : null}
      {success ? <Alert tone="success">{success}</Alert> : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <StatCard title="待分配线索" value={`${metrics.unassigned}`} hint="还未设置负责人的线索数量" accent="amber" />
        <StatCard title="已分配线索" value={`${metrics.assigned}`} hint="已绑定负责人的线索数量" accent="emerald" />
        <StatCard title="高优先级线索" value={`${metrics.highScore}`} hint="评分大于等于 70 分的线索" accent="violet" />
        <StatCard title="可选负责人" value={`${users.length}`} hint="来自管理员用户页维护的平台用户档案" accent="sky" />
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">分配设置</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-3 lg:grid-cols-[1.2fr_0.8fr_0.9fr]">
          <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="搜索线索名称、邮箱、来源或当前负责人" />
          <Select value={filter} onChange={(event) => setFilter(event.target.value as AssignmentFilter)}>
            <option value="all">全部线索</option>
            <option value="unassigned">仅看待分配</option>
            <option value="assigned">仅看已分配</option>
            <option value="high-score">仅看高优先级</option>
          </Select>
          <Select value={selectedOwner} onChange={(event) => setSelectedOwner(event.target.value)} disabled={users.length === 0}>
            <option value="">{users.length === 0 ? "请先创建平台用户" : "选择默认负责人"}</option>
            {users.map((user) => (
              <option key={user.id} value={user.id}>
                {user.full_name || user.username}
              </option>
            ))}
          </Select>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">待分配列表</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
              {Array.from({ length: 6 }).map((_, index) => (
                <div key={index} className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-5">
                  <div className="h-5 w-24 animate-pulse rounded bg-slate-200/70" />
                  <div className="mt-3 h-4 w-full animate-pulse rounded bg-slate-200/70" />
                </div>
              ))}
            </div>
          ) : users.length === 0 ? (
            <EmptyState
              title="还没有可分配负责人"
              description="请先到管理员用户页创建平台用户档案，随后即可在本页把 Lead 分给负责人。"
              action={
                <Link href="/admin/users">
                  <Button>前往管理员用户页</Button>
                </Link>
              }
            />
          ) : filteredLeads.length === 0 ? (
            <EmptyState title="当前筛选条件下没有线索" description="可以切换筛选条件，或先在“线索管理”中新建线索。" />
          ) : (
            <Table>
              <TableInner>
                <TableHead>
                  <tr>
                    <TableHeaderCell>线索</TableHeaderCell>
                    <TableHeaderCell>状态 / 评分</TableHeaderCell>
                    <TableHeaderCell>当前负责人</TableHeaderCell>
                    <TableHeaderCell className="text-right">操作</TableHeaderCell>
                  </tr>
                </TableHead>
                <TableBody>
                  {filteredLeads.map((lead) => {
                    const owner = normalizeText(lead.owner_name);
                    return (
                      <TableRow key={lead.id} className={!owner ? "bg-amber-50/60" : ""}>
                        <TableCell>
                          <div className="font-medium text-slate-900">{lead.name}</div>
                          <div className="mt-1 text-xs text-slate-500">{lead.email || lead.phone || "暂无联系方式"}</div>
                          <div className="mt-1 text-xs text-slate-500">{lead.source || "未设置来源"}</div>
                        </TableCell>
                        <TableCell>
                          <div className="flex flex-wrap gap-2">
                            <Badge tone="info">{getLeadStatusLabel(lead.status)}</Badge>
                            <Badge tone={lead.score >= 70 ? "success" : lead.score >= 40 ? "warning" : "default"}>{lead.score} 分</Badge>
                          </div>
                        </TableCell>
                        <TableCell>{owner || "未分配"}</TableCell>
                        <TableCell>
                          <div className="flex justify-end gap-2">
                            <Button
                              variant="secondary"
                              onClick={() => void handleAssign(lead, selectedOwner)}
                              disabled={!normalizeText(selectedOwner) || savingLeadId === lead.id || users.find((user) => user.id === selectedOwner)?.full_name === owner}
                            >
                              {savingLeadId === lead.id ? "分配中..." : owner ? "改派默认负责人" : "分配给默认负责人"}
                            </Button>
                            <Link href={`/leads/${lead.id}`}>
                              <Button variant="outline">查看详情</Button>
                            </Link>
                          </div>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </TableInner>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
