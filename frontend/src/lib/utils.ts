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
