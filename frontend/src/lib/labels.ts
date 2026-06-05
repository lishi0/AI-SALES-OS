import { type SessionRole, getRoleLabel } from "@/lib/auth";

const leadStatusMap: Record<string, string> = {
  new: "新建",
  qualified: "已确认",
  nurturing: "培育中",
  closed: "已关闭"
};

const healthStatusMap: Record<string, string> = {
  healthy: "健康",
  ok: "正常",
  success: "正常",
  error: "异常",
  failed: "失败"
};

const mailStatusMap: Record<string, string> = {
  mock: "模拟发送",
  sent: "已发送",
  failed: "发送失败",
  pending: "待发送"
};

export const leadStatusOptions = [
  { value: "new", label: "新建" },
  { value: "qualified", label: "已确认" },
  { value: "nurturing", label: "培育中" },
  { value: "closed", label: "已关闭" }
];

export function getLeadStatusLabel(value?: string | null) {
  if (!value) return "未设置状态";
  return leadStatusMap[value] ?? value;
}

export function getHealthStatusLabel(value?: string | null) {
  if (!value) return "未知";
  return healthStatusMap[value.toLowerCase()] ?? value;
}

export function getMailStatusLabel(value?: string | null) {
  if (!value) return "未知";
  return mailStatusMap[value.toLowerCase()] ?? value;
}

export function getSessionRoleLabel(role?: SessionRole | null) {
  if (!role) return "未设置角色";
  return getRoleLabel(role);
}
