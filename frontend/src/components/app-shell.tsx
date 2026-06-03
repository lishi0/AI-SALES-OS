"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useMemo, useState } from "react";

import { navItems } from "@/lib/navigation";
import { cn } from "@/lib/utils";

import { Button } from "@/components/ui";

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  const current = useMemo(
    () => navItems.find((item) => (item.href === "/" ? pathname === "/" : pathname.startsWith(item.href))),
    [pathname]
  );

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top_left,_rgba(59,130,246,0.18),_transparent_32%),linear-gradient(180deg,_#f8fbff_0%,_#eef4ff_46%,_#f8fafc_100%)] text-slate-900">
      <div className="mx-auto flex min-h-screen w-full max-w-[1600px]">
        <aside className="hidden w-72 border-r border-white/70 bg-slate-950 text-slate-100 shadow-2xl shadow-slate-900/10 lg:flex lg:flex-col">
          <div className="border-b border-white/10 px-6 py-6">
            <div className="text-xs uppercase tracking-[0.35em] text-sky-300">AI Sales OS</div>
            <div className="mt-3 text-2xl font-semibold">智能销售中台</div>
            <p className="mt-2 text-sm leading-6 text-slate-400">覆盖线索、商机、知识库与 Agent 的统一工作台。</p>
          </div>
          <nav className="flex-1 space-y-2 px-4 py-6">
            {navItems.map((item) => {
              const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "block rounded-2xl border px-4 py-3 transition-all",
                    active
                      ? "border-sky-400/40 bg-sky-400/10 text-white shadow-lg shadow-sky-500/10"
                      : "border-transparent bg-white/5 text-slate-300 hover:border-white/10 hover:bg-white/10 hover:text-white"
                  )}
                >
                  <div className="text-sm font-semibold">{item.title}</div>
                  <div className="mt-1 text-xs text-slate-400">{item.description}</div>
                </Link>
              );
            })}
          </nav>
        </aside>

        <div className="flex min-h-screen flex-1 flex-col">
          <header className="sticky top-0 z-20 border-b border-slate-200/70 bg-white/80 backdrop-blur-xl">
            <div className="flex items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-8">
              <div className="flex items-center gap-3">
                <Button variant="outline" className="lg:hidden" onClick={() => setMobileOpen(true)}>
                  菜单
                </Button>
                <div>
                  <p className="text-xs uppercase tracking-[0.28em] text-slate-500">控制台</p>
                  <h1 className="text-lg font-semibold text-slate-900">{current?.title ?? "AI-SALES-OS"}</h1>
                </div>
              </div>
              <div className="rounded-full border border-sky-200 bg-sky-50 px-4 py-2 text-xs font-medium text-sky-700">
                前后端联通中
              </div>
            </div>
          </header>

          <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8">{children}</main>
        </div>
      </div>

      {mobileOpen ? (
        <div className="fixed inset-0 z-40 bg-slate-950/50 backdrop-blur-sm lg:hidden" onClick={() => setMobileOpen(false)}>
          <div className="h-full w-80 border-r border-white/10 bg-slate-950 p-4 text-slate-100 shadow-2xl" onClick={(event) => event.stopPropagation()}>
            <div className="mb-4 flex items-center justify-between">
              <div>
                <div className="text-xs uppercase tracking-[0.35em] text-sky-300">AI Sales OS</div>
                <div className="mt-2 text-xl font-semibold">导航</div>
              </div>
              <Button variant="ghost" className="text-slate-100 hover:bg-white/10" onClick={() => setMobileOpen(false)}>
                关闭
              </Button>
            </div>
            <div className="space-y-2">
              {navItems.map((item) => {
                const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className={cn(
                      "block rounded-2xl border px-4 py-3 transition-all",
                      active
                        ? "border-sky-400/40 bg-sky-400/10 text-white"
                        : "border-transparent bg-white/5 text-slate-300 hover:bg-white/10"
                    )}
                  >
                    <div className="text-sm font-semibold">{item.title}</div>
                    <div className="mt-1 text-xs text-slate-400">{item.description}</div>
                  </Link>
                );
              })}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
