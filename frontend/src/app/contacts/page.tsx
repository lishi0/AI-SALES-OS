"use client";

import { useEffect, useMemo, useState } from "react";

import { EmptyState, PageHeader } from "@/components/common";
import { Alert, Button, Card, CardContent, Dialog, Input, Label, Select, Table, TableBody, TableCell, TableHead, TableHeaderCell, TableInner, TableRow } from "@/components/ui";
import { api, type Company, type Contact } from "@/lib/api";
import { extractErrorMessage, formatDate, toNumberOrNull } from "@/lib/utils";

type ContactFormState = {
  name: string;
  email: string;
  phone: string;
  position: string;
  company_id: string;
};

const defaultForm: ContactFormState = {
  name: "",
  email: "",
  phone: "",
  position: "",
  company_id: ""
};

export default function ContactsPage() {
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Contact | null>(null);
  const [form, setForm] = useState<ContactFormState>(defaultForm);

  async function loadData() {
    setLoading(true);
    setError(null);
    try {
      const [contactRes, companyRes] = await Promise.all([api.getContacts(), api.getCompanies()]);
      setContacts(contactRes.data);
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

  const companyMap = useMemo(() => new Map(companies.map((item) => [item.id, item])), [companies]);
  const filtered = useMemo(() => {
    const keyword = search.trim().toLowerCase();
    if (!keyword) return contacts;
    return contacts.filter((item) => [item.name, item.email, item.phone, item.position].join(" ").toLowerCase().includes(keyword));
  }, [contacts, search]);

  async function handleSubmit() {
    setSaving(true);
    try {
      const payload = {
        name: form.name,
        email: form.email,
        phone: form.phone,
        position: form.position,
        company_id: toNumberOrNull(form.company_id)
      };
      if (editing) {
        await api.updateContact(editing.id, payload);
      } else {
        await api.createContact(payload);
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
      await api.deleteContact(id);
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
        title="联系人管理"
        description="维护联系人姓名、职位、联系方式和所属公司。"
        action={
          <Button
            onClick={() => {
              setEditing(null);
              setForm(defaultForm);
              setFormOpen(true);
            }}
          >
            新建联系人
          </Button>
        }
      />

      {error ? <Alert tone="danger">{error}</Alert> : null}

      <Card>
        <CardContent className="py-6">
          <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="搜索联系人姓名、邮箱、电话或职位" />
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
        <EmptyState title="暂无联系人数据" description="创建联系人后，可以在线索中直接关联。" />
      ) : (
        <Table>
          <TableInner>
            <TableHead>
              <tr>
                <TableHeaderCell>联系人</TableHeaderCell>
                <TableHeaderCell>联系方式</TableHeaderCell>
                <TableHeaderCell>职位 / 公司</TableHeaderCell>
                <TableHeaderCell>更新时间</TableHeaderCell>
                <TableHeaderCell className="text-right">操作</TableHeaderCell>
              </tr>
            </TableHead>
            <TableBody>
              {filtered.map((contact) => (
                <TableRow key={contact.id}>
                  <TableCell className="font-medium text-slate-900">{contact.name}</TableCell>
                  <TableCell>
                    <div>{contact.email || "-"}</div>
                    <div className="mt-1 text-xs text-slate-500">{contact.phone || "-"}</div>
                  </TableCell>
                  <TableCell>
                    <div>{contact.position || "-"}</div>
                    <div className="mt-1 text-xs text-slate-500">{contact.company_id ? companyMap.get(contact.company_id)?.name ?? `#${contact.company_id}` : "未关联公司"}</div>
                  </TableCell>
                  <TableCell>{formatDate(contact.updated_at)}</TableCell>
                  <TableCell>
                    <div className="flex justify-end gap-2">
                      <Button
                        variant="outline"
                        onClick={() => {
                          setEditing(contact);
                          setForm({
                            name: contact.name,
                            email: contact.email,
                            phone: contact.phone,
                            position: contact.position,
                            company_id: contact.company_id ? String(contact.company_id) : ""
                          });
                          setFormOpen(true);
                        }}
                      >
                        编辑
                      </Button>
                      <Button variant="destructive" onClick={() => void handleDelete(contact.id)} disabled={saving}>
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

      <Dialog open={formOpen} onClose={() => setFormOpen(false)} title={editing ? "编辑联系人" : "新建联系人"}>
        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-2">
            <Label>姓名</Label>
            <Input value={form.name} onChange={(event) => setForm((prev) => ({ ...prev, name: event.target.value }))} />
          </div>
          <div className="space-y-2">
            <Label>邮箱</Label>
            <Input value={form.email} onChange={(event) => setForm((prev) => ({ ...prev, email: event.target.value }))} />
          </div>
          <div className="space-y-2">
            <Label>电话</Label>
            <Input value={form.phone} onChange={(event) => setForm((prev) => ({ ...prev, phone: event.target.value }))} />
          </div>
          <div className="space-y-2">
            <Label>职位</Label>
            <Input value={form.position} onChange={(event) => setForm((prev) => ({ ...prev, position: event.target.value }))} />
          </div>
          <div className="space-y-2 md:col-span-2">
            <Label>所属公司</Label>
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
