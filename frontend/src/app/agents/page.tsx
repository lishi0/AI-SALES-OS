"use client";

import { useEffect, useState } from "react";

import { EmptyState, PageHeader } from "@/components/common";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, Dialog, Input, Label, Table, TableBody, TableCell, TableHead, TableHeaderCell, TableInner, TableRow, Textarea } from "@/components/ui";
import { api, type AgentResult } from "@/lib/api";
import { extractErrorMessage, safeJsonParse } from "@/lib/utils";

const samplePayloads: Record<string, string> = {
  echo: JSON.stringify({ user_id: "demo-user", params: { message: "hello agent" } }, null, 2),
  lead_scoring: JSON.stringify(
    {
      lead: {
        name: "上海星图科技",
        source: "官网咨询",
        industry: "SaaS",
        company_size: "200-500",
        position: "销售总监"
      }
    },
    null,
    2
  ),
  need_analysis: JSON.stringify(
    {
      conversation: [
        { role: "customer", content: "我们希望缩短销售漏斗周期，同时提升高质量线索识别效率。" },
        { role: "sales", content: "预算和决策周期大概是什么情况？" },
        { role: "customer", content: "预算在 20 万左右，希望两个月内完成选型。" }
      ]
    },
    null,
    2
  ),
  email_agent: JSON.stringify(
    {
      lead: {
        name: "上海星图科技",
        email: "demo@example.com",
        source: "官网咨询"
      },
      analysis: {
        summary: "客户关注销售效率提升，希望尽快完成方案选型。"
      }
    },
    null,
    2
  ),
  research_agent: JSON.stringify({ company_name: "上海星图科技" }, null, 2)
};

export default function AgentsPage() {
  const [agents, setAgents] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedAgent, setSelectedAgent] = useState<string | null>(null);
  const [payload, setPayload] = useState("{}");
  const [result, setResult] = useState<AgentResult | null>(null);

  useEffect(() => {
    let active = true;
    api
      .getAgents()
      .then((response) => {
        if (!active) return;
        setAgents(response.data);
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

  async function handleRunAgent() {
    if (!selectedAgent) return;
    const parsed = safeJsonParse(payload);
    if (!parsed) {
      setError("请输入合法的 JSON 请求体");
      return;
    }

    setRunning(true);
    setError(null);
    try {
      const response = await api.runAgent(selectedAgent, parsed);
      setResult(response.data);
    } catch (runError) {
      setError(extractErrorMessage(runError));
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader title="Agent 管理" description="查看系统已注册的 Agent，并支持手动传入请求体执行。" />

      {error ? <Alert tone="danger">{error}</Alert> : null}

      <div className="grid gap-6 xl:grid-cols-[0.95fr_1.05fr]">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">已注册 Agent</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="space-y-3">
                {Array.from({ length: 5 }).map((_, index) => (
                  <div key={index} className="h-14 animate-pulse rounded-2xl bg-slate-200/70" />
                ))}
              </div>
            ) : agents.length === 0 ? (
              <EmptyState title="暂无 Agent" description="后端启动后未注册任何 Agent，请先检查服务状态。" />
            ) : (
              <div className="space-y-3">
                {agents.map((agent) => (
                  <button
                    key={agent}
                    type="button"
                    onClick={() => {
                      setSelectedAgent(agent);
                      setPayload(samplePayloads[agent] ?? "{}");
                      setResult(null);
                    }}
                    className={`w-full rounded-2xl border px-4 py-4 text-left transition ${
                      selectedAgent === agent
                        ? "border-sky-300 bg-sky-50"
                        : "border-slate-200 bg-white hover:border-sky-200 hover:bg-sky-50/50"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-3">
                      <div className="font-medium text-slate-900">{agent}</div>
                      <Badge tone={selectedAgent === agent ? "info" : "default"}>{selectedAgent === agent ? "已选中" : "可执行"}</Badge>
                    </div>
                    <div className="mt-1 text-sm text-slate-500">点击后可使用预设示例请求体执行该 Agent。</div>
                  </button>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">手动运行</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>当前 Agent</Label>
              <Input value={selectedAgent ?? ""} readOnly placeholder="请选择左侧 Agent" />
            </div>
            <div className="space-y-2">
              <Label>请求体 JSON</Label>
              <Textarea className="min-h-[260px] font-mono text-xs" value={payload} onChange={(event) => setPayload(event.target.value)} placeholder="{ }" />
            </div>
            <div className="flex justify-end">
              <Button onClick={() => void handleRunAgent()} disabled={!selectedAgent || running}>
                {running ? "运行中..." : "执行 Agent"}
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">执行结果</CardTitle>
        </CardHeader>
        <CardContent>
          {!result ? (
            <div className="rounded-2xl border border-dashed border-slate-200 px-4 py-8 text-sm text-slate-500">
              选择 Agent 并执行后，结果会显示在这里。
            </div>
          ) : (
            <pre className="overflow-x-auto rounded-2xl bg-slate-950 p-4 text-xs leading-6 text-slate-100">{JSON.stringify(result, null, 2)}</pre>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
