"use client";

import { useEffect, useMemo, useState } from "react";

import { EmptyState, PageHeader } from "@/components/common";
import { Alert, Badge, Button, Card, CardContent, Dialog, Input, Label, Select, Table, TableBody, TableCell, TableHead, TableHeaderCell, TableInner, TableRow } from "@/components/ui";
import { api, type Company, type Lead, type Opportunity } from "@/lib/api";
import { extractErrorMessage, formatCurrency, formatDate, toNumberOrNull } from "@/lib/utils";

type OpportunityFormState = {
  name: string;
  amount: string;
  stage: string;
  probability: string;
  close_date: string;
  lead_id: string;
  company_id: string;
};

const defaultForm: OpportunityFormState = {
  name: "",
  amount: "0",
  stage: "discovery",
  probability: "0",
  close_date: "",
  lead_id: "",
  company_id: ""
};

export default function OpportunitiesPage() {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Opportunity | null>(null);
  const [form, setForm] = useState<OpportunityFormState>(defaultForm);

  async function loadData() {
    setLoading(true);
    setError(null);
    try {
      const [opportunityRes, leadRes, companyRes] = await Promise.all([api.getOpportunities(), api.getLeads(), api.getCompanies()]);
      setOpportunities(opportunityRes.data);
      setLeads(leadRes.data);
      setCompanies(companyRes.data);
    } catch (loadError) {
      setError(extractErrorMessage(loadError));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadData();
  }, []);

  const leadMap = useMemo(() => new Map(leads.map((item) => [item.id, item])), [leads]);
  const companyMap = useMemo(() => new Map(companies.map((item) => [item.id, item])), [companies]);
  const filtered = useMemo(() => {
    const keyword = search.trim().toLowerCase();
    if (!keyword) return opportunities;
    return opportunities.filter((item) => [item.name, item.stage, String(item.amount)].join(" ").toLowerCase().includes(keyword));
  }, [opportunities, search]);

  async function handleSubmit() {
    setSaving(true);
    try {
      const payload = {
        name: form.name,
        amount: Number(form.amount || 0),
        stage: form.stage,
        probability: Number(form.probability || 0),
        close_date: form.close_date || null,
        lead_id: toNumberOrNull(form.lead_id),
        company_id: toNumberOrNull(form.company_id)
      };
      if (editing) {
        await api.updateOpportunity(editing.id, payload);
      } else {
        await api.createOpportunity(payload);
      }
      setFormOpen(false);
      setEditing(null);
      setForm(defaultForm);
      await loadData();
    } catch (submitError) {
      setError(extractErrorMessage(submitError));
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id: number) {
    setSaving(true);
    try {
      await api.deleteOpportunity(id);
      await loadData();
    } catch (deleteError) {
      setError(extractErrorMessage(deleteError));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="商机管理"
        description="查看商机金额、阶段与成交概率，快速维护销售漏斗。"
        action={
          <Button
            onClick={() => {
              setEditing(null);
              setForm(defaultForm);
              setFormOpen(true);
            }}
          >
            新建商机
          </Button>
        }
      />

      {error ? <Alert tone="danger">{error}</Alert> : null}

      <Card>
        <CardContent className="py-6">
          <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="搜索商机名称、金额或阶段" />
        </CardContent>
      </Card>

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }).map((_, index) => (
            <Card key={index}>
              <CardContent className="space-y-3 py-6">
                <div className="h-5 w-32 animate-pulse rounded bg-slate-200/70" />
                <div className="h-4 w-full animate-pulse rounded bg-slate-200/70" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState title="暂无商机" description="从高质量线索中筛选潜在客户，创建商机并跟进阶段。" />
      ) : (
        <Table>
          <TableInner>
            <TableHead>
              <tr>
                <TableHeaderCell>商机</TableHeaderCell>
                <TableHeaderCell>金额 / 阶段</TableHeaderCell>
                <TableHeaderCell>关联线索 / 公司</TableHeaderCell>
                <TableHeaderCell>预计成交</TableHeaderCell>
                <TableHeaderCell className="text-right">操作</TableHeaderCell>
              </tr>
            </TableHead>
            <TableBody>
              {filtered.map((opportunity) => (
                <TableRow key={opportunity.id}>
                  <TableCell>
                    <div className="font-medium text-slate-900">{opportunity.name}</div>
                    <div className="mt-1 text-xs text-slate-500">{opportunity.probability}% 成交概率</div>
                  </TableCell>
                  <TableCell>
                    <div className="font-medium text-violet-700">{formatCurrency(opportunity.amount)}</div>
                    <div className="mt-1">
                      <Badge tone="info">{opportunity.stage || "未设置阶段"}</Badge>
                    </div>
                  </TableCell>
                  <TableCell>
                    <div>{opportunity.lead_id ? leadMap.get(opportunity.lead_id)?.name ?? `#${opportunity.lead_id}` : "未关联线索"}</div>
                    <div className="mt-1 text-xs text-slate-500">{opportunity.company_id ? companyMap.get(opportunity.company_id)?.name ?? `#${opportunity.company_id}` : "未关联公司"}</div>
                  </TableCell>
                  <TableCell>{opportunity.close_date || "-"}</TableCell>
                  <TableCell>
                    <div className="flex justify-end gap-2">
                      <Button
                        variant="outline"
                        onClick={() => {
                          setEditing(opportunity);
                          setForm({
                            name: opportunity.name,
                            amount: String(opportunity.amount ?? 0),
                            stage: opportunity.stage,
                            probability: String(opportunity.probability),
                            close_date: opportunity.close_date || "",
                            lead_id: opportunity.lead_id ? String(opportunity.lead_id) : "",
                            company_id: opportunity.company_id ? String(opportunity.company_id) : ""
                          });
                          setFormOpen(true);
                        }}
                      >
                        编辑
                      </Button>
                      <Button variant="destructive" onClick={() => void handleDelete(opportunity.id)} disabled={saving}>
                        删除
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </TableInner>
        </Table>
      )}

      <Dialog open={formOpen} onClose={() => setFormOpen(false)} title={editing ? "编辑商机" : "新建商机"}>
        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-2">
            <Label>商机名称</Label>
            <Input value={form.name} onChange={(event) => setForm((prev) => ({ ...prev, name: event.target.value }))} />
          </div>
          <div className="space-y-2">
            <Label>金额</Label>
            <Input type="number" value={form.amount} onChange={(event) => setForm((prev) => ({ ...prev, amount: event.target.value }))} />
          </div>
          <div className="space-y-2">
            <Label>阶段</Label>
            <Select value={form.stage} onChange={(event) => setForm((prev) => ({ ...prev, stage: event.target.value }))}>
              <option value="discovery">discovery</option>
              <option value="qualification">qualification</option>
              <option value="proposal">proposal</option>
              <option value="negotiation">negotiation</option>
              <option value="won">won</option>
              <option value="lost">lost</option>
            </Select>
          </div>
          <div className="space-y-2">
            <Label>成交概率</Label>
            <Input type="number" min="0" max="100" value={form.probability} onChange={(event) => setForm((prev) => ({ ...prev, probability: event.target.value }))} />
          </div>
          <div className="space-y-2">
            <Label>预计成交日期</Label>
            <Input type="date" value={form.close_date} onChange={(event) => setForm((prev) => ({ ...prev, close_date: event.target.value }))} />
          </div>
          <div className="space-y-2">
            <Label>关联线索</Label>
            <Select value={form.lead_id} onChange={(event) => setForm((prev) => ({ ...prev, lead_id: event.target.value }))}>
              <option value="">未关联</option>
              {leads.map((lead) => (
                <option key={lead.id} value={lead.id}>
                  {lead.name}
                </option>
              ))}
            </Select>
          </div>
          <div className="space-y-2 md:col-span-2">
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
        </div>
        <div className="mt-6 flex justify-end gap-3">
          <Button variant="outline" onClick={() => setFormOpen(false)}>
            取消
          </Button>
          <Button onClick={() => void handleSubmit()} disabled={!form.name.trim() || saving}>
            {saving ? "保存中..." : "保存"}
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
