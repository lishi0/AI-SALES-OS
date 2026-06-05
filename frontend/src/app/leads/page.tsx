"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { EmptyState, PageHeader, PaginationControls } from "@/components/common";
import {
  Alert,
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Checkbox,
  Dialog,
  Input,
  Label,
  Select,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableInner,
  TableRow
} from "@/components/ui";
import { api, type BatchOperationResponse, type Company, type Contact, type CustomerSearchResponse, type Lead, type User } from "@/lib/api";
import { getLeadStatusLabel, leadStatusOptions } from "@/lib/labels";
import { extractErrorMessage, formatDate, normalizeText, paginate, toNumberOrNull } from "@/lib/utils";

type LeadFormState = {
  name: string;
  email: string;
  phone: string;
  source: string;
  status: string;
  owner_name: string;
  company_id: string;
  contact_id: string;
};

const defaultForm: LeadFormState = {
  name: "",
  email: "",
  phone: "",
  source: "",
  status: "new",
  owner_name: "",
  company_id: "",
  contact_id: ""
};

const pageSize = 8;

function getScoreTone(score: number) {
  if (score >= 80) return "success";
  if (score >= 60) return "info";
  if (score >= 40) return "warning";
  return "danger";
}

function renderAnalysisSummary(lead: Lead) {
  return lead.need_analysis_summary || lead.need_analysis_result?.summary || "尚未生成需求分析";
}

function buildBatchSummary(action: string, result: BatchOperationResponse) {
  const failedItems = result.items.filter((item) => !item.success).slice(0, 2);
  const suffix =
    failedItems.length > 0
      ? ` 失败示例：${failedItems.map((item) => `${item.item_id}（${item.message || "执行失败"}）`).join("；")}`
      : "";
  return `${action}完成：成功 ${result.success_count} 条，失败 ${result.failure_count} 条。${suffix}`.trim();
}

export default function LeadsPage() {
  const searchParams = useSearchParams();
  const [leads, setLeads] = useState<Lead[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [scoreFilter, setScoreFilter] = useState("all");
  const [page, setPage] = useState(1);
  const [aiQuery, setAiQuery] = useState("");
  const [aiLoading, setAiLoading] = useState(false);
  const [aiResult, setAiResult] = useState<CustomerSearchResponse | null>(null);

  const [formOpen, setFormOpen] = useState(false);
  const [previewLead, setPreviewLead] = useState<Lead | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Lead | null>(null);
  const [editingLead, setEditingLead] = useState<Lead | null>(null);
  const [form, setForm] = useState<LeadFormState>(defaultForm);

  const [selectedLeadIds, setSelectedLeadIds] = useState<number[]>([]);
  const [batchDeleting, setBatchDeleting] = useState(false);
  const [batchStatusSaving, setBatchStatusSaving] = useState(false);
  const [batchAssigning, setBatchAssigning] = useState(false);
  const [batchStatus, setBatchStatus] = useState("qualified");
  const [batchOwnerId, setBatchOwnerId] = useState("");

  const highlightedLeadId = Number(searchParams.get("highlightLead") ?? 0);
  const importedFromAISearch = searchParams.get("source") === "ai-search-import";

  async function loadData() {
    setLoading(true);
    setError(null);
    try {
      const [leadRes, companyRes, contactRes, userRes] = await Promise.all([
        api.getLeads(),
        api.getCompanies(),
        api.getContacts(),
        api.getUsers()
      ]);
      setLeads(leadRes.data);
      setCompanies(companyRes.data);
      setContacts(contactRes.data);
      setUsers(userRes.data);
      setBatchOwnerId((prev) => prev || userRes.data[0]?.id || "");
    } catch (loadError) {
      setError(extractErrorMessage(loadError));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadData();
  }, []);

  useEffect(() => {
    setSelectedLeadIds((prev) => prev.filter((id) => leads.some((lead) => lead.id === id)));
  }, [leads]);

  const companyMap = useMemo(() => new Map(companies.map((item) => [item.id, item])), [companies]);
  const contactMap = useMemo(() => new Map(contacts.map((item) => [item.id, item])), [contacts]);

  const statusOptions = useMemo(() => {
    const values = new Set<string>(["new", "qualified", "nurturing", "closed"]);
    for (const lead of leads) {
      if (lead.status) values.add(lead.status);
    }
    return Array.from(values);
  }, [leads]);

  const filteredLeads = useMemo(() => {
    const keyword = search.trim().toLowerCase();
    const matched = leads.filter((lead) => {
      const matchesSearch =
        !keyword ||
        [lead.name, lead.email, lead.phone, lead.source, lead.status, lead.owner_name]
          .join(" ")
          .toLowerCase()
          .includes(keyword);

      const matchesStatus = statusFilter === "all" || (lead.status || "未设置") === statusFilter;
      const matchesScore =
        scoreFilter === "all" ||
        (scoreFilter === "high" && lead.score >= 70) ||
        (scoreFilter === "medium" && lead.score >= 40 && lead.score < 70) ||
        (scoreFilter === "low" && lead.score < 40);

      return matchesSearch && matchesStatus && matchesScore;
    });
    if (!highlightedLeadId) {
      return matched;
    }
    return [...matched].sort((a, b) => {
      if (a.id === highlightedLeadId) return -1;
      if (b.id === highlightedLeadId) return 1;
      return b.id - a.id;
    });
  }, [highlightedLeadId, leads, scoreFilter, search, statusFilter]);

  const pagination = useMemo(() => paginate(filteredLeads, page, pageSize), [filteredLeads, page]);
  const currentPageLeadIds = useMemo(() => pagination.pageItems.map((lead) => lead.id), [pagination.pageItems]);
  const allCurrentPageChecked =
    currentPageLeadIds.length > 0 && currentPageLeadIds.every((leadId) => selectedLeadIds.includes(leadId));

  async function handleSubmit() {
    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const payload = {
        name: form.name,
        email: form.email,
        phone: form.phone,
        source: form.source,
        status: form.status,
        owner_name: form.owner_name,
        company_id: toNumberOrNull(form.company_id),
        contact_id: toNumberOrNull(form.contact_id)
      };

      if (editingLead) {
        await api.updateLead(editingLead.id, payload);
        setSuccess(`已更新线索「${form.name}」。`);
      } else {
        await api.createLead(payload);
        setSuccess(`已创建线索「${form.name}」。`);
      }

      setFormOpen(false);
      setEditingLead(null);
      setForm(defaultForm);
      await loadData();
    } catch (submitError) {
      setError(extractErrorMessage(submitError));
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete() {
    if (!deleteTarget) return;
    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      await api.deleteLead(deleteTarget.id);
      setSuccess(`已删除线索「${deleteTarget.name}」。`);
      setDeleteTarget(null);
      await loadData();
    } catch (deleteError) {
      setError(extractErrorMessage(deleteError));
    } finally {
      setSaving(false);
    }
  }

  function openCreateDialog() {
    setEditingLead(null);
    setForm(defaultForm);
    setFormOpen(true);
  }

  function openEditDialog(lead: Lead) {
    setEditingLead(lead);
    setForm({
      name: lead.name,
      email: lead.email,
      phone: lead.phone,
      source: lead.source,
      status: lead.status || "new",
      owner_name: lead.owner_name || "",
      company_id: lead.company_id ? String(lead.company_id) : "",
      contact_id: lead.contact_id ? String(lead.contact_id) : ""
    });
    setFormOpen(true);
  }

  function toggleLeadSelection(leadId: number, checked: boolean) {
    setSelectedLeadIds((prev) => {
      if (checked) {
        return prev.includes(leadId) ? prev : [...prev, leadId];
      }
      return prev.filter((id) => id !== leadId);
    });
  }

  function toggleCurrentPageSelection(checked: boolean) {
    setSelectedLeadIds((prev) => {
      if (checked) {
        return Array.from(new Set([...prev, ...currentPageLeadIds]));
      }
      return prev.filter((id) => !currentPageLeadIds.includes(id));
    });
  }

  async function handleBatchDelete() {
    if (selectedLeadIds.length === 0) return;
    setBatchDeleting(true);
    setError(null);
    setSuccess(null);
    try {
      const response = await api.batchDeleteLeads({ lead_ids: selectedLeadIds });
      setSuccess(buildBatchSummary("批量删除", response.data));
      setSelectedLeadIds([]);
      await loadData();
    } catch (batchError) {
      setError(extractErrorMessage(batchError));
    } finally {
      setBatchDeleting(false);
    }
  }

  async function handleBatchUpdateStatus() {
    if (selectedLeadIds.length === 0 || !normalizeText(batchStatus)) return;
    setBatchStatusSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const response = await api.batchUpdateLeadStatus({ lead_ids: selectedLeadIds, status: batchStatus });
      setSuccess(buildBatchSummary(`批量改为${getLeadStatusLabel(batchStatus)}`, response.data));
      setSelectedLeadIds([]);
      await loadData();
    } catch (batchError) {
      setError(extractErrorMessage(batchError));
    } finally {
      setBatchStatusSaving(false);
    }
  }

  async function handleBatchAssignOwner() {
    if (selectedLeadIds.length === 0 || !normalizeText(batchOwnerId)) return;
    setBatchAssigning(true);
    setError(null);
    setSuccess(null);
    try {
      const response = await api.batchAssignLeadOwner({ lead_ids: selectedLeadIds, owner_id: batchOwnerId });
      const ownerName = users.find((user) => user.id === batchOwnerId)?.full_name || users.find((user) => user.id === batchOwnerId)?.username || "目标负责人";
      setSuccess(buildBatchSummary(`批量分配给${ownerName}`, response.data));
      setSelectedLeadIds([]);
      await loadData();
    } catch (batchError) {
      setError(extractErrorMessage(batchError));
    } finally {
      setBatchAssigning(false);
    }
  }

  async function handleAiSearch() {
    if (!aiQuery.trim()) return;
    setAiLoading(true);
    setError(null);
    try {
      const response = await api.searchCustomers({ query: aiQuery, limit: 12 });
      setAiResult(response.data);
    } catch (searchError) {
      setError(extractErrorMessage(searchError));
    } finally {
      setAiLoading(false);
    }
  }

  const aiMatchedIds = new Set((aiResult?.items ?? []).map((item) => item.lead_id));

  return (
    <div className="space-y-6">
      <PageHeader
        title="线索管理"
        description="集中查看线索列表，支持分页、搜索、筛选、创建、编辑、删除，并展示评分与需求分析结果。"
        action={
          <div className="flex flex-wrap gap-2">
            <Link href="/lead-assignment">
              <Button variant="outline">进入线索分配</Button>
            </Link>
            <Button onClick={openCreateDialog}>新建线索</Button>
          </div>
        }
      />

      {error ? <Alert tone="danger">{error}</Alert> : null}
      {success ? <Alert tone="success">{success}</Alert> : null}
      {importedFromAISearch && highlightedLeadId ? (
        <Alert tone="success">已定位并高亮 AI 搜索中心刚导入的线索记录。</Alert>
      ) : null}

      <Card className="overflow-hidden border-sky-100 bg-gradient-to-br from-white via-sky-50 to-cyan-50">
        <CardHeader>
          <CardTitle className="text-base">AI 搜索筛选客户</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 lg:grid-cols-[1.3fr_auto]">
            <Input
              value={aiQuery}
              onChange={(event) => setAiQuery(event.target.value)}
              placeholder="例如：找 CEO 级别、AI SaaS 行业、评分高于 70 的客户"
            />
            <Button onClick={() => void handleAiSearch()} disabled={!aiQuery.trim() || aiLoading}>
              {aiLoading ? "搜索中..." : "AI 搜索"}
            </Button>
          </div>
          {aiResult ? (
            <div className="space-y-4">
              <div className="rounded-2xl border border-sky-100 bg-white/80 p-4 text-sm text-slate-700">
                <div className="font-medium text-slate-900">筛选结论</div>
                <div className="mt-2">{aiResult.summary}</div>
                <div className="mt-2 text-xs text-slate-500">解析条件：{aiResult.interpreted_query || "-"}</div>
              </div>
              <div className="grid gap-3 xl:grid-cols-2">
                {aiResult.items.length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-8 text-sm text-slate-500">
                    没有找到匹配客户，建议放宽行业、职位或评分条件。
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
                        <Badge>{item.contact_position || "未设置职位"}</Badge>
                        <Badge tone={item.lead_score >= 70 ? "success" : "default"}>线索评分 {item.lead_score}</Badge>
                      </div>
                      <div className="mt-3 text-sm leading-6 text-slate-600">{item.need_analysis_summary || "暂无需求分析摘要"}</div>
                      <div className="mt-3 text-xs text-slate-500">匹配原因：{item.match_reasons.join("；")}</div>
                      <div className="mt-4">
                        <Link href={`/leads/${item.lead_id}`}>
                          <Button variant="secondary">查看客户详情</Button>
                        </Link>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          ) : (
            <div className="text-sm text-slate-500">使用自然语言描述目标客户画像，系统会自动筛选相关线索并给出匹配原因。</div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardContent className="grid gap-3 py-6 md:grid-cols-[1.4fr_0.8fr_0.8fr]">
          <Input
            value={search}
            onChange={(event) => {
              setSearch(event.target.value);
              setPage(1);
            }}
            placeholder="搜索线索名称、邮箱、手机号、来源"
          />
          <Select
            value={statusFilter}
            onChange={(event) => {
              setStatusFilter(event.target.value);
              setPage(1);
            }}
          >
            <option value="all">全部状态</option>
            {statusOptions.map((status) => (
              <option key={status} value={status}>
                {getLeadStatusLabel(status)}
              </option>
            ))}
          </Select>
          <Select
            value={scoreFilter}
            onChange={(event) => {
              setScoreFilter(event.target.value);
              setPage(1);
            }}
          >
            <option value="all">全部评分</option>
            <option value="high">高分（70+）</option>
            <option value="medium">中分（40-69）</option>
            <option value="low">低分（0-39）</option>
          </Select>
        </CardContent>
      </Card>

      {!loading && filteredLeads.length > 0 ? (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">批量操作</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap items-center gap-3 text-sm">
              <span className="font-medium text-slate-900">已选 {selectedLeadIds.length} 条线索</span>
              <Button size="sm" variant="outline" onClick={() => toggleCurrentPageSelection(!allCurrentPageChecked)}>
                {allCurrentPageChecked ? "取消本页全选" : "本页全选"}
              </Button>
              <Button size="sm" variant="ghost" onClick={() => setSelectedLeadIds([])} disabled={selectedLeadIds.length === 0}>
                清空选择
              </Button>
            </div>

            <div className="grid gap-3 xl:grid-cols-[0.9fr_auto_0.9fr_auto_auto]">
              <Select value={batchStatus} onChange={(event) => setBatchStatus(event.target.value)}>
                {leadStatusOptions.map((option) => (
                  <option key={option.value} value={option.value}>
                    批量改为 {option.label}
                  </option>
                ))}
              </Select>
              <Button onClick={() => void handleBatchUpdateStatus()} disabled={selectedLeadIds.length === 0 || batchStatusSaving || batchDeleting || batchAssigning}>
                {batchStatusSaving ? "状态更新中..." : "批量改状态"}
              </Button>
              <Select value={batchOwnerId} onChange={(event) => setBatchOwnerId(event.target.value)} disabled={users.length === 0}>
                <option value="">{users.length === 0 ? "暂无可分配负责人" : "选择负责人"}</option>
                {users.map((user) => (
                  <option key={user.id} value={user.id}>
                    {user.full_name || user.username}
                  </option>
                ))}
              </Select>
              <Button onClick={() => void handleBatchAssignOwner()} disabled={selectedLeadIds.length === 0 || !normalizeText(batchOwnerId) || batchAssigning || batchDeleting || batchStatusSaving}>
                {batchAssigning ? "分配中..." : "批量分配负责人"}
              </Button>
              <Button variant="destructive" onClick={() => void handleBatchDelete()} disabled={selectedLeadIds.length === 0 || batchDeleting || batchAssigning || batchStatusSaving}>
                {batchDeleting ? "删除中..." : "批量删除"}
              </Button>
            </div>
          </CardContent>
        </Card>
      ) : null}

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }).map((_, index) => (
            <Card key={index}>
              <CardContent className="space-y-3 py-6">
                <div className="h-5 w-28 animate-pulse rounded bg-slate-200/70" />
                <div className="h-4 w-full animate-pulse rounded bg-slate-200/70" />
                <div className="h-4 w-4/5 animate-pulse rounded bg-slate-200/70" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : pagination.pageItems.length === 0 ? (
        <EmptyState
          title="没有匹配的线索"
          description="调整搜索词或筛选条件，或者直接新建一条线索。"
          action={<Button onClick={openCreateDialog}>新建线索</Button>}
        />
      ) : (
        <>
          <div className="hidden xl:block">
            <Table>
              <TableInner>
                <TableHead>
                  <tr>
                    <TableHeaderCell className="w-12">
                      <Checkbox
                        checked={allCurrentPageChecked}
                        onChange={(event) => toggleCurrentPageSelection(event.target.checked)}
                        aria-label="全选当前页线索"
                      />
                    </TableHeaderCell>
                    <TableHeaderCell>线索</TableHeaderCell>
                    <TableHeaderCell>来源 / 状态</TableHeaderCell>
                    <TableHeaderCell>关联信息</TableHeaderCell>
                    <TableHeaderCell>评分</TableHeaderCell>
                    <TableHeaderCell>需求分析</TableHeaderCell>
                    <TableHeaderCell className="text-right">操作</TableHeaderCell>
                  </tr>
                </TableHead>
                <TableBody>
                  {pagination.pageItems.map((lead) => (
                    <TableRow
                      key={lead.id}
                      className={`cursor-pointer ${highlightedLeadId === lead.id ? "bg-amber-50 ring-1 ring-amber-200" : aiMatchedIds.has(lead.id) ? "bg-sky-50/70" : ""}`}
                      onClick={() => setPreviewLead(lead)}
                    >
                      <TableCell onClick={(event) => event.stopPropagation()}>
                        <Checkbox
                          checked={selectedLeadIds.includes(lead.id)}
                          onChange={(event) => toggleLeadSelection(lead.id, event.target.checked)}
                          aria-label={`选择线索 ${lead.name}`}
                        />
                      </TableCell>
                      <TableCell>
                        <div className="font-medium text-slate-900">{lead.name}</div>
                        <div className="mt-1 text-xs text-slate-500">{lead.email || lead.phone || "暂无联系方式"}</div>
                      </TableCell>
                      <TableCell>
                        <div>{lead.source || "未设置来源"}</div>
                        <div className="mt-1 flex flex-wrap gap-2">
                          <Badge tone="info">{getLeadStatusLabel(lead.status)}</Badge>
                          {lead.owner_name ? <Badge>{lead.owner_name}</Badge> : null}
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="text-xs text-slate-600">公司：{lead.company_id ? companyMap.get(lead.company_id)?.name ?? `#${lead.company_id}` : "未关联"}</div>
                        <div className="mt-1 text-xs text-slate-600">联系人：{lead.contact_id ? contactMap.get(lead.contact_id)?.name ?? `#${lead.contact_id}` : "未关联"}</div>
                      </TableCell>
                      <TableCell>
                        <Badge tone={getScoreTone(lead.score)}>{lead.score} 分</Badge>
                      </TableCell>
                      <TableCell className="max-w-sm">
                        <div className="line-clamp-2 text-xs leading-6 text-slate-600">{renderAnalysisSummary(lead)}</div>
                      </TableCell>
                      <TableCell>
                        <div className="flex justify-end gap-2" onClick={(event) => event.stopPropagation()}>
                          <Button variant="outline" onClick={() => openEditDialog(lead)}>
                            编辑
                          </Button>
                          <Link href="/lead-assignment">
                            <Button variant="ghost">分配</Button>
                          </Link>
                          <Link href={`/leads/${lead.id}`}>
                            <Button variant="secondary">详情</Button>
                          </Link>
                          <Button variant="destructive" onClick={() => setDeleteTarget(lead)}>
                            删除
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </TableInner>
            </Table>
          </div>

          <div className="grid gap-4 xl:hidden">
            {pagination.pageItems.map((lead) => (
              <Card
                key={lead.id}
                className={`cursor-pointer ${highlightedLeadId === lead.id ? "ring-2 ring-amber-300 bg-amber-50/50" : aiMatchedIds.has(lead.id) ? "ring-2 ring-sky-200" : ""}`}
                onClick={() => setPreviewLead(lead)}
              >
                <CardContent className="space-y-4 py-6">
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-start gap-3">
                      <div onClick={(event) => event.stopPropagation()}>
                        <Checkbox
                          checked={selectedLeadIds.includes(lead.id)}
                          onChange={(event) => toggleLeadSelection(lead.id, event.target.checked)}
                          aria-label={`选择线索 ${lead.name}`}
                        />
                      </div>
                      <div>
                        <div className="text-lg font-semibold text-slate-900">{lead.name}</div>
                        <div className="mt-1 text-sm text-slate-500">{lead.email || lead.phone || "暂无联系方式"}</div>
                      </div>
                    </div>
                    <Badge tone={getScoreTone(lead.score)}>{lead.score} 分</Badge>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Badge tone="info">{getLeadStatusLabel(lead.status)}</Badge>
                    <Badge>{lead.source || "未设置来源"}</Badge>
                    {lead.owner_name ? <Badge tone="warning">负责人 {lead.owner_name}</Badge> : null}
                  </div>
                  <div className="text-sm leading-6 text-slate-600">{renderAnalysisSummary(lead)}</div>
                  <div className="flex flex-wrap gap-2" onClick={(event) => event.stopPropagation()}>
                    <Button variant="outline" onClick={() => openEditDialog(lead)}>
                      编辑
                    </Button>
                    <Link href="/lead-assignment">
                      <Button variant="ghost">分配</Button>
                    </Link>
                    <Link href={`/leads/${lead.id}`}>
                      <Button variant="secondary">详情</Button>
                    </Link>
                    <Button variant="destructive" onClick={() => setDeleteTarget(lead)}>
                      删除
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          <PaginationControls page={pagination.currentPage} totalPages={pagination.totalPages} total={pagination.total} onChange={setPage} />
        </>
      )}

      <Dialog
        open={formOpen}
        onClose={() => {
          setFormOpen(false);
          setEditingLead(null);
        }}
        title={editingLead ? "编辑线索" : "新建线索"}
        description="填写基础资料后，系统会在创建后自动触发评分与需求分析工作流。"
      >
        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-2">
            <Label>线索名称</Label>
            <Input value={form.name} onChange={(event) => setForm((prev) => ({ ...prev, name: event.target.value }))} placeholder="请输入线索名称" />
          </div>
          <div className="space-y-2">
            <Label>邮箱</Label>
            <Input value={form.email} onChange={(event) => setForm((prev) => ({ ...prev, email: event.target.value }))} placeholder="请输入邮箱" />
          </div>
          <div className="space-y-2">
            <Label>手机号</Label>
            <Input value={form.phone} onChange={(event) => setForm((prev) => ({ ...prev, phone: event.target.value }))} placeholder="请输入手机号" />
          </div>
          <div className="space-y-2">
            <Label>线索来源</Label>
            <Input value={form.source} onChange={(event) => setForm((prev) => ({ ...prev, source: event.target.value }))} placeholder="例如 官网咨询 / 展会" />
          </div>
          <div className="space-y-2">
            <Label>状态</Label>
            <Select value={form.status} onChange={(event) => setForm((prev) => ({ ...prev, status: event.target.value }))}>
              {leadStatusOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </Select>
          </div>
          <div className="space-y-2">
            <Label>负责人</Label>
            <Input value={form.owner_name} onChange={(event) => setForm((prev) => ({ ...prev, owner_name: event.target.value }))} placeholder="请输入负责人" />
          </div>
          <div className="space-y-2">
            <Label>关联公司</Label>
            <Select value={form.company_id} onChange={(event) => setForm((prev) => ({ ...prev, company_id: event.target.value }))}>
              <option value="">未关联</option>
              {companies.map((company) => (
                <option key={company.id} value={company.id}>
                  {company.name}
                </option>
              ))}
            </Select>
          </div>
          <div className="space-y-2 md:col-span-2">
            <Label>关联联系人</Label>
            <Select value={form.contact_id} onChange={(event) => setForm((prev) => ({ ...prev, contact_id: event.target.value }))}>
              <option value="">未关联</option>
              {contacts.map((contact) => (
                <option key={contact.id} value={contact.id}>
                  {contact.name} {contact.position ? `· ${contact.position}` : ""}
                </option>
              ))}
            </Select>
          </div>
        </div>
        <div className="mt-6 flex justify-end gap-3">
          <Button variant="outline" onClick={() => setFormOpen(false)}>
            取消
          </Button>
          <Button onClick={() => void handleSubmit()} disabled={saving || !form.name.trim()}>
            {saving ? "保存中..." : editingLead ? "保存修改" : "创建线索"}
          </Button>
        </div>
      </Dialog>

      <Dialog
        open={Boolean(previewLead)}
        onClose={() => setPreviewLead(null)}
        title={previewLead?.name ?? "线索详情"}
        description="快速预览评分、关联关系和需求分析。"
        size="wide"
      >
        {previewLead ? (
          <div className="grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">基本信息</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div>邮箱：{previewLead.email || "-"}</div>
                <div>手机号：{previewLead.phone || "-"}</div>
                <div>来源：{previewLead.source || "-"}</div>
                <div>状态：{getLeadStatusLabel(previewLead.status)}</div>
                <div>负责人：{previewLead.owner_name || "-"}</div>
                <div>评分：{previewLead.score}</div>
                <div>创建时间：{formatDate(previewLead.created_at)}</div>
                <div>公司：{previewLead.company_id ? companyMap.get(previewLead.company_id)?.name ?? `#${previewLead.company_id}` : "-"}</div>
                <div>联系人：{previewLead.contact_id ? contactMap.get(previewLead.contact_id)?.name ?? `#${previewLead.contact_id}` : "-"}</div>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-base">需求分析结果</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                <div className="rounded-2xl border border-slate-100 bg-slate-50 p-4 leading-6 text-slate-600">{renderAnalysisSummary(previewLead)}</div>
                <div>
                  <div className="mb-2 font-medium text-slate-900">客户需求</div>
                  <div className="space-y-2 text-slate-600">
                    {(previewLead.need_analysis_result?.structured_report?.customer_needs ?? []).length === 0
                      ? "暂无识别结果"
                      : (previewLead.need_analysis_result?.structured_report?.customer_needs ?? []).map((item, index) => (
                          <div key={index} className="rounded-2xl border border-slate-100 px-4 py-3">
                            {item.detail || item.category || "未命名需求"}
                          </div>
                        ))}
                  </div>
                </div>
              </CardContent>
            </Card>
            <div className="flex justify-end lg:col-span-2">
              <Link href={`/leads/${previewLead.id}`}>
                <Button>进入详情页</Button>
              </Link>
            </div>
          </div>
        ) : null}
      </Dialog>

      <Dialog
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="删除线索"
        description="此操作不可撤销，请确认是否继续。"
      >
        <div className="space-y-4">
          <p className="text-sm text-slate-600">你将删除线索「{deleteTarget?.name}」，删除后将无法恢复。</p>
          <div className="flex justify-end gap-3">
            <Button variant="outline" onClick={() => setDeleteTarget(null)}>
              取消
            </Button>
            <Button variant="destructive" onClick={() => void handleDelete()} disabled={saving}>
              {saving ? "删除中..." : "确认删除"}
            </Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
