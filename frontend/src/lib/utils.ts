import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

import { ApiError } from "@/lib/api";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(value?: string | null) {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit"
  }).format(date);
}

export function parseDateValue(value?: string | null) {
  if (!value) return null;
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

function startOfDay(date: Date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate());
}

export type FollowUpState = "none" | "scheduled" | "today" | "upcoming" | "overdue";

export function getFollowUpState(value?: string | null): FollowUpState {
  const due = parseDateValue(value);
  if (!due) return "none";
  const now = new Date();
  const today = startOfDay(now);
  const dueDay = startOfDay(due);
  const diffDays = Math.round((dueDay.getTime() - today.getTime()) / 86400000);
  if (diffDays < 0) return "overdue";
  if (diffDays === 0) return "today";
  if (diffDays <= 3) return "upcoming";
  return "scheduled";
}

export function getFollowUpStateLabel(state: FollowUpState) {
  if (state === "overdue") return "超期未跟进";
  if (state === "today") return "今日待跟进";
  if (state === "upcoming") return "3天内到期";
  if (state === "scheduled") return "已安排";
  return "未设置";
}

export function toDateTimeLocalValue(value?: string | null) {
  const parsed = parseDateValue(value);
  if (!parsed) return "";
  const local = new Date(parsed.getTime() - parsed.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 16);
}

export function addDaysDateTimeLocal(days: number) {
  const date = new Date();
  date.setDate(date.getDate() + days);
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
  return date.toISOString().slice(0, 16);
}

export function appendTaskHistory(
  history: Array<Record<string, unknown>> | undefined,
  entry: Record<string, unknown>
) {
  return [...(history ?? []), entry];
}

export function getTaskCompletionRate(items: Array<{ follow_up_task_status?: string }>) {
  if (items.length === 0) return 0;
  const completed = items.filter((item) => item.follow_up_task_status === "completed").length;
  return Math.round((completed / items.length) * 100);
}

export function getDaysSince(value?: string | null) {
  const parsed = parseDateValue(value);
  if (!parsed) return null;
  const diff = Date.now() - parsed.getTime();
  return Math.floor(diff / 86400000);
}

export function isLongPendingTask(item: {
  follow_up_task_status?: string;
  last_follow_up_at?: string;
  next_follow_up_at?: string;
}) {
  if (item.follow_up_task_status === "completed") return false;
  const baseDays = getDaysSince(item.last_follow_up_at) ?? getDaysSince(item.next_follow_up_at);
  return baseDays !== null && baseDays >= 7;
}

export function getTaskPriorityScore(item: {
  score?: number;
  next_follow_up_at?: string;
  follow_up_task_status?: string;
  sample_required?: boolean;
}) {
  let total = Number(item.score ?? 0);
  const state = getFollowUpState(item.next_follow_up_at);
  if (state === "overdue") total += 40;
  if (state === "today") total += 20;
  if (state === "upcoming") total += 10;
  if (item.sample_required) total += 10;
  if (item.follow_up_task_status === "completed") total -= 100;
  return total;
}

export function formatCurrency(value?: number | string | null) {
  const amount = Number(value ?? 0);
  return new Intl.NumberFormat("zh-CN", {
    style: "currency",
    currency: "CNY",
    maximumFractionDigits: 0
  }).format(Number.isFinite(amount) ? amount : 0);
}

export function normalizeText(value?: string | null) {
  return (value ?? "").trim();
}

export function extractErrorMessage(error: unknown) {
  if (error instanceof ApiError) {
    const payload = error.payload as
      | {
          message?: string;
          data?: {
            errors?: Array<{
              msg?: string;
              loc?: Array<string | number>;
            }>;
          };
        }
      | null;

    const firstError = payload?.data?.errors?.[0];
    if (firstError?.msg) {
      const lastLoc = firstError.loc?.[firstError.loc.length - 1];
      const fieldLabelMap: Record<string, string> = {
        username: "用户名",
        email: "邮箱",
        full_name: "姓名",
        password: "密码",
        role: "角色"
      };
      const fieldLabel =
        typeof lastLoc === "string" && fieldLabelMap[lastLoc] ? `${fieldLabelMap[lastLoc]}：` : "";
      return `${fieldLabel}${firstError.msg}`;
    }

    if (payload?.message && payload.message !== "validation error") {
      return payload.message;
    }
  }

  if (error instanceof Error) {
    if (error.message === "request failed") return "请求失败，请检查后端服务或接口参数";
    if (error.message === "invalid json response") return "接口返回内容无法解析，请检查后端响应";
    if (error.message === "non-json response") return "接口返回了非 JSON 内容，请检查接口地址配置";
    return error.message;
  }
  return "请求失败，请稍后重试";
}

export function paginate<T>(items: T[], page: number, pageSize: number) {
  const total = items.length;
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const currentPage = Math.min(Math.max(page, 1), totalPages);
  const start = (currentPage - 1) * pageSize;
  return {
    currentPage,
    total,
    totalPages,
    pageItems: items.slice(start, start + pageSize)
  };
}

export function toNumberOrNull(value: string) {
  if (!value) return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export function safeJsonParse(value: string) {
  try {
    return JSON.parse(value) as Record<string, unknown>;
  } catch {
    return null;
  }
}
