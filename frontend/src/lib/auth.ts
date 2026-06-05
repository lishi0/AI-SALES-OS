"use client";

export type SessionRole = "admin" | "user";

export type AuthSession = {
  userId?: string | null;
  username: string;
  email: string;
  fullName: string;
  role: SessionRole;
  accessToken: string;
  loggedInAt: string;
};

export const AUTH_STORAGE_KEY = "ai-sales-os-auth-session";

export const roleLabelMap: Record<SessionRole, string> = {
  admin: "管理员",
  user: "销售"
};

export function getRoleLabel(role: SessionRole) {
  return roleLabelMap[role] ?? "未知角色";
}
