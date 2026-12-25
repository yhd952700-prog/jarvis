// 文案常量 + 状态标签注册表（唯一权威，2026-12-25 界面剩余核查落地）。
// 中文为 i18n 源键：常量值即源键，en 词典按值翻译，不另造键。
// 高频状态说法只此一份；新文案先加这里，守卫测试防散落回潮。
export const COPY = {
  unconnected: "未连接",
  unconnectedBackend: "未连接后端",
  vault: "保险库",
  capabilityApps: "连接应用",
  capabilitySkills: "技能",
  capabilityTools: "工具",
} as const;

// 状态标签注册表：状态码 → 用户说法。各岛自备表逐步迁入此处，
// 未登记状态回落原码（诚实显示，不编造说法）。
export const STATUS_LABEL: Record<string, string> = {
  idle: "待命",
  running: "工作中",
  paused: "已暂停",
  stopped: "已停止",
  completed: "已完成",
  failed: "失败",
  pending: "待处理",
  approved: "已批准",
  rejected: "已拒绝",
  unconnected: COPY.unconnected,
};

export function statusLabel(code: string): string {
  return STATUS_LABEL[code] ?? code;
}
