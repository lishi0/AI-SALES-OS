"use client";

import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { EmptyState, PageHeader } from "@/components/common";
import { Alert, Button, Card, CardContent, Checkbox, Dialog, Input, Label, Select, Table, TableBody, TableCell, TableHead, TableHeaderCell, TableInner, TableRow } from "@/components/ui";
import { api, type BatchOperationResponse, type Company, type Contact } from "@/lib/api";
import { extractErrorMessage, formatDate, toNumberOrNull } from "@/lib/utils";

type ContactFormState = {
  name: string;
  email: string;
  phone: string;
  position: string;
  decision_role: string;
  responsibility_area: string;
  preferred_language: string;
  company_id: string;
};

const defaultForm: ContactFormState = {
  name: "",
  email: "",
  phone: "",
  position: "",
  decision_role: "",
  responsibility_area: "",
  preferred_language: "中文",
  company_id: ""
};

function buildBatchSummary(action: string, result: BatchOperationResponse) {
  const failedItems = result.items.filter((item) => !item.success).slice(0, 2);
  const suffix =
    failedItems.length > 0
      ? ` 失败示例：${failedItems.map((item) => `${item.item_id}（${item.message || "执行失败"}）`).join("；")}`
      : "";
  return `${action}完成：成功 ${result.success_count} 条，失败 ${result.failure_count} 条。${suffix}`.trim();
}

export default function ContactsPage() {
  const searchParams = useSearchParams();
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [search, setSearch] = useState("");
  const [decisionRoleFilter, setDecisionRoleFilter] = useState("all");
  const [responsibilityFilter, setResponsibilityFilter] = useState("all");
  const [languageFilter, setLanguageFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Contact | null>(null);
  const [form, setForm] = useState<ContactFormState>(defaultForm);
  const [selectedContactIds, setSelectedContactIds] = useState<number[]>([]);
  const [batchDeleting, setBatchDeleting] = useState(false);
  const [batchCompanySaving, setBatchCompanySaving] = useState(false);
  const [batchCompanyId, setBatchCompanyId] = useState("");
  const highlightedContactId = Number(searchParams.get("highlightContact") ?? 0);
  const importedFromAISearch = searchParams.get("source") === "ai-search-import";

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

  useEffect(() => {
    setSelectedContactIds((prev) => prev.filter((id) => contacts.some((contact) => contact.id === id)));
  }, [contacts]);

  useEffect(() => {
    setBatchCompanyId((prev) => prev || (companies[0] ? String(companies[0].id) : ""));
  }, [companies]);

  const companyMap = useMemo(() => new Map(companies.map((item) => [item.id, item])), [companies]);
  const decisionRoleOptions = useMemo(() => Array.from(new Set(contacts.map((item) => item.decision_role).filter(Boolean))), [contacts]);
  const responsibilityOptions = useMemo(() => Array.from(new Set(contacts.map((item) => item.responsibility_area).filter(Boolean))), [contacts]);
  const languageOptions = useMemo(() => Array.from(new Set(contacts.map((item) => item.preferred_language).filter(Boolean))), [contacts]);
  const filtered = useMemo(() => {
    const keyword = search.trim().toLowerCase();
    return contacts.filter((item) => {
      const matchesKeyword =
        !keyword ||
        [item.name, item.email, item.phone, item.position, item.decision_role, item.responsibility_area, item.preferred_language]
          .join(" ")
          .toLowerCase()
          .includes(keyword);
      const matchesDecisionRole = decisionRoleFilter === "all" || item.decision_role === decisionRoleFilter;
      const matchesResponsibility = responsibilityFilter === "all" || item.responsibility_area === responsibilityFilter;
      const matchesLanguage = languageFilter === "all" || item.preferred_language === languageFilter;
      return matchesKeyword && matchesDecisionRole && matchesResponsibility && matchesLanguage;
    });
  }, [contacts, decisionRoleFilter, languageFilter, responsibilityFilter, search]);
  const allFilteredChecked = filtered.length > 0 && filtered.every((contact) => selectedContactIds.includes(contact.id));

  async function handleSubmit() {
    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const payload = {
        name: form.name,
        email: form.email,
        phone: form.phone,
        position: form.position,
        decision_role: form.decision_role,
        responsibility_area: form.responsibility_area,
        preferred_language: form.preferred_language,
        company_id: toNumberOrNull(form.company_id)
      };
      if (editing) {
        await api.updateContact(editing.id, payload);
        setSuccess(`已更新联系人「${form.name}」。`);
      } else {
        await api.createContact(payload);
        setSuccess(`已创建联系人「${form.name}」。`);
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
    setError(null);
    setSuccess(null);
    try {
      await api.deleteContact(id);
      setSuccess("联系人已删除。");
      await loadData();
    } catch (deleteError) {
      setError(extractErrorMessage(deleteError));
    } finally {
      setSaving(false);
    }
  }

  function toggleContactSelection(contactId: number, checked: boolean) {
    setSelectedContactIds((prev) => {
      if (checked) {
        return prev.includes(contactId) ? prev : [...prev, contactId];
      }
      return prev.filter((id) => id !== contactId);
    });
  }

  async function handleBatchDelete() {
    if (selectedContactIds.length === 0) return;
    setBatchDeleting(true);
    setError(null);
    setSuccess(null);
    try {
      const response = await api.batchDeleteContacts({ contact_ids: selectedContactIds });
      setSuccess(buildBatchSummary("批量删除联系人", response.data));
      setSelectedContactIds([]);
      await loadData();
    } catch (batchError) {
      setError(extractErrorMessage(batchError));
    } finally {
      setBatchDeleting(false);
    }
  }

  async function handleBatchSetCompany(companyId: number | null) {
    if (selectedContactIds.length === 0) return;
    setBatchCompanySaving(true);
    setError(null);
    setSuccess(null);
    try {
      const response = await api.batchSetContactsCompany({ contact_ids: selectedContactIds, company_id: companyId });
      setSuccess(buildBatchSummary(companyId ? "批量设置所属公司" : "批量取消公司关联", response.data));
      setSelectedContactIds([]);
      await loadData();
    } catch (batchError) {
      setError(extractErrorMessage(batchError));
    } finally {
      setBatchCompanySaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="联系人管理"
        description="维护采购、设备、生产和渠道负责人信息，包括决策角色、负责领域与语言偏好。"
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
      {success ? <Alert tone="success">{success}</Alert> : null}
      {importedFromAISearch && highlightedContactId ? (
        <Alert tone="success">已定位并高亮 AI 搜索中心刚导入的联系人记录。</Alert>
      ) : null}

      <Card>
        <CardContent className="grid gap-3 py-6 md:grid-cols-2 xl:grid-cols-4">
          <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="搜索联系人姓名、邮箱、职位、决策角色或负责领域" />
          <Select value={decisionRoleFilter} onChange={(event) => setDecisionRoleFilter(event.target.value)}>
            <option value="all">全部决策角色</option>
            {decisionRoleOptions.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </Select>
          <Select value={responsibilityFilter} onChange={(event) => setResponsibilityFilter(event.target.value)}>
            <option value="all">全部负责领域</option>
            {responsibilityOptions.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </Select>
          <Select value={languageFilter} onChange={(event) => setLanguageFilter(event.target.value)}>
            <option value="all">全部语言</option>
            {languageOptions.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </Select>
        </CardContent>
      </Card>

      {!loading && filtered.length > 0 ? (
        <Card>
          <CardContent className="grid gap-3 py-5 xl:grid-cols-[auto_auto_auto_0.9fr_auto_auto]">
            <div className="flex items-center text-sm font-medium text-slate-900">已选 {selectedContactIds.length} 个联系人</div>
            <Button
              size="sm"
              variant="outline"
              onClick={() => setSelectedContactIds(allFilteredChecked ? [] : filtered.map((contact) => contact.id))}
            >
              {allFilteredChecked ? "取消全选" : "全选筛选结果"}
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setSelectedContactIds([])} disabled={selectedContactIds.length === 0}>
              清空选择
            </Button>
            <Select value={batchCompanyId} onChange={(event) => setBatchCompanyId(event.target.value)} disabled={companies.length === 0}>
              <option value="">{companies.length === 0 ? "暂无公司可选" : "选择要关联的公司"}</option>
              {companies.map((company) => (
                <option key={company.id} value={company.id}>
                  {company.name}
                </option>
              ))}
            </Select>
            <Button
              size="sm"
              onClick={() => void handleBatchSetCompany(batchCompanyId ? Number(batchCompanyId) : null)}
              disabled={selectedContactIds.length === 0 || batchCompanySaving || batchDeleting}
            >
              {batchCompanySaving ? "处理中..." : batchCompanyId ? "批量设置公司" : "批量取消关联"}
            </Button>
            <Button
              size="sm"
              variant="destructive"
              onClick={() => void handleBatchDelete()}
              disabled={selectedContactIds.length === 0 || batchDeleting || batchCompanySaving}
            >
              {batchDeleting ? "删除中..." : "批量删除"}
            </Button>
          </CardContent>
        </Card>
      ) : null}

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
                <TableHeaderCell className="w-12">
                  <Checkbox
                    checked={allFilteredChecked}
                    onChange={(event) => setSelectedContactIds(event.target.checked ? filtered.map((contact) => contact.id) : [])}
                    aria-label="全选联系人"
                  />
                </TableHeaderCell>
                <TableHeaderCell>联系人</TableHeaderCell>
                <TableHeaderCell>联系方式</TableHeaderCell>
                <TableHeaderCell>职位 / 公司</TableHeaderCell>
                <TableHeaderCell>角色画像</TableHeaderCell>
                <TableHeaderCell>更新时间</TableHeaderCell>
                <TableHeaderCell className="text-right">操作</TableHeaderCell>
              </tr>
            </TableHead>
            <TableBody>
              {filtered.map((contact) => (
                <TableRow key={contact.id} className={highlightedContactId === contact.id ? "bg-amber-50 ring-1 ring-amber-200" : ""}>
                  <TableCell>
                    <Checkbox
                      checked={selectedContactIds.includes(contact.id)}
                      onChange={(event) => toggleContactSelection(contact.id, event.target.checked)}
                      aria-label={`选择联系人 ${contact.name}`}
                    />
                  </TableCell>
                  <TableCell className="font-medium text-slate-900">
                    {contact.name}
                    {highlightedContactId === contact.id ? <span className="ml-2 inline-flex rounded-full bg-amber-100 px-2 py-0.5 text-xs text-amber-700">刚导入</span> : null}
                  </TableCell>
                  <TableCell>
                    <div>{contact.email || "-"}</div>
                    <div className="mt-1 text-xs text-slate-500">{contact.phone || "-"}</div>
                  </TableCell>
                  <TableCell>
                    <div>{contact.position || "-"}</div>
                    <div className="mt-1 text-xs text-slate-500">{contact.company_id ? companyMap.get(contact.company_id)?.name ?? `#${contact.company_id}` : "未关联公司"}</div>
                  </TableCell>
                  <TableCell>
                    <div>{contact.decision_role || "未设置决策角色"}</div>
                    <div className="mt-1 text-xs text-slate-500">{contact.responsibility_area || "未设置负责领域"}</div>
                    <div className="mt-1 text-xs text-slate-500">{contact.preferred_language || "未设置语言"}</div>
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
                            decision_role: contact.decision_role,
                            responsibility_area: contact.responsibility_area,
                            preferred_language: contact.preferred_language,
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
          <div className="space-y-2">
            <Label>决策角色</Label>
            <Input value={form.decision_role} onChange={(event) => setForm((prev) => ({ ...prev, decision_role: event.target.value }))} placeholder="例如：决策人 / 影响者 / 使用者" />
          </div>
          <div className="space-y-2">
            <Label>负责领域</Label>
            <Input value={form.responsibility_area} onChange={(event) => setForm((prev) => ({ ...prev, responsibility_area: event.target.value }))} placeholder="例如：采购 / 设备 / 生产 / 渠道" />
          </div>
          <div className="space-y-2 md:col-span-2">
            <Label>偏好语言</Label>
            <Select value={form.preferred_language} onChange={(event) => setForm((prev) => ({ ...prev, preferred_language: event.target.value }))}>
              <option value="中文">中文</option>
              <option value="英文">英文</option>
              <option value="西班牙语">西班牙语</option>
              <option value="葡萄牙语">葡萄牙语</option>
            </Select>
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
