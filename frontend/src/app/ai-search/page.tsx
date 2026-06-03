"use client";

import Link from "next/link";
import { useState } from "react";

import { PageHeader } from "@/components/common";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, Input } from "@/components/ui";
import { api, type AISearchAddToCRMResponse, type AISearchExternalCompany, type AISearchResponse } from "@/lib/api";
import { extractErrorMessage } from "@/lib/utils";

const exampleQueries = [
  "找 AI SaaS 行业、销售负责人关注增长和自动化的企业",
  "找制造业、1000 人以上、适合做销售数字化改造的企业",
  "找出海企业、CRM 协同需求强、适合优先触达的目标客户",
];

export default function AISearchPage() {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AISearchResponse | null>(null);
  const [importingKey, setImportingKey] = useState<string | null>(null);
  const [importFeedback, setImportFeedback] = useState<{
    tone: "success" | "danger";
    message: string;
    data?: AISearchAddToCRMResponse;
  } | null>(null);

  function getCompanyKey(company: AISearchExternalCompany) {
    return company.website || company.name;
  }

  async function handleSearch(nextQuery?: string) {
    const resolvedQuery = (nextQuery ?? query).trim();
    if (!resolvedQuery) return;
    if (nextQuery) setQuery(resolvedQuery);

    setLoading(true);
    setError(null);
    setImportFeedback(null);
    try {
      const response = await api.searchAI({
        query: resolvedQuery,
        crm_limit: 5,
        knowledge_limit: 5,
        external_limit: 6,
      });
      setResult(response.data);
    } catch (searchError) {
      setError(extractErrorMessage(searchError));
    } finally {
      setLoading(false);
    }
  }

  async function handleAddToCRM(company: AISearchExternalCompany) {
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
        lead_name: company.name,
      });
      setImportFeedback({
        tone: "success",
        message: response.data.message,
        data: response.data,
      });
      await handleSearch(result?.query ?? query);
    } catch (importError) {
      setImportFeedback({
        tone: "danger",
        message: extractErrorMessage(importError),
      });
    } finally {
      setImportingKey(null);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="统一 AI 搜索中心"
        description="一个输入框同时搜索模拟全网企业、内部 CRM 数据和知识库内容。当前默认使用模拟模式，后续可直接切换到你的真实企业搜索 API。"
      />

      {error ? <Alert tone="danger">{error}</Alert> : null}
      {importFeedback ? (
        <Alert tone={importFeedback.tone}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <span>{importFeedback.message}</span>
            {importFeedback.data ? (
              <Link href={importFeedback.data.detail_path || `/leads/${importFeedback.data.lead_id}`}>
                <Button size="sm" variant="secondary">
                  查看线索详情
                </Button>
              </Link>
            ) : null}
          </div>
        </Alert>
      ) : null}

      <Card className="overflow-hidden border-sky-100 bg-gradient-to-br from-white via-sky-50 to-cyan-50">
        <CardHeader>
          <div className="flex flex-wrap items-center gap-3">
            <CardTitle className="text-base">搜索输入</CardTitle>
            <Badge tone="info">模拟模式</Badge>
            <Badge>全网企业 + CRM + 知识库</Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 xl:grid-cols-[1.4fr_auto]">
            <Input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="例如：找 AI SaaS 行业、销售负责人关注增长和自动化的企业"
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
            </CardContent>
          </Card>

          <div className="grid gap-6 xl:grid-cols-[1.15fr_0.85fr]">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">模拟全网企业搜索结果</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {result.external_companies.length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-8 text-sm text-slate-500">当前没有生成外部企业候选。</div>
                ) : (
                  result.external_companies.map((company) => {
                    const companyKey = getCompanyKey(company);
                    const isImporting = importingKey === companyKey;

                    return (
                    <div key={`${company.name}-${company.website}`} className="rounded-2xl border border-slate-100 bg-slate-50 p-4">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                          <div className="font-semibold text-slate-900">{company.name}</div>
                          <div className="mt-1 text-xs text-slate-500">
                            {company.location || "未知地区"} · {company.industry || "未知行业"} · {company.company_size || "未知规模"}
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
                        官网：{company.website || "暂未识别"} · 来源：{company.source_label}
                      </div>
                      <div className="mt-4 flex flex-wrap gap-3">
                        <Button
                          size="sm"
                          onClick={() => void handleAddToCRM(company)}
                          disabled={isImporting || loading}
                        >
                          {isImporting ? "加入中..." : "一键加入 CRM"}
                        </Button>
                        <Link href="/companies">
                          <Button size="sm" variant="ghost">
                            查看公司管理
                          </Button>
                        </Link>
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
                    <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-8 text-sm text-slate-500">当前 CRM 中没有匹配到线索。</div>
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
                    <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-8 text-sm text-slate-500">当前知识库没有命中内容。</div>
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
              输入目标客户画像、行业或需求场景后，系统会同时模拟搜索全网企业，并结合内部 CRM 与知识库返回结果。
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
