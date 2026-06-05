"use client";

import { useEffect, useMemo, useState } from "react";

import { useAuth } from "@/components/auth-provider";
import { EmptyState, PageHeader, StatCard } from "@/components/common";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, Checkbox, Dialog, Input, Label, Table, TableBody, TableCell, TableHead, TableHeaderCell, TableInner, TableRow } from "@/components/ui";
import { api, type Lead, type User } from "@/lib/api";
import { getSessionRoleLabel } from "@/lib/labels";
import { extractErrorMessage, formatDate, normalizeText } from "@/lib/utils";

type UserFormState = {
  username: string;
  fullName: string;
  email: string;
  password: string;
  role: "admin" | "user";
};

const defaultForm: UserFormState = {
  username: "",
  fullName: "",
  email: "",
  password: "",
  role: "user"
};

export default function AdminUsersPage() {
  const { session } = useAuth();

  const [users, setUsers] = useState<User[]>([]);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [deletingUserId, setDeletingUserId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [form, setForm] = useState<UserFormState>(defaultForm);
  const [deleteTarget, setDeleteTarget] = useState<User | null>(null);
  const [deleteConfirmText, setDeleteConfirmText] = useState("");
  const [deleteRiskConfirmed, setDeleteRiskConfirmed] = useState(false);
  const [deleteOwnershipConfirmed, setDeleteOwnershipConfirmed] = useState(false);
  const [selectedUserIds, setSelectedUserIds] = useState<string[]>([]);
  const [batchDeleting, setBatchDeleting] = useState(false);
  const [batchToggling, setBatchToggling] = useState(false);

  async function loadData() {
    setLoading(true);
    setError(null);
    try {
      const [userRes, leadRes] = await Promise.all([api.getUsers(), api.getLeads()]);
      setUsers(userRes.data);
      setLeads(leadRes.data);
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
    setSelectedUserIds((prev) => prev.filter((id) => users.some((user) => user.id === id)));
  }, [users]);

  const leadOwnerCounts = useMemo(() => {
    const counts = new Map<string, number>();
    for (const lead of leads) {
      const owner = normalizeText(lead.owner_name);
      if (!owner) continue;
      counts.set(owner, (counts.get(owner) ?? 0) + 1);
    }
    return counts;
  }, [leads]);

  const unassignedLeadCount = useMemo(() => leads.filter((lead) => !normalizeText(lead.owner_name)).length, [leads]);

  async function handleCreateUser() {
    const email = normalizeText(form.email).toLowerCase();
    const fullName = normalizeText(form.fullName);
    if (!email || !fullName) return;

    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      await api.createUser({
        username: normalizeText(form.username),
        email,
        full_name: fullName,
        password: form.password,
        role: form.role,
        is_active: true
      });
      setForm(defaultForm);
      setSuccess("已创建平台用户。新用户可直接使用用户名密码登录。");
      await loadData();
    } catch (createError) {
      setError(extractErrorMessage(createError));
    } finally {
      setSaving(false);
    }
  }

  function openDeleteDialog(user: User) {
    setDeleteTarget(user);
    setDeleteConfirmText("");
    setDeleteRiskConfirmed(false);
    setDeleteOwnershipConfirmed(false);
    setError(null);
    setSuccess(null);
  }

  function closeDeleteDialog() {
    if (deletingUserId) return;
    setDeleteTarget(null);
    setDeleteConfirmText("");
    setDeleteRiskConfirmed(false);
    setDeleteOwnershipConfirmed(false);
  }

  async function handleDeleteUser() {
    if (!deleteTarget) return;

    setDeletingUserId(deleteTarget.id);
    setError(null);
    setSuccess(null);
    try {
      await api.deleteUser(deleteTarget.id);
      setSuccess(`已删除用户：${deleteTarget.full_name || deleteTarget.username}`);
      closeDeleteDialog();
      await loadData();
    } catch (deleteError) {
      setError(extractErrorMessage(deleteError));
    } finally {
      setDeletingUserId(null);
    }
  }

  function toggleUserSelection(userId: string, checked: boolean) {
    setSelectedUserIds((prev) => {
      if (checked) {
        return prev.includes(userId) ? prev : [...prev, userId];
      }
      return prev.filter((id) => id !== userId);
    });
  }

  async function handleBatchDeleteUsers() {
    if (selectedUserIds.length === 0) return;
    setBatchDeleting(true);
    setError(null);
    setSuccess(null);
    try {
      const response = await api.batchDeleteUsers({ user_ids: selectedUserIds });
      setSuccess(`批量删除完成：成功 ${response.data.success_count} 条，失败 ${response.data.failure_count} 条。`);
      setSelectedUserIds([]);
      await loadData();
    } catch (batchError) {
      setError(extractErrorMessage(batchError));
    } finally {
      setBatchDeleting(false);
    }
  }

  async function handleBatchSetUsersActive(isActive: boolean) {
    if (selectedUserIds.length === 0) return;
    setBatchToggling(true);
    setError(null);
    setSuccess(null);
    try {
      const response = await api.batchSetUsersActive({ user_ids: selectedUserIds, is_active: isActive });
      setSuccess(
        `${isActive ? "批量启用" : "批量停用"}完成：成功 ${response.data.success_count} 条，失败 ${response.data.failure_count} 条。`
      );
      setSelectedUserIds([]);
      await loadData();
    } catch (batchError) {
      setError(extractErrorMessage(batchError));
    } finally {
      setBatchToggling(false);
    }
  }

  const selectableUsers = useMemo(() => users.filter((user) => session?.userId !== user.id), [session?.userId, users]);
  const allSelectableChecked = selectableUsers.length > 0 && selectableUsers.every((user) => selectedUserIds.includes(user.id));

  return (
    <div className="space-y-6">
      <PageHeader
        title="管理员用户"
        description="查看平台用户档案、创建新用户，并关注负责人分配覆盖情况。当前页面仅管理员可访问。"
      />

      {error ? <Alert tone="danger">{error}</Alert> : null}
      {success ? <Alert tone="success">{success}</Alert> : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <StatCard title="平台用户数" value={`${users.length}`} hint="后端已存储的用户档案总数" accent="sky" />
        <StatCard title="已参与分配的负责人" value={`${leadOwnerCounts.size}`} hint="在线索中出现过负责人姓名的用户" accent="emerald" />
        <StatCard title="待分配 Lead" value={`${unassignedLeadCount}`} hint="还未填写负责人的线索数量" accent="amber" />
        <StatCard title="当前会话角色" value={getSessionRoleLabel(session?.role)} hint="当前登录用户的后端角色" accent="violet" />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.05fr_0.95fr]">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">当前管理员会话</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-4 text-sm sm:grid-cols-2">
            <div className="rounded-2xl border border-slate-100 bg-slate-50 p-4">
              <div className="text-slate-500">姓名</div>
              <div className="mt-1 font-medium text-slate-900">{session?.fullName || "-"}</div>
            </div>
            <div className="rounded-2xl border border-slate-100 bg-slate-50 p-4">
              <div className="text-slate-500">邮箱</div>
              <div className="mt-1 font-medium text-slate-900">{session?.email || "-"}</div>
            </div>
            <div className="rounded-2xl border border-slate-100 bg-slate-50 p-4">
              <div className="text-slate-500">角色</div>
              <div className="mt-2">
                <Badge tone="warning">{getSessionRoleLabel(session?.role)}</Badge>
              </div>
            </div>
            <div className="rounded-2xl border border-slate-100 bg-slate-50 p-4">
              <div className="text-slate-500">登录时间</div>
              <div className="mt-1 font-medium text-slate-900">{session?.loggedInAt ? formatDate(session.loggedInAt) : "-"}</div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">新建平台用户档案</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>用户名</Label>
              <Input value={form.username} onChange={(event) => setForm((prev) => ({ ...prev, username: event.target.value }))} placeholder="请输入用户名" />
              <div className="text-xs text-slate-500">支持中文、字母、数字，以及 `.`、`_`、`-`，至少 2 个字符。</div>
            </div>
            <div className="space-y-2">
              <Label>姓名</Label>
              <Input value={form.fullName} onChange={(event) => setForm((prev) => ({ ...prev, fullName: event.target.value }))} placeholder="请输入姓名" />
            </div>
            <div className="space-y-2">
              <Label>邮箱</Label>
              <Input
                type="email"
                value={form.email}
                onChange={(event) => setForm((prev) => ({ ...prev, email: event.target.value }))}
                placeholder="name@example.com"
              />
            </div>
            <div className="space-y-2">
              <Label>初始密码</Label>
              <Input type="password" value={form.password} onChange={(event) => setForm((prev) => ({ ...prev, password: event.target.value }))} placeholder="不少于 8 位" />
            </div>
            <div className="space-y-2">
              <Label>角色</Label>
              <select
                value={form.role}
                onChange={(event) => setForm((prev) => ({ ...prev, role: event.target.value as "admin" | "user" }))}
                className="flex h-11 w-full rounded-2xl border border-slate-200 bg-white px-3 text-sm outline-none transition focus:border-sky-400 focus:ring-2 focus:ring-sky-100"
              >
                <option value="user">销售</option>
                <option value="admin">管理员</option>
              </select>
            </div>
            <div className="rounded-2xl border border-slate-100 bg-slate-50 p-4 text-sm leading-6 text-slate-600">
              当前版本会在后端保存用户名、邮箱、角色、启用状态和密码哈希，创建后即可直接登录。
            </div>
            <Button
              onClick={() => void handleCreateUser()}
              disabled={saving || !normalizeText(form.username) || !normalizeText(form.fullName) || !normalizeText(form.email) || form.password.length < 8}
            >
              {saving ? "创建中..." : "创建用户档案"}
            </Button>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">平台用户列表</CardTitle>
        </CardHeader>
        <CardContent>
          {selectedUserIds.length > 0 ? (
            <div className="mb-4 flex flex-wrap items-center gap-3 rounded-2xl border border-sky-100 bg-sky-50 px-4 py-3 text-sm">
              <span className="font-medium text-sky-900">已选 {selectedUserIds.length} 个用户</span>
              <Button size="sm" variant="outline" onClick={() => void handleBatchSetUsersActive(true)} disabled={batchToggling || batchDeleting}>
                {batchToggling ? "处理中..." : "批量启用"}
              </Button>
              <Button size="sm" variant="outline" onClick={() => void handleBatchSetUsersActive(false)} disabled={batchToggling || batchDeleting}>
                {batchToggling ? "处理中..." : "批量停用"}
              </Button>
              <Button size="sm" variant="destructive" onClick={() => void handleBatchDeleteUsers()} disabled={batchDeleting || batchToggling}>
                {batchDeleting ? "删除中..." : "批量删除"}
              </Button>
              <Button size="sm" variant="ghost" onClick={() => setSelectedUserIds([])} disabled={batchDeleting || batchToggling}>
                清空选择
              </Button>
            </div>
          ) : null}
          {loading ? (
            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
              {Array.from({ length: 6 }).map((_, index) => (
                <div key={index} className="rounded-2xl border border-slate-100 bg-slate-50 px-4 py-5">
                  <div className="h-5 w-28 animate-pulse rounded bg-slate-200/70" />
                  <div className="mt-3 h-4 w-full animate-pulse rounded bg-slate-200/70" />
                </div>
              ))}
            </div>
          ) : users.length === 0 ? (
            <EmptyState title="暂无平台用户" description="先创建用户档案，登录页与 Lead 分配页才会有可选负责人。" />
          ) : (
            <Table>
              <TableInner>
                <TableHead>
                  <tr>
                    <TableHeaderCell className="w-12">
                      <Checkbox
                        checked={allSelectableChecked}
                        onChange={(event) =>
                          setSelectedUserIds(event.target.checked ? selectableUsers.map((user) => user.id) : [])
                        }
                        aria-label="全选用户"
                      />
                    </TableHeaderCell>
                    <TableHeaderCell>用户</TableHeaderCell>
                    <TableHeaderCell>已分配线索</TableHeaderCell>
                    <TableHeaderCell>创建时间</TableHeaderCell>
                    <TableHeaderCell>操作</TableHeaderCell>
                  </tr>
                </TableHead>
                <TableBody>
                  {users.map((user) => (
                    <TableRow key={user.id}>
                      <TableCell>
                        {session?.userId === user.id ? null : (
                          <Checkbox
                            checked={selectedUserIds.includes(user.id)}
                            onChange={(event) => toggleUserSelection(user.id, event.target.checked)}
                            aria-label={`选择用户 ${user.username}`}
                          />
                        )}
                      </TableCell>
                      <TableCell>
                        <div className="font-medium text-slate-900">{user.full_name || "未命名用户"}</div>
                        <div className="mt-1 text-xs text-slate-500">{user.username} · {user.email}</div>
                      </TableCell>
                      <TableCell>
                        <div className="flex flex-wrap gap-2">
                          <Badge tone={(leadOwnerCounts.get(user.full_name) ?? 0) > 0 ? "success" : "default"}>
                            {leadOwnerCounts.get(user.full_name) ?? 0} 条
                          </Badge>
                          <Badge tone={user.role === "admin" ? "warning" : "info"}>{getSessionRoleLabel(user.role)}</Badge>
                          {!user.is_active ? <Badge tone="danger">已停用</Badge> : null}
                        </div>
                      </TableCell>
                      <TableCell>{formatDate(user.created_at)}</TableCell>
                      <TableCell>
                        {session?.userId === user.id ? (
                          <div className="text-xs text-slate-400">当前登录账号不可删除</div>
                        ) : (
                          <Button variant="destructive" size="sm" onClick={() => openDeleteDialog(user)}>
                            删除用户
                          </Button>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </TableInner>
            </Table>
          )}
        </CardContent>
      </Card>

      <Dialog
        open={Boolean(deleteTarget)}
        onClose={closeDeleteDialog}
        title="删除用户"
        description="这是高风险操作。请完成多重确认后再删除，避免误删账号与负责人信息。"
      >
        {deleteTarget ? (
          <div className="space-y-5">
            <Alert tone="danger">
              删除后，该用户将无法登录；该用户名下线索会被清空负责人；如果是管理员，还会校验是否为最后一个管理员。
            </Alert>

            <div className="rounded-2xl border border-slate-100 bg-slate-50 p-4 text-sm leading-6 text-slate-700">
              <div><span className="font-medium text-slate-900">用户名：</span>{deleteTarget.username}</div>
              <div><span className="font-medium text-slate-900">姓名：</span>{deleteTarget.full_name || "-"}</div>
              <div><span className="font-medium text-slate-900">邮箱：</span>{deleteTarget.email}</div>
              <div><span className="font-medium text-slate-900">角色：</span>{getSessionRoleLabel(deleteTarget.role)}</div>
            </div>

            <label className="flex items-start gap-3 rounded-2xl border border-slate-200 p-4 text-sm text-slate-700">
              <input
                type="checkbox"
                className="mt-1"
                checked={deleteRiskConfirmed}
                onChange={(event) => setDeleteRiskConfirmed(event.target.checked)}
              />
              <span>我确认这是高风险操作，删除后该用户将无法恢复登录。</span>
            </label>

            <label className="flex items-start gap-3 rounded-2xl border border-slate-200 p-4 text-sm text-slate-700">
              <input
                type="checkbox"
                className="mt-1"
                checked={deleteOwnershipConfirmed}
                onChange={(event) => setDeleteOwnershipConfirmed(event.target.checked)}
              />
              <span>我确认该用户名下负责人信息可能被清空，相关线索后续需要重新分配。</span>
            </label>

            <div className="space-y-2">
              <Label>最后确认：请输入用户名 `{deleteTarget.username}`</Label>
              <Input
                value={deleteConfirmText}
                onChange={(event) => setDeleteConfirmText(event.target.value)}
                placeholder="请输入待删除用户名"
              />
            </div>

            <div className="flex justify-end gap-3">
              <Button variant="outline" onClick={closeDeleteDialog} disabled={Boolean(deletingUserId)}>
                取消
              </Button>
              <Button
                variant="destructive"
                onClick={() => void handleDeleteUser()}
                disabled={
                  Boolean(deletingUserId) ||
                  !deleteRiskConfirmed ||
                  !deleteOwnershipConfirmed ||
                  normalizeText(deleteConfirmText) !== deleteTarget.username
                }
              >
                {deletingUserId === deleteTarget.id ? "删除中..." : "确认删除用户"}
              </Button>
            </div>
          </div>
        ) : null}
      </Dialog>
    </div>
  );
}
