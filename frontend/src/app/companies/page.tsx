"use client";

import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { EmptyState, PageHeader } from "@/components/common";
import { Alert, Badge, Button, Card, CardContent, Checkbox, Dialog, Input, Label, Select, Table, TableBody, TableCell, TableHead, TableHeaderCell, TableInner, TableRow } from "@/components/ui";
import { api, type BatchOperationResponse, type Company } from "@/lib/api";
import { extractErrorMessage, formatDate } from "@/lib/utils";

type CompanyFormState = {
  name: string;
  industry: string;
  size: string;
  customer_type: string;
  application_scenario: string;
  target_market: string;
  equipment_interest: string;
  consumables_interest: string;
  website: string;
  address: string;
};

const defaultForm: CompanyFormState = {
  name: "",
  industry: "",
  size: "",
  customer_type: "",
  application_scenario: "",
  target_market: "",
  equipment_interest: "",
  consumables_interest: "",
  website: "",
  address: ""
};

function buildBatchSummary(action: string, result: BatchOperationResponse) {
  const failedItems = result.items.filter((item) => !item.success).slice(0, 2);
  const suffix =
    failedItems.length > 0
      ? ` 失败示例：${failedItems.map((item) => `${item.item_id}（${item.message || "执行失败"}）`).join("；")}`
      : "";
  return `${action}完成：成功 ${result.success_count} 条，失败 ${result.failure_count} 条。${suffix}`.trim();
}

function getCompanyPublicProfile(company: Company) {
  return company.research_result?.public_profile ?? {};
}

function getCompanySocialLinks(company: Company) {
  return getCompanyPublicProfile(company).social_links ?? {};
}

export default function CompaniesPage() {
  const searchParams = useSearchParams();
  const [companies, setCompanies] = useState<Company[]>([]);
  const [search, setSearch] = useState("");
  const [customerTypeFilter, setCustomerTypeFilter] = useState("all");
  const [scenarioFilter, setScenarioFilter] = useState("all");
  const [marketFilter, setMarketFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Company | null>(null);
  const [form, setForm] = useState<CompanyFormState>(defaultForm);
  const [selectedCompanyIds, setSelectedCompanyIds] = useState<number[]>([]);
  const [batchDeleting, setBatchDeleting] = useState(false);
  const highlightedCompanyId = Number(searchParams.get("highlightCompany") ?? 0);
  const importedFromAISearch = searchParams.get("source") === "ai-search-import";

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

  useEffect(() => {
    setSelectedCompanyIds((prev) => prev.filter((id) => companies.some((company) => company.id === id)));
  }, [companies]);

  const customerTypeOptions = useMemo(() => Array.from(new Set(companies.map((item) => item.customer_type).filter(Boolean))), [companies]);
  const scenarioOptions = useMemo(() => Array.from(new Set(companies.map((item) => item.application_scenario).filter(Boolean))), [companies]);
  const marketOptions = useMemo(() => Array.from(new Set(companies.map((item) => item.target_market).filter(Boolean))), [companies]);

  const filtered = useMemo(() => {
    const keyword = search.trim().toLowerCase();
    return companies.filter((item) => {
      const matchesKeyword =
        !keyword ||
        [
          item.name,
          item.industry,
          item.size,
          item.customer_type,
          item.application_scenario,
          item.target_market,
          item.equipment_interest,
          item.consumables_interest,
          item.website,
          item.address
        ]
          .join(" ")
          .toLowerCase()
          .includes(keyword);
      const matchesCustomerType = customerTypeFilter === "all" || item.customer_type === customerTypeFilter;
      const matchesScenario = scenarioFilter === "all" || item.application_scenario === scenarioFilter;
      const matchesMarket = marketFilter === "all" || item.target_market === marketFilter;
      return matchesKeyword && matchesCustomerType && matchesScenario && matchesMarket;
    });
  }, [companies, customerTypeFilter, marketFilter, scenarioFilter, search]);

  const allFilteredChecked = filtered.length > 0 && filtered.every((company) => selectedCompanyIds.includes(company.id));

  async function handleSubmit() {
    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      if (editing) {
        await api.updateCompany(editing.id, form);
        setSuccess(`已更新公司「${form.name}」。`);
      } else {
        await api.createCompany(form);
        setSuccess(`已创建公司「${form.name}」。`);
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
    setError(null);
    setSuccess(null);
    try {
      await api.deleteCompany(id);
      setSuccess("公司已删除。");
      await loadCompanies();
    } catch (deleteError) {
      setError(extractErrorMessage(deleteError));
    } finally {
      setSaving(false);
    }
  }

  function toggleCompanySelection(companyId: number, checked: boolean) {
    setSelectedCompanyIds((prev) => {
      if (checked) {
        return prev.includes(companyId) ? prev : [...prev, companyId];
      }
      return prev.filter((id) => id !== companyId);
    });
  }

  async function handleBatchDelete() {
    if (selectedCompanyIds.length === 0) return;
    setBatchDeleting(true);
    setError(null);
    setSuccess(null);
    try {
      const response = await api.batchDeleteCompanies({ company_ids: selectedCompanyIds });
      setSuccess(buildBatchSummary("批量删除公司", response.data));
      setSelectedCompanyIds([]);
      await loadCompanies();
    } catch (batchError) {
      setError(extractErrorMessage(batchError));
    } finally {
      setBatchDeleting(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="公司管理"
        description="维护全球印刷客户、代理商和工厂档案，包括客户类型、应用场景、目标市场及设备/耗材兴趣。"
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
      {success ? <Alert tone="success">{success}</Alert> : null}
      {importedFromAISearch && highlightedCompanyId ? (
        <Alert tone="success">已定位并高亮 AI 搜索中心刚导入的公司记录。</Alert>
      ) : null}

      <Card>
        <CardContent className="grid gap-3 py-6 md:grid-cols-2 xl:grid-cols-4">
          <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="搜索公司名称、客户类型、应用场景、市场或设备/耗材兴趣" />
          <Select value={customerTypeFilter} onChange={(event) => setCustomerTypeFilter(event.target.value)}>
            <option value="all">全部客户类型</option>
            {customerTypeOptions.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </Select>
          <Select value={scenarioFilter} onChange={(event) => setScenarioFilter(event.target.value)}>
            <option value="all">全部应用场景</option>
            {scenarioOptions.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </Select>
          <Select value={marketFilter} onChange={(event) => setMarketFilter(event.target.value)}>
            <option value="all">全部目标市场</option>
            {marketOptions.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </Select>
        </CardContent>
      </Card>

      {!loading && filtered.length > 0 ? (
        <Card>
          <CardContent className="flex flex-wrap items-center gap-3 py-5 text-sm">
            <span className="font-medium text-slate-900">已选 {selectedCompanyIds.length} 家公司</span>
            <Button
              size="sm"
              variant="outline"
              onClick={() => setSelectedCompanyIds(allFilteredChecked ? [] : filtered.map((company) => company.id))}
            >
              {allFilteredChecked ? "取消全选" : "全选筛选结果"}
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setSelectedCompanyIds([])} disabled={selectedCompanyIds.length === 0}>
              清空选择
            </Button>
            <Button size="sm" variant="destructive" onClick={() => void handleBatchDelete()} disabled={selectedCompanyIds.length === 0 || batchDeleting}>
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
        <EmptyState title="暂无公司数据" description="你可以先创建公司，供联系人、线索和商机关联使用。" />
      ) : (
        <Table>
          <TableInner>
            <TableHead>
              <tr>
                <TableHeaderCell className="w-12">
                  <Checkbox
                    checked={allFilteredChecked}
                    onChange={(event) => setSelectedCompanyIds(event.target.checked ? filtered.map((company) => company.id) : [])}
                    aria-label="全选公司"
                  />
                </TableHeaderCell>
                <TableHeaderCell>公司名称</TableHeaderCell>
                <TableHeaderCell>行业 / 规模</TableHeaderCell>
                <TableHeaderCell>客户画像</TableHeaderCell>
                <TableHeaderCell>设备 / 耗材</TableHeaderCell>
                <TableHeaderCell>官网 / 地址</TableHeaderCell>
                <TableHeaderCell>企业调研摘要</TableHeaderCell>
                <TableHeaderCell>更新时间</TableHeaderCell>
                <TableHeaderCell className="text-right">操作</TableHeaderCell>
              </tr>
            </TableHead>
            <TableBody>
              {filtered.map((company) => (
                <TableRow key={company.id} className={highlightedCompanyId === company.id ? "bg-amber-50 ring-1 ring-amber-200" : ""}>
                  <TableCell>
                    <Checkbox
                      checked={selectedCompanyIds.includes(company.id)}
                      onChange={(event) => toggleCompanySelection(company.id, event.target.checked)}
                      aria-label={`选择公司 ${company.name}`}
                    />
                  </TableCell>
                  <TableCell>
                    <div className="font-medium text-slate-900">
                      {company.name}
                      {highlightedCompanyId === company.id ? <Badge className="ml-2" tone="warning">刚导入</Badge> : null}
                    </div>
                  </TableCell>
                  <TableCell>
                    <div>{company.industry || "未设置行业"}</div>
                    <div className="mt-1 text-xs text-slate-500">{company.size || "未设置规模"}</div>
                  </TableCell>
                  <TableCell>
                    <div>{company.customer_type || "未设置客户类型"}</div>
                    <div className="mt-1 text-xs text-slate-500">{company.application_scenario || "未设置应用场景"}</div>
                    <div className="mt-1 text-xs text-slate-500">{company.target_market || "未设置目标市场"}</div>
                  </TableCell>
                  <TableCell>
                    <div>{company.equipment_interest || "未设置设备兴趣"}</div>
                    <div className="mt-1 text-xs text-slate-500">{company.consumables_interest || "未设置耗材兴趣"}</div>
                  </TableCell>
                  <TableCell>
                    <div>
                      {company.website ? (
                        <a
                          href={company.website}
                          target="_blank"
                          rel="noreferrer"
                          className="font-medium text-sky-700 underline decoration-sky-300 underline-offset-4 hover:text-sky-900"
                        >
                          {company.website}
                        </a>
                      ) : (
                        "-"
                      )}
                    </div>
                    {getCompanyPublicProfile(company).source_url ? (
                      <a
                        href={getCompanyPublicProfile(company).source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-1 block text-xs font-medium text-sky-700 underline decoration-sky-300 underline-offset-4 hover:text-sky-900"
                      >
                        公开来源{getCompanyPublicProfile(company).verified_at ? ` · ${getCompanyPublicProfile(company).verified_at}` : ""}
                      </a>
                    ) : null}
                    {Object.keys(getCompanySocialLinks(company)).length > 0 ? (
                      <div className="mt-2 flex flex-wrap gap-1">
                        {Object.entries(getCompanySocialLinks(company)).map(([platform, url]) => (
                          <a
                            key={`${company.id}-${platform}`}
                            href={url}
                            target="_blank"
                            rel="noreferrer"
                            className="rounded-full border border-sky-200 bg-sky-50 px-2 py-0.5 text-xs font-medium text-sky-700 hover:border-sky-300 hover:bg-sky-100"
                          >
                            {platform}
                          </a>
                        ))}
                      </div>
                    ) : null}
                    <div className="mt-1 text-xs text-slate-500">{company.address || "-"}</div>
                  </TableCell>
                  <TableCell>
                    <div className="max-w-sm text-sm leading-6 text-slate-600">{company.research_summary || "系统会在创建公司后自动生成企业调研摘要。"}</div>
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
                            customer_type: company.customer_type,
                            application_scenario: company.application_scenario,
                            target_market: company.target_market,
                            equipment_interest: company.equipment_interest,
                            consumables_interest: company.consumables_interest,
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
            <Label>客户类型</Label>
            <Input value={form.customer_type} onChange={(event) => setForm((prev) => ({ ...prev, customer_type: event.target.value }))} placeholder="例如：包装印刷厂 / 代理商 / 标签厂" />
          </div>
          <div className="space-y-2">
            <Label>应用场景</Label>
            <Input value={form.application_scenario} onChange={(event) => setForm((prev) => ({ ...prev, application_scenario: event.target.value }))} placeholder="例如：彩盒包装 / 广告喷绘 / 标签印刷" />
          </div>
          <div className="space-y-2">
            <Label>目标市场</Label>
            <Input value={form.target_market} onChange={(event) => setForm((prev) => ({ ...prev, target_market: event.target.value }))} placeholder="例如：欧洲 / 东南亚 / 拉美" />
          </div>
          <div className="space-y-2">
            <Label>关注设备类型</Label>
            <Input value={form.equipment_interest} onChange={(event) => setForm((prev) => ({ ...prev, equipment_interest: event.target.value }))} placeholder="例如：UV 平板机 / 标签数码机" />
          </div>
          <div className="space-y-2">
            <Label>关注耗材类型</Label>
            <Input value={form.consumables_interest} onChange={(event) => setForm((prev) => ({ ...prev, consumables_interest: event.target.value }))} placeholder="例如：墨水 / 标签材料 / PVC 介质" />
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
