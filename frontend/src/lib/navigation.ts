import { type SessionRole } from "@/lib/auth";

export type NavItem = {
  title: string;
  href: string;
  description: string;
  roles?: SessionRole[];
};

export const navItems: NavItem[] = [
  { title: "仪表盘", href: "/", description: "查看设备销售、渠道开发与区域线索概览" },
  { title: "今日待办", href: "/tasks", description: "查看今日待跟进、即将到期和超期销售任务" },
  { title: "AI 搜索中心", href: "/ai-search", description: "统一搜索广告包装印刷客户、CRM 与产品知识" },
  { title: "公司管理", href: "/companies", description: "维护全球印刷客户、工厂与代理商档案" },
  { title: "联系人管理", href: "/contacts", description: "维护采购、设备、生产与渠道负责人信息" },
  { title: "线索管理", href: "/leads", description: "跟进设备需求、打样机会与耗材复购线索" },
  { title: "商机管理", href: "/opportunities", description: "查看设备订单、代理合作与项目阶段" },
  { title: "线索分配", href: "/lead-assignment", description: "按区域和客户类型分配海外销售负责人", roles: ["admin"] },
  { title: "管理员用户", href: "/admin/users", description: "维护平台用户档案与登录入口", roles: ["admin"] },
  { title: "知识库", href: "/knowledge", description: "上传产品手册、样机参数与行业资料" },
  { title: "Agent 管理", href: "/agents", description: "运行调研、评分与行业化开发信 Agent" }
];
