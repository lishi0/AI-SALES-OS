"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { useAuth } from "@/components/auth-provider";
import { navItems } from "@/lib/navigation";
import { getSessionRoleLabel } from "@/lib/labels";
import { cn } from "@/lib/utils";

import { Badge, Button } from "@/components/ui";

const adminOnlyPrefixes = ["/admin", "/lead-assignment"];

export function AppShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const { session, isLoading, isAuthenticated, isAdmin, logout } = useAuth();

  const isLoginPage = pathname === "/login";
  const requiresAdmin = adminOnlyPrefixes.some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`));

  useEffect(() => {
    if (isLoading || isLoginPage) return;
    if (!isAuthenticated) {
      router.replace(`/login?next=${encodeURIComponent(pathname || "/")}`);
      return;
    }
    if (requiresAdmin && !isAdmin) {
      router.replace("/");
    }
  }, [isAdmin, isAuthenticated, isLoading, isLoginPage, pathname, requiresAdmin, router]);

  const visibleNavItems = useMemo(
    () => navItems.filter((item) => !item.roles || (session ? item.roles.includes(session.role) : false)),
    [session]
  );

  const current = useMemo(
    () => visibleNavItems.find((item) => (item.href === "/" ? pathname === "/" : pathname.startsWith(item.href))),
    [pathname, visibleNavItems]
  );

  if (isLoginPage) {
    return (
      <div className="min-h-screen bg-[radial-gradient(circle_at_top_left,_rgba(59,130,246,0.18),_transparent_32%),linear-gradient(180deg,_#f8fbff_0%,_#eef4ff_46%,_#f8fafc_100%)] text-slate-900">
        {children}
      </div>
    );
  }

  if (isLoading || !isAuthenticated || !session || (requiresAdmin && !isAdmin)) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[radial-gradient(circle_at_top_left,_rgba(59,130,246,0.18),_transparent_32%),linear-gradient(180deg,_#f8fbff_0%,_#eef4ff_46%,_#f8fafc_100%)] px-6 text-slate-900">
        <div className="w-full max-w-md rounded-3xl border border-white/70 bg-white/85 p-8 text-center shadow-xl shadow-slate-200/40">
          <div className="text-sm font-medium text-sky-700">正在校验登录态</div>
          <div className="mt-3 text-sm leading-6 text-slate-500">系统会根据当前会话自动跳转到可访问页面。</div>
        </div>
      </div>
    );
  }

  function handleLogout() {
    logout();
    router.replace("/login");
  }

  const currentSession = session;

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top_left,_rgba(59,130,246,0.18),_transparent_32%),linear-gradient(180deg,_#f8fbff_0%,_#eef4ff_46%,_#f8fafc_100%)] text-slate-900">
      <div className="mx-auto flex min-h-screen w-full max-w-[1600px]">
        <aside className="hidden w-72 border-r border-white/70 bg-slate-950 text-slate-100 shadow-2xl shadow-slate-900/10 lg:flex lg:flex-col">
          <div className="border-b border-white/10 px-6 py-6">
            <div className="text-xs uppercase tracking-[0.35em] text-sky-300">AI SALES OS</div>
            <div className="mt-3 text-2xl font-semibold">智能销售中台</div>
            <p className="mt-2 text-sm leading-6 text-slate-400">覆盖登录鉴权、线索管理、知识库与 Agent 的统一工作台。</p>
          </div>
          <nav className="flex-1 space-y-2 px-4 py-6">
            {visibleNavItems.map((item) => {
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
              <div className="flex items-center gap-3">
                <div className="hidden items-center gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-2 text-right sm:flex">
                  <div>
                    <div className="text-sm font-medium text-slate-900">{currentSession.fullName}</div>
                    <div className="text-xs text-slate-500">{currentSession.email}</div>
                  </div>
                  <Badge tone={currentSession.role === "admin" ? "warning" : "info"}>{getSessionRoleLabel(currentSession.role)}</Badge>
                </div>
                <div className="rounded-full border border-sky-200 bg-sky-50 px-4 py-2 text-xs font-medium text-sky-700">
                  鉴权已生效
                </div>
                <Button variant="outline" onClick={handleLogout}>
                  退出登录
                </Button>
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
                <div className="text-xs uppercase tracking-[0.35em] text-sky-300">AI SALES OS</div>
                <div className="mt-2 text-xl font-semibold">导航</div>
              </div>
              <Button variant="ghost" className="text-slate-100 hover:bg-white/10" onClick={() => setMobileOpen(false)}>
                关闭
              </Button>
            </div>
            <div className="mb-4 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm">
              <div className="font-medium text-white">{currentSession.fullName}</div>
              <div className="mt-1 text-xs text-slate-400">{currentSession.email}</div>
              <div className="mt-2">
                <Badge tone={currentSession.role === "admin" ? "warning" : "info"}>{getSessionRoleLabel(currentSession.role)}</Badge>
              </div>
            </div>
            <div className="space-y-2">
              {visibleNavItems.map((item) => {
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
            <div className="mt-4">
              <Button variant="outline" className="w-full border-white/10 bg-white/5 text-white hover:bg-white/10" onClick={handleLogout}>
                退出登录
              </Button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
