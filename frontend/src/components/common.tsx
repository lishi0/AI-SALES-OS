"use client";

import { cn } from "@/lib/utils";

import { Button, Card, CardContent, CardHeader, CardTitle } from "@/components/ui";

export function PageHeader({
  title,
  description,
  action
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
      <div>
        <div className="text-xs uppercase tracking-[0.28em] text-sky-600">Sales Workspace</div>
        <h2 className="mt-2 text-3xl font-semibold tracking-tight text-slate-950">{title}</h2>
        <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-500">{description}</p>
      </div>
      {action ? <div className="shrink-0">{action}</div> : null}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <Card className="border-dashed">
      <CardContent className="flex flex-col items-center justify-center gap-3 py-16 text-center">
        <div className="rounded-full bg-sky-50 px-4 py-2 text-xs font-semibold uppercase tracking-[0.28em] text-sky-700">
          Empty
        </div>
        <h3 className="text-xl font-semibold text-slate-900">{title}</h3>
        <p className="max-w-md text-sm leading-6 text-slate-500">{description}</p>
        {action}
      </CardContent>
    </Card>
  );
}

export function PaginationControls({
  page,
  totalPages,
  onChange,
  total
}: {
  page: number;
  totalPages: number;
  total: number;
  onChange: (page: number) => void;
}) {
  return (
    <div className="mt-5 flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
      <div className="text-sm text-slate-500">共 {total} 条记录，当前第 {page} / {totalPages} 页</div>
      <div className="flex items-center gap-2">
        <Button variant="outline" onClick={() => onChange(page - 1)} disabled={page <= 1}>
          上一页
        </Button>
        <Button variant="outline" onClick={() => onChange(page + 1)} disabled={page >= totalPages}>
          下一页
        </Button>
      </div>
    </div>
  );
}

export function StatCard({
  title,
  value,
  hint,
  accent = "sky"
}: {
  title: string;
  value: string;
  hint: string;
  accent?: "sky" | "emerald" | "violet" | "amber";
}) {
  const accentClass =
    accent === "emerald"
      ? "from-emerald-500/10 to-emerald-100"
      : accent === "violet"
        ? "from-violet-500/10 to-violet-100"
        : accent === "amber"
          ? "from-amber-500/10 to-amber-100"
          : "from-sky-500/10 to-sky-100";

  return (
    <Card className={cn("overflow-hidden", `bg-gradient-to-br ${accentClass}`)}>
      <CardHeader className="pb-3">
        <div className="text-sm font-medium text-slate-500">{title}</div>
        <CardTitle className="text-3xl">{value}</CardTitle>
      </CardHeader>
      <CardContent className="text-sm text-slate-600">{hint}</CardContent>
    </Card>
  );
}

export function SimpleBarChart({
  title,
  data
}: {
  title: string;
  data: Array<{ label: string; value: number }>;
}) {
  const max = Math.max(1, ...data.map((item) => item.value));

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{title}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {data.length === 0 ? (
          <div className="text-sm text-slate-500">暂无数据</div>
        ) : (
          data.map((item) => (
            <div key={item.label} className="space-y-2">
              <div className="flex items-center justify-between text-sm text-slate-600">
                <span>{item.label}</span>
                <span>{item.value}</span>
              </div>
              <div className="h-3 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-sky-500 to-cyan-400"
                  style={{ width: `${(item.value / max) * 100}%` }}
                />
              </div>
            </div>
          ))
        )}
      </CardContent>
    </Card>
  );
}

export function LoadingCards({ count = 4 }: { count?: number }) {
  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
      {Array.from({ length: count }).map((_, index) => (
        <Card key={index} className="overflow-hidden">
          <CardContent className="space-y-3 py-6">
            <div className="h-4 w-24 animate-pulse rounded bg-slate-200/70" />
            <div className="h-8 w-36 animate-pulse rounded bg-slate-200/70" />
            <div className="h-3 w-full animate-pulse rounded bg-slate-200/70" />
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
