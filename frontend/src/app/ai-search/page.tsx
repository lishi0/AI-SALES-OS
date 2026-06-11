"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { PageHeader } from "@/components/common";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, Checkbox, Dialog, Input, Label } from "@/components/ui";
import {
  api,
  type AISearchAddToCRMResponse,
  type AISearchExternalCompany,
  type AISearchResponse,
  type AISearchVerificationResponse
} from "@/lib/api";
import { normalizeText } from "@/lib/utils";
import { extractErrorMessage } from "@/lib/utils";

const exampleQueries = [
  "找拉美标签印刷客户，优先看饮料、医药和食品标签订单里有设备升级需求的企业",
  "找中东打印设备代理商，优先看有安装售后能力和备件补货信号的渠道客户",
  "找欧洲包装印刷厂，优先看彩盒、瓦楞和奢侈品包装里有打样或短版需求的企业",
];

type ImportFormState = {
  lead_name: string;
  owner_name: string;
  contact_name: string;
  contact_email: string;
  contact_phone: string;
  contact_position: string;
};

type BatchImportFormState = {
  lead_name_prefix: string;
  owner_name: string;
  contact_position: string;
};

export default function AISearchPage() {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AISearchResponse | null>(null);
  const [importingKey, setImportingKey] = useState<string | null>(null);
  const [verifyingKey, setVerifyingKey] = useState<string | null>(null);
  const [verificationResults, setVerificationResults] = useState<Record<string, AISearchVerificationResponse>>({});
  const [importFeedback, setImportFeedback] = useState<{
    tone: "success" | "danger";
    message: string;
    data?: AISearchAddToCRMResponse;
  } | null>(null);
  const [selectedCompanyKeys, setSelectedCompanyKeys] = useState<string[]>([]);
  const [selectedCompany, setSelectedCompany] = useState<AISearchExternalCompany | null>(null);
  const [batchImporting, setBatchImporting] = useState(false);
  const [importForm, setImportForm] = useState<ImportFormState>({
    lead_name: "",
    owner_name: "",
    contact_name: "",
    contact_email: "",
    contact_phone: "",
    contact_position: "采购负责人"
  });
  const [batchImportForm, setBatchImportForm] = useState<BatchImportFormState>({
    lead_name_prefix: "",
    owner_name: "",
    contact_position: "采购负责人"
  });

  function getCompanyKey(company: AISearchExternalCompany) {
    return company.website || company.name;
  }

  function buildHighlightHref(kind: "leads" | "companies" | "contacts", data: AISearchAddToCRMResponse) {
    if (kind === "leads") {
      return `/leads?source=ai-search-import&highlightLead=${data.lead_id}`;
    }
    if (kind === "companies") {
      return `/companies?source=ai-search-import&highlightCompany=${data.company_id}`;
    }
    return `/contacts?source=ai-search-import&highlightContact=${data.contact_id ?? ""}`;
  }

  function resetImportForm(company: AISearchExternalCompany) {
    setImportForm({
      lead_name: company.name,
      owner_name: "",
      contact_name: `${company.name} 采购负责人`,
      contact_email: "",
      contact_phone: "",
      contact_position: "采购负责人"
    });
  }

  function openImportDialog(company: AISearchExternalCompany) {
    setSelectedCompany(company);
    resetImportForm(company);
    setImportFeedback(null);
    setError(null);
  }

  async function handleSearch(nextQuery?: string, options?: { preserveFeedback?: boolean }) {
    const resolvedQuery = (nextQuery ?? query).trim();
    if (!resolvedQuery) return;
    if (nextQuery) setQuery(resolvedQuery);

    setLoading(true);
    setError(null);
    if (!options?.preserveFeedback) {
      setImportFeedback(null);
    }
    try {
      const response = await api.searchAI({
        query: resolvedQuery,
        crm_limit: 5,
        knowledge_limit: 5,
        external_limit: 6,
      });
      setResult(response.data);
      setVerificationResults({});
    } catch (searchError) {
      setError(extractErrorMessage(searchError));
    } finally {
      setLoading(false);
    }
  }

  async function handleVerifyCompany(company: AISearchExternalCompany) {
    const companyKey = getCompanyKey(company);
    setVerifyingKey(companyKey);
    setError(null);
    try {
      const response = await api.verifyAISearchCompany({
        company,
        query: result?.query ?? query
      });
      setVerificationResults((prev) => ({
        ...prev,
        [companyKey]: response.data
      }));
    } catch (verifyError) {
      setError(extractErrorMessage(verifyError));
    } finally {
      setVerifyingKey(null);
    }
  }

  async function handleAddToCRM() {
    if (!selectedCompany) return;
    const company = selectedCompany;
    const companyKey = getCompanyKey(company);
    setImportingKey(companyKey);
    setImportFeedback(null);
    setError(null);
    try {
      const response = await api.addAISearchResultToCRM({
        name: company.name,
        website: company.website,
        location: company.location,
        industry: company.industry,
        company_size: company.company_size,
        summary: company.summary,
        why_matched: company.why_matched,
        signals: company.signals,
        source_label: company.source_label,
        source_url: company.source_url,
        verified_at: company.verified_at,
        social_links: company.social_links,
        lead_name: importForm.lead_name,
        owner_name: importForm.owner_name,
        contact_name: importForm.contact_name,
        contact_email: importForm.contact_email,
        contact_phone: importForm.contact_phone,
        contact_position: importForm.contact_position
      });
      setImportFeedback({
        tone: "success",
        message: response.data.message,
        data: response.data,
      });
      setSelectedCompany(null);
      await handleSearch(result?.query ?? query, { preserveFeedback: true });
    } catch (importError) {
      setImportFeedback({
        tone: "danger",
        message: extractErrorMessage(importError),
      });
    } finally {
      setImportingKey(null);
    }
  }

  async function handleQuickImport(
    company: AISearchExternalCompany,
    mode: "dealer" | "sample"
  ) {
    setImportingKey(getCompanyKey(company));
    setImportFeedback(null);
    setError(null);
    try {
      const response = await api.addAISearchResultToCRM({
        name: company.name,
        website: company.website,
        location: company.location,
        industry: company.industry,
        company_size: company.company_size,
        summary: company.summary,
        why_matched: company.why_matched,
        signals: company.signals,
        source_label: company.source_label,
        source_url: company.source_url,
        verified_at: company.verified_at,
        social_links: company.social_links,
        lead_name: mode === "dealer" ? `渠道合作 ${company.name}` : `重点打样 ${company.name}`,
        owner_name: "",
        contact_name: `${company.name} 采购负责人`,
        contact_email: "",
        contact_phone: "",
        contact_position: mode === "dealer" ? "渠道负责人" : "采购负责人",
        customer_type_override: mode === "dealer" ? "代理商/经销商" : "",
        sample_required_override: mode === "sample" ? true : null,
        follow_stage_override: mode === "dealer" ? "渠道洽谈" : "打样跟进",
        purchase_cycle_override: mode === "sample" ? "打样后评估" : ""
      });
      setImportFeedback({
        tone: "success",
        message: mode === "dealer" ? `已按代理商/经销商模式导入：${response.data.message}` : `已按重点打样客户模式导入：${response.data.message}`,
        data: response.data
      });
      await handleSearch(result?.query ?? query, { preserveFeedback: true });
    } catch (importError) {
      setImportFeedback({
        tone: "danger",
        message: extractErrorMessage(importError)
      });
    } finally {
      setImportingKey(null);
    }
  }

  useEffect(() => {
    const externalKeys = new Set((result?.external_companies ?? []).map((company) => getCompanyKey(company)));
    setSelectedCompanyKeys((prev) => prev.filter((key) => externalKeys.has(key)));
  }, [result]);

  const selectedCompanies = useMemo(() => {
    const companies = result?.external_companies ?? [];
    const selectedSet = new Set(selectedCompanyKeys);
    return companies.filter((company) => selectedSet.has(getCompanyKey(company)));
  }, [result, selectedCompanyKeys]);

  const allExternalChecked =
    (result?.external_companies.length ?? 0) > 0 &&
    (result?.external_companies ?? []).every((company) => selectedCompanyKeys.includes(getCompanyKey(company)));

  function toggleCompanySelection(company: AISearchExternalCompany, checked: boolean) {
    const companyKey = getCompanyKey(company);
    setSelectedCompanyKeys((prev) => {
      if (checked) {
        return prev.includes(companyKey) ? prev : [...prev, companyKey];
      }
      return prev.filter((key) => key !== companyKey);
    });
  }

  async function handleBatchAddToCRM() {
    if (selectedCompanies.length === 0) return;
    setBatchImporting(true);
    setImportFeedback(null);
    setError(null);
    try {
      const prefix = normalizeText(batchImportForm.lead_name_prefix);
      const ownerName = normalizeText(batchImportForm.owner_name);
      const contactPosition = normalizeText(batchImportForm.contact_position) || "采购负责人";
      const response = await api.batchAddAISearchResultsToCRM({
        items: selectedCompanies.map((company) => ({
          name: company.name,
          website: company.website,
          location: company.location,
          industry: company.industry,
          company_size: company.company_size,
          summary: company.summary,
          why_matched: company.why_matched,
          signals: company.signals,
          source_label: company.source_label,
          source_url: company.source_url,
          verified_at: company.verified_at,
          social_links: company.social_links,
          lead_name: prefix ? `${prefix} ${company.name}` : company.name,
          owner_name: ownerName,
          contact_name: `${company.name} 采购负责人`,
          contact_email: "",
          contact_phone: "",
          contact_position: contactPosition
        }))
      });
      setImportFeedback({
        tone: response.data.failure_count > 0 ? "danger" : "success",
        message: `批量加入 CRM 完成：成功 ${response.data.success_count} 家，失败 ${response.data.failure_count} 家。`
      });
      setSelectedCompanyKeys([]);
      await handleSearch(result?.query ?? query, { preserveFeedback: true });
    } catch (batchError) {
      setImportFeedback({
        tone: "danger",
        message: extractErrorMessage(batchError)
      });
    } finally {
      setBatchImporting(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="统一 AI 搜索中心"
        description="一个输入框同时搜索公开线索库、内部 CRM 和知识库。当前优先面向打印机与耗材出海场景，使用低成本混合模式：公开 CSV/JSON 线索库 + 行业规则评分 + 系统样本补全。"
      />

      {error ? <Alert tone="danger">{error}</Alert> : null}
      {importFeedback ? (
        <Alert tone={importFeedback.tone}>
          <div className="space-y-3">
            <div>{importFeedback.message}</div>
            {importFeedback.data ? (
              <div className="flex flex-wrap gap-2">
                <Link href={importFeedback.data.detail_path || `/leads/${importFeedback.data.lead_id}`}>
                  <Button size="sm" variant="secondary">
                    查看线索详情
                  </Button>
                </Link>
                <Link href={buildHighlightHref("leads", importFeedback.data)}>
                  <Button size="sm" variant="outline">
                    在线索列表高亮
                  </Button>
                </Link>
                <Link href={buildHighlightHref("companies", importFeedback.data)}>
                  <Button size="sm" variant="outline">
                    在公司列表高亮
                  </Button>
                </Link>
                {importFeedback.data.contact_id ? (
                  <Link href={buildHighlightHref("contacts", importFeedback.data)}>
                    <Button size="sm" variant="outline">
                      在联系人列表高亮
                    </Button>
                  </Link>
                ) : null}
              </div>
            ) : null}
          </div>
        </Alert>
      ) : null}

      <Card className="overflow-hidden border-sky-100 bg-gradient-to-br from-white via-sky-50 to-cyan-50">
        <CardHeader>
          <div className="flex flex-wrap items-center gap-3">
            <CardTitle className="text-base">搜索输入</CardTitle>
            <Badge tone="info">低成本混合模式</Badge>
            <Badge>公开线索库 + CRM + 产品知识库</Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 xl:grid-cols-[1.4fr_auto]">
            <Input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="例如：找中东广告喷绘代理商，优先看有安装售后、备件补货和大幅面设备需求的客户"
            />
            <Button onClick={() => void handleSearch()} disabled={!query.trim() || loading}>
              {loading ? "搜索中..." : "开始统一搜索"}
            </Button>
          </div>
          <div className="flex flex-wrap gap-2">
            {exampleQueries.map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => void handleSearch(item)}
                className="rounded-full border border-sky-200 bg-white px-3 py-2 text-xs text-slate-700 transition hover:border-sky-300 hover:bg-sky-50"
              >
                {item}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {result ? (
        <>
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <Card>
              <CardContent className="py-6">
                <div className="text-sm text-slate-500">搜索模式</div>
                <div className="mt-2 text-2xl font-semibold text-slate-950">{result.mode}</div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="py-6">
                <div className="text-sm text-slate-500">全网企业候选</div>
                <div className="mt-2 text-2xl font-semibold text-slate-950">{result.external_companies.length}</div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="py-6">
                <div className="text-sm text-slate-500">CRM 命中</div>
                <div className="mt-2 text-2xl font-semibold text-slate-950">{result.crm_results.length}</div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="py-6">
                <div className="text-sm text-slate-500">知识库命中</div>
                <div className="mt-2 text-2xl font-semibold text-slate-950">{result.knowledge_results.length}</div>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">统一搜索总结</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 text-sm text-slate-700">
              <div className="rounded-2xl border border-slate-100 bg-slate-50 p-4 leading-6">{result.summary}</div>
              <div className="grid gap-3 md:grid-cols-3">
                <div className="rounded-2xl border border-slate-100 bg-white p-4">
                  <div className="font-medium text-slate-900">全网企业</div>
                  <div className="mt-2 text-slate-600">{result.external_summary}</div>
                </div>
                <div className="rounded-2xl border border-slate-100 bg-white p-4">
                  <div className="font-medium text-slate-900">内部 CRM</div>
                  <div className="mt-2 text-slate-600">{result.crm_summary}</div>
                </div>
                <div className="rounded-2xl border border-slate-100 bg-white p-4">
                  <div className="font-medium text-slate-900">知识库</div>
                  <div className="mt-2 text-slate-600">{result.knowledge_summary}</div>
                </div>
              </div>
              <div className="rounded-2xl border border-sky-100 bg-sky-50 p-4 text-xs leading-6 text-sky-900">
                推荐做法：把拉美标签厂名单、中东代理商目录、欧洲包装展会参展商、海关买家名录导出成 `CSV/JSON` 放到 `backend/data/external_search/`，系统会优先用这些公开线索做排序，再用行业样本补全缺口。
              </div>
            </CardContent>
          </Card>

          <div className="grid gap-6 xl:grid-cols-[1.15fr_0.85fr]">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">公开线索库 + 行业样本搜索结果</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {result.external_companies.length > 0 ? (
                  <div className="rounded-2xl border border-sky-100 bg-sky-50 p-4">
                    <div className="flex flex-wrap items-center gap-3 text-sm">
                      <span className="font-medium text-sky-900">已选 {selectedCompanyKeys.length} 家企业</span>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() =>
                          setSelectedCompanyKeys(
                            allExternalChecked ? [] : result.external_companies.map((company) => getCompanyKey(company))
                          )
                        }
                      >
                        {allExternalChecked ? "取消全选" : "全选外部企业"}
                      </Button>
                      <Button size="sm" variant="ghost" onClick={() => setSelectedCompanyKeys([])} disabled={selectedCompanyKeys.length === 0}>
                        清空选择
                      </Button>
                    </div>
                    <div className="mt-4 grid gap-3 md:grid-cols-3">
                      <div className="space-y-2">
                        <Label>线索名前缀</Label>
                        <Input
                          value={batchImportForm.lead_name_prefix}
                          onChange={(event) => setBatchImportForm((prev) => ({ ...prev, lead_name_prefix: event.target.value }))}
                          placeholder="例如：包装客户 / 代理合作"
                        />
                      </div>
                      <div className="space-y-2">
                        <Label>统一负责人</Label>
                        <Input
                          value={batchImportForm.owner_name}
                          onChange={(event) => setBatchImportForm((prev) => ({ ...prev, owner_name: event.target.value }))}
                          placeholder="例如：海外渠道负责人"
                        />
                      </div>
                      <div className="space-y-2">
                        <Label>联系人职位</Label>
                        <Input
                          value={batchImportForm.contact_position}
                          onChange={(event) => setBatchImportForm((prev) => ({ ...prev, contact_position: event.target.value }))}
                          placeholder="默认自动生成采购负责人"
                        />
                      </div>
                    </div>
                    <div className="mt-4 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-600">
                      <span>批量导入会自动生成联系人姓名，格式为“公司名 + 采购负责人”。</span>
                      <Button onClick={() => void handleBatchAddToCRM()} disabled={selectedCompanyKeys.length === 0 || batchImporting || loading}>
                        {batchImporting ? "批量加入中..." : "批量加入 CRM"}
                      </Button>
                    </div>
                  </div>
                ) : null}
                {result.external_companies.length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-8 text-sm text-slate-500">当前没有生成外部客户候选，可尝试改成拉美标签厂、中东代理商、欧洲包装厂、广告喷绘或打样需求等关键词。</div>
                ) : (
                  result.external_companies.map((company) => {
                    const companyKey = getCompanyKey(company);
                    const isImporting = importingKey === companyKey;
                    const isVerifying = verifyingKey === companyKey;
                    const verification = verificationResults[companyKey];

                    return (
                    <div key={`${company.name}-${company.website}`} className="rounded-2xl border border-slate-100 bg-slate-50 p-4">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="flex items-start gap-3">
                          <Checkbox
                            checked={selectedCompanyKeys.includes(companyKey)}
                            onChange={(event) => toggleCompanySelection(company, event.target.checked)}
                            aria-label={`选择企业 ${company.name}`}
                          />
                          <div>
                            <div className="font-semibold text-slate-900">{company.name}</div>
                            <div className="mt-1 text-xs text-slate-500">
                              {company.location || "未知地区"} · {company.industry || "未知行业"} · {company.company_size || "未知规模"}
                            </div>
                          </div>
                        </div>
                        <Badge tone="info">{company.confidence} 分</Badge>
                      </div>
                      <p className="mt-3 text-sm leading-6 text-slate-700">{company.summary}</p>
                      <div className="mt-3 flex flex-wrap gap-2">
                        {company.signals.map((signal) => (
                          <Badge key={signal}>{signal}</Badge>
                        ))}
                      </div>
                      <div className="mt-3 text-xs text-slate-500">匹配原因：{company.why_matched.join("；")}</div>
                      <div className="mt-3 text-xs text-sky-700">
                        官网：
                        {company.website ? (
                          <a
                            href={company.website}
                            target="_blank"
                            rel="noreferrer"
                            className="font-medium underline decoration-sky-300 underline-offset-4 hover:text-sky-900"
                          >
                            {company.website}
                          </a>
                        ) : (
                          "暂未识别"
                        )}
                        {" · "}来源：{company.source_label}
                        {company.verified_at ? ` · 核验：${company.verified_at}` : ""}
                      </div>
                      {Object.keys(company.social_links ?? {}).length > 0 ? (
                        <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                          <span>社媒：</span>
                          {Object.entries(company.social_links).map(([platform, url]) => (
                            <a
                              key={`${platform}-${url}`}
                              href={url}
                              target="_blank"
                              rel="noreferrer"
                              className="rounded-full border border-sky-200 bg-sky-50 px-2 py-1 font-medium text-sky-700 hover:border-sky-300 hover:bg-sky-100"
                            >
                              {platform}
                            </a>
                          ))}
                        </div>
                      ) : null}
                      {company.source_url ? (
                        <a
                          href={company.source_url}
                          target="_blank"
                          rel="noreferrer"
                          className="mt-2 block text-xs font-medium text-sky-700 underline decoration-sky-300 underline-offset-4 hover:text-sky-900"
                        >
                          查看公开来源
                        </a>
                      ) : null}
                      {verification ? (
                        <div className="mt-3 rounded-xl border border-emerald-100 bg-emerald-50 p-3 text-xs leading-5 text-emerald-950">
                          <div className="flex flex-wrap items-center gap-2">
                            <Badge tone={verification.status === "verified" ? "success" : verification.status === "rejected" ? "danger" : "warning"}>
                              AI 背调 {verification.verification_score} 分
                            </Badge>
                            <Badge>{verification.used_ai ? "LLM 复核" : "规则复核"}</Badge>
                            <span>{verification.summary}</span>
                          </div>
                          {verification.evidence.length > 0 ? (
                            <div className="mt-2 text-emerald-900">证据：{verification.evidence.slice(0, 4).join("；")}</div>
                          ) : null}
                          {verification.risks.length > 0 ? (
                            <div className="mt-2 text-amber-800">风险：{verification.risks.slice(0, 3).join("；")}</div>
                          ) : null}
                          <div className="mt-2 font-medium">{verification.recommended_action}</div>
                        </div>
                      ) : null}
                      <div className="mt-4 flex flex-wrap gap-3">
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => void handleVerifyCompany(company)}
                          disabled={isVerifying || isImporting || loading}
                        >
                          {isVerifying ? "背调中..." : "AI 背调"}
                        </Button>
                        <Button
                          size="sm"
                          onClick={() => openImportDialog(company)}
                          disabled={isImporting || loading}
                        >
                          {isImporting ? "加入中..." : "加入 CRM"}
                        </Button>
                        <Link href="/companies">
                          <Button size="sm" variant="ghost">
                            查看公司管理
                          </Button>
                        </Link>
                        <Button size="sm" variant="outline" onClick={() => void handleQuickImport(company, "dealer")} disabled={isImporting || loading}>
                          标记代理商
                        </Button>
                        <Button size="sm" variant="secondary" onClick={() => void handleQuickImport(company, "sample")} disabled={isImporting || loading}>
                          标记重点打样
                        </Button>
                      </div>
                    </div>
                    );
                  })
                )}
              </CardContent>
            </Card>

            <div className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">内部 CRM 命中</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {result.crm_results.length === 0 ? (
                    <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-8 text-sm text-slate-500">当前 CRM 中没有匹配到印刷设备或耗材相关线索。</div>
                  ) : (
                    result.crm_results.map((item) => (
                      <div key={item.lead_id} className="rounded-2xl border border-slate-100 bg-slate-50 p-4">
                        <div className="flex items-start justify-between gap-3">
                          <div>
                            <div className="font-semibold text-slate-900">{item.lead_name}</div>
                            <div className="mt-1 text-xs text-slate-500">{item.company_name || "未关联公司"} · {item.contact_name || "未关联联系人"}</div>
                          </div>
                          <Badge tone="success">{item.match_score} 分</Badge>
                        </div>
                        <div className="mt-3 text-sm text-slate-600">{item.need_analysis_summary || "暂无需求分析摘要"}</div>
                        <div className="mt-3 text-xs text-slate-500">匹配原因：{item.match_reasons.join("；")}</div>
                        <div className="mt-4">
                          <Link href={`/leads/${item.lead_id}`}>
                            <Button variant="secondary">查看线索详情</Button>
                          </Link>
                        </div>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-base">知识库命中</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {result.knowledge_results.length === 0 ? (
                    <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-8 text-sm text-slate-500">当前知识库没有命中产品手册、应用案例或行业资料。</div>
                  ) : (
                    result.knowledge_results.map((item) => (
                      <div key={item.id} className="rounded-2xl border border-slate-100 bg-slate-50 p-4">
                        <div className="flex flex-wrap gap-2">
                          <Badge tone="info">综合 {item.score.toFixed(3)}</Badge>
                          <Badge>语义 {item.semantic_score.toFixed(3)}</Badge>
                          <Badge>关键词 {item.keyword_score.toFixed(3)}</Badge>
                        </div>
                        <div className="mt-3 text-xs text-slate-500">{item.file_name || item.document_id || "未命名文档"}</div>
                        <p className="mt-2 text-sm leading-6 text-slate-700">{item.text}</p>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            </div>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">推荐动作</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-3 xl:grid-cols-3">
              {result.recommended_actions.map((action) => (
                <Link key={`${action.action_type}-${action.title}`} href={action.target_path || "/ai-search"}>
                  <div className="rounded-2xl border border-slate-100 bg-slate-50 p-4 transition hover:border-sky-200 hover:bg-sky-50/60">
                    <div className="font-semibold text-slate-900">{action.title}</div>
                    <div className="mt-2 text-sm leading-6 text-slate-600">{action.description}</div>
                    <div className="mt-3 text-xs uppercase tracking-[0.2em] text-sky-700">{action.action_type}</div>
                  </div>
                </Link>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Provider 状态</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-3 md:grid-cols-3">
              {Object.entries(result.provider_status).map(([key, value]) => (
                <div key={key} className="rounded-2xl border border-slate-100 bg-slate-50 p-4">
                  <div className="text-xs uppercase tracking-[0.2em] text-slate-500">{key}</div>
                  <div className="mt-2 font-semibold text-slate-900">{value}</div>
                </div>
              ))}
            </CardContent>
          </Card>
        </>
      ) : (
        <Card>
          <CardContent className="py-12 text-center">
            <div className="text-lg font-semibold text-slate-900">准备开始搜索</div>
            <div className="mt-2 text-sm text-slate-500">
              输入目标客户画像、区域、设备需求或应用场景后，系统会同时搜索公开线索库中的全球印刷企业，并结合内部 CRM 与知识库返回结果。
            </div>
          </CardContent>
        </Card>
      )}

      <Dialog
        open={Boolean(selectedCompany)}
        onClose={() => setSelectedCompany(null)}
        title={selectedCompany ? `导入 ${selectedCompany.name}` : "加入 CRM"}
        description="系统会自动创建或复用公司、联系人和线索。你可以在导入前自定义线索名称、负责人以及采购/设备联系人信息。"
      >
        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-2">
            <Label>线索名称</Label>
            <Input
              value={importForm.lead_name}
              onChange={(event) => setImportForm((prev) => ({ ...prev, lead_name: event.target.value }))}
              placeholder="例如：包装线设备升级项目"
            />
          </div>
          <div className="space-y-2">
            <Label>负责人</Label>
            <Input
              value={importForm.owner_name}
              onChange={(event) => setImportForm((prev) => ({ ...prev, owner_name: event.target.value }))}
              placeholder="例如：海外销售负责人"
            />
          </div>
          <div className="space-y-2">
            <Label>联系人姓名</Label>
            <Input
              value={importForm.contact_name}
              onChange={(event) => setImportForm((prev) => ({ ...prev, contact_name: event.target.value }))}
              placeholder="默认自动生成采购负责人"
            />
          </div>
          <div className="space-y-2">
            <Label>联系人职位</Label>
            <Input
              value={importForm.contact_position}
              onChange={(event) => setImportForm((prev) => ({ ...prev, contact_position: event.target.value }))}
              placeholder="例如：采购经理 / 设备经理"
            />
          </div>
          <div className="space-y-2">
            <Label>联系人邮箱</Label>
            <Input
              value={importForm.contact_email}
              onChange={(event) => setImportForm((prev) => ({ ...prev, contact_email: event.target.value }))}
              placeholder="可选"
            />
          </div>
          <div className="space-y-2">
            <Label>联系人手机号</Label>
            <Input
              value={importForm.contact_phone}
              onChange={(event) => setImportForm((prev) => ({ ...prev, contact_phone: event.target.value }))}
              placeholder="可选"
            />
          </div>
        </div>
        <div className="mt-6 rounded-2xl border border-slate-100 bg-slate-50 p-4 text-sm text-slate-600">
          公司会按官网或名称去重，联系人会按公司内的邮箱、电话或姓名复用，线索会按公司 + 设备需求名称或来源复用。
        </div>
        <div className="mt-6 flex justify-end gap-3">
          <Button variant="outline" onClick={() => setSelectedCompany(null)}>
            取消
          </Button>
          <Button onClick={() => void handleAddToCRM()} disabled={!importForm.lead_name.trim() || importingKey !== null}>
            {importingKey ? "加入中..." : "确认加入 CRM"}
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
