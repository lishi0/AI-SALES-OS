"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

import { useAuth } from "@/components/auth-provider";
import { Alert, Badge, Button, Card, CardContent, CardDescription, CardHeader, CardTitle, Input, Label } from "@/components/ui";
import { api } from "@/lib/api";
import { extractErrorMessage, normalizeText } from "@/lib/utils";

type LoginFormState = {
  username: string;
  password: string;
};

const defaultLoginForm: LoginFormState = {
  username: "",
  password: ""
};

function LoginPageContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { session, isLoading, login } = useAuth();

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState<LoginFormState>(defaultLoginForm);

  const nextPath = searchParams.get("next") || "/";

  useEffect(() => {
    if (!isLoading && session) {
      router.replace(nextPath);
    }
  }, [isLoading, nextPath, router, session]);

  async function handleSubmit() {
    const username = normalizeText(form.username);
    const password = form.password;
    if (!username || !password) return;

    setSubmitting(true);
    setError(null);

    try {
      const response = await api.login({ username, password });
      const currentUser = response.data.user;

      login({
        userId: currentUser.id,
        username: currentUser.username,
        email: currentUser.email,
        fullName: currentUser.full_name || currentUser.username,
        role: currentUser.role,
        accessToken: response.data.access_token,
        loggedInAt: new Date().toISOString()
      });
      router.replace(nextPath);
    } catch (submitError) {
      setError(extractErrorMessage(submitError));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-7xl items-center px-4 py-10 sm:px-6 lg:px-8">
      <div className="grid w-full gap-6 lg:grid-cols-[1.05fr_0.95fr]">
        <Card className="overflow-hidden border-slate-900/5 bg-slate-950 text-slate-100 shadow-2xl shadow-slate-900/10">
          <CardHeader className="pb-4">
            <div className="text-xs uppercase tracking-[0.32em] text-sky-300">AI SALES OS</div>
            <CardTitle className="mt-3 text-3xl text-white">登录智能销售中台</CardTitle>
            <CardDescription className="max-w-xl text-slate-300">
              统一进入仪表盘、线索分配、知识库与管理员工作区。当前版本使用后端用户名密码登录和会话令牌鉴权。
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
              <div className="text-sm font-medium text-white">登录页</div>
              <div className="mt-2 text-sm leading-6 text-slate-300">支持用户名密码登录。管理员账号由部署环境的 `.env` 固定配置，系统启动时自动补齐。</div>
            </div>
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
              <div className="text-sm font-medium text-white">鉴权态</div>
              <div className="mt-2 text-sm leading-6 text-slate-300">未登录自动跳转，所有业务接口统一携带 Bearer Token。</div>
            </div>
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
              <div className="text-sm font-medium text-white">管理员用户页</div>
              <div className="mt-2 text-sm leading-6 text-slate-300">管理员可以创建用户、设置角色和启用状态，并为线索分配页面提供负责人名单。</div>
            </div>
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
              <div className="text-sm font-medium text-white">线索分配入口</div>
              <div className="mt-2 text-sm leading-6 text-slate-300">管理员登录后可进入专门的分配页，快速将高优先级线索分给具体用户。</div>
            </div>
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-2xl">登录</CardTitle>
              <CardDescription>请输入用户名和密码。登录成功后，系统会自动缓存会话令牌。</CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              {error ? <Alert tone="danger">{error}</Alert> : null}
              <div className="grid gap-4">
                <div className="space-y-2">
                  <Label>用户名</Label>
                  <Input
                    value={form.username}
                    onChange={(event) => setForm((prev) => ({ ...prev, username: event.target.value }))}
                    placeholder="请输入用户名"
                  />
                </div>
                <div className="space-y-2">
                  <Label>密码</Label>
                  <Input
                    type="password"
                    value={form.password}
                    onChange={(event) => setForm((prev) => ({ ...prev, password: event.target.value }))}
                    placeholder="请输入密码"
                  />
                </div>
              </div>
              <Button className="w-full" onClick={() => void handleSubmit()} disabled={submitting || !normalizeText(form.username) || !form.password}>
                {submitting ? "登录中..." : "进入系统"}
              </Button>
              <div className="flex flex-wrap gap-2 text-xs text-slate-500">
                <Badge tone="info">未登录自动跳转</Badge>
                <Badge tone="warning">管理员页仅管理员可见</Badge>
                <Badge>统一使用后端登录令牌</Badge>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto flex min-h-screen w-full max-w-7xl items-center justify-center px-4 py-10 sm:px-6 lg:px-8">
          <div className="rounded-2xl border border-slate-200 bg-white px-6 py-5 text-sm text-slate-500 shadow-sm">
            正在加载登录页...
          </div>
        </div>
      }
    >
      <LoginPageContent />
    </Suspense>
  );
}
