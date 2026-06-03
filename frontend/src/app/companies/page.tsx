"use client";

import { useEffect, useMemo, useState } from "react";

import { EmptyState, PageHeader } from "@/components/common";
import { Alert, Badge, Button, Card, CardContent, Dialog, Input, Label, Table, TableBody, TableCell, TableHead, TableHeaderCell, TableInner, TableRow } from "@/components/ui";
import { api, type Company } from "@/lib/api";
import { extractErrorMessage, formatDate } from "@/lib/utils";

type CompanyFormState = {
  name: string;
  industry: string;
  size: string;
  website: string;
  address: string;
};

const defaultForm: CompanyFormState = {
  name: "",
  industry: "",
  size: "",
  website: "",
  address: ""
};

export default function CompaniesPage() {
  const [companies, setCompanies] = useState<Company[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Company | null>(null);
  const [form, setForm] = useState<CompanyFormState>(defaultForm);

  async function loadCompanies() {
    setLoading(true);
    setError(null);
    try {
      const response = await api.getCompanies();
      setCompanies(response.data);
    } catch (loadError) {
      setError(extractErrorMessage(loadError));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadCompanies();
  }, []);

  const filtered = useMemo(() => {
    const keyword = search.trim().toLowerCase();
    if (!keyword) return companies;
    return companies.filter((item) => [item.name, item.industry, item.size, item.website, item.address].join(" ").toLowerCase().includes(keyword));
  }, [companies, search]);

  async function handleSubmit() {
    setSaving(true);
    try {
      if (editing) {
        await api.updateCompany(editing.id, form);
      } else {
        await api.createCompany(form);
      }
      setFormOpen(false);
      setEditing(null);
      setForm(defaultForm);
      await loadCompanies();
    } catch (submitError) {
      setError(extractErrorMessage(submitError));
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id: number) {
    setSaving(true);
    try {
      await api.deleteCompany(id);
      await loadCompanies();
    } catch (deleteError) {
      setError(extractErrorMessage(deleteError));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="公司管理"
        description="维护客户公司档案，包括行业、规模、官网和地址信息。"
        action={
          <Button
            onClick={() => {
              setEditing(null);
              setForm(defaultForm);
              setFormOpen(true);
            }}
          >
            新建公司
          </Button>
        }
      />

      {error ? <Alert tone="danger">{error}</Alert> : null}

      <Card>
        <CardContent className="py-6">
          <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="搜索公司名称、行业、规模或官网" />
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
        <EmptyState title="暂无公司数据" description="你可以先创建公司，供联系人、线索和商机关联使用。" />
      ) : (
        <Table>
          <TableInner>
            <TableHead>
              <tr>
                <TableHeaderCell>公司名称</TableHeaderCell>
                <TableHeaderCell>行业 / 规模</TableHeaderCell>
                <TableHeaderCell>官网 / 地址</TableHeaderCell>
                <TableHeaderCell>更新时间</TableHeaderCell>
                <TableHeaderCell className="text-right">操作</TableHeaderCell>
              </tr>
            </TableHead>
            <TableBody>
              {filtered.map((company) => (
                <TableRow key={company.id}>
                  <TableCell>
                    <div className="font-medium text-slate-900">{company.name}</div>
                  </TableCell>
                  <TableCell>
                    <div>{company.industry || "未设置行业"}</div>
                    <div className="mt-1 text-xs text-slate-500">{company.size || "未设置规模"}</div>
                  </TableCell>
                  <TableCell>
                    <div>{company.website || "-"}</div>
                    <div className="mt-1 text-xs text-slate-500">{company.address || "-"}</div>
                  </TableCell>
                  <TableCell>{formatDate(company.updated_at)}</TableCell>
                  <TableCell>
                    <div className="flex justify-end gap-2">
                      <Button
                        variant="outline"
                        onClick={() => {
                          setEditing(company);
                          setForm({
                            name: company.name,
                            industry: company.industry,
                            size: company.size,
                            website: company.website,
                            address: company.address
                          });
                          setFormOpen(true);
                        }}
                      >
                        编辑
                      </Button>
                      <Button variant="destructive" onClick={() => void handleDelete(company.id)} disabled={saving}>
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

      <Dialog open={formOpen} onClose={() => setFormOpen(false)} title={editing ? "编辑公司" : "新建公司"}>
        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-2">
            <Label>公司名称</Label>
            <Input value={form.name} onChange={(event) => setForm((prev) => ({ ...prev, name: event.target.value }))} />
          </div>
          <div className="space-y-2">
            <Label>行业</Label>
            <Input value={form.industry} onChange={(event) => setForm((prev) => ({ ...prev, industry: event.target.value }))} />
          </div>
          <div className="space-y-2">
            <Label>公司规模</Label>
            <Input value={form.size} onChange={(event) => setForm((prev) => ({ ...prev, size: event.target.value }))} />
          </div>
          <div className="space-y-2">
            <Label>官网</Label>
            <Input value={form.website} onChange={(event) => setForm((prev) => ({ ...prev, website: event.target.value }))} placeholder="https://example.com" />
          </div>
          <div className="space-y-2 md:col-span-2">
            <Label>地址</Label>
            <Input value={form.address} onChange={(event) => setForm((prev) => ({ ...prev, address: event.target.value }))} />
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
