import { type SessionRole } from "@/lib/auth";

export type NavItem = {
  title: string;
  href: string;
  description: string;
  roles?: SessionRole[];
};

export const navItems: NavItem[] = [
  { title: "仪表盘", href: "/", description: "经营统计与趋势概览" },
  { title: "AI 搜索中心", href: "/ai-search", description: "统一搜索全网企业、CRM 与知识库" },
  { title: "公司管理", href: "/companies", description: "维护客户公司档案" },
  { title: "联系人管理", href: "/contacts", description: "查看并维护联系人信息" },
  { title: "线索管理", href: "/leads", description: "跟进线索、评分与需求分析" },
  { title: "商机管理", href: "/opportunities", description: "查看商机金额与阶段" },
  { title: "线索分配", href: "/lead-assignment", description: "按人员快速分配线索负责人", roles: ["admin"] },
  { title: "管理员用户", href: "/admin/users", description: "维护平台用户档案与登录入口", roles: ["admin"] },
  { title: "知识库", href: "/knowledge", description: "上传文档与检索知识" },
  { title: "Agent 管理", href: "/agents", description: "查看并手动运行 Agent" }
];
