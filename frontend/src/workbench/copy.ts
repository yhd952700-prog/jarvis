// 文案常量 + 按域状态标签注册表（唯一权威，2026-12-25 界面剩余核查落地）。
// 中文为 i18n 源键：常量值即整句源键，en 词典按值翻译，不另造键、不拼句。
// 岛内重复长句/高频说法只此一份；新文案先加这里，守卫测试防散落回潮
// 与零引用死常量（tests/test_ui_remaining_guards.py）。
export const COPY = {
  unconnected: "未连接",
  // 空间归属（connect/apps 已迁；modal/cards/settings 同句待其所有者迁入）
  spaceOnlyHint: "选了空间就只有那个空间能用；不选则所有空间都能用。",
  spaceOnlyTitle: "仅本空间可见可用，他空间不可见不可用",
  allSpacesTitle: "所有空间都能用，未限定空间",
  allSpacesOption: "所有空间都能用",
  // 员工归档/删除说明（profile 两处危险区）
  archiveNote: "归档保留记录、可恢复查看；删除会移除该员工及其聊天记录，操作前会再次确认。",
  // 审计日志空态（log-viewer 已迁；settings 同句待其所有者迁入）
  auditLogEmpty: "连接后端并产生记录后，审计日志会按行显示在这里。",
  // 终端输出截断（terminal/xterm 两面同一句）
  outputTruncated: "输出过长，后端已截断（truncated）。",
  // 协作范围（create/profile；存储值 same_space 不变，只迁显示句）
  sameSpaceCollab: "同空间员工可协作",
  // 能力中心外部插件面板标题（skills 两处）
  externalPluginsMcp: "外部插件与 MCP 管理",
  // 后端读取中（skills/split-print 已迁；cards 同句待其所有者迁入）
  loadingBackend: "正在从后端读取…",
  // 审批档位显示句（create/profile；profile 处同时是存储/比对值，
  // 逐字保值、语义不变，只换引用不换字符串）
  approvalAskRisky: "重要动作先经你批准",
  approvalAskAll: "全部动作先经你批准",
  // 宿主高频长句（ui2-clean/index.html 作者区经 copy.inline.js 生成片段
  // 以 JarvisClean.copy / JCOPY 引用；逐字保值，en 词典按值翻译）
  offlineNoFakeSuccess: "还没连接后端，操作未执行，不显示假成功。连接后端后在此真操作。",
  offlineManageUnavailable: "未连接后端，该管理操作不可用（演示模式不执行）",
  offlineNotExecuted: "未连接后端，未执行。",
  opFailedNoFake: "操作失败（未假装成功）：",
  statusReadFailed: "状态读取失败（后端未返回）",
  offlineNumbersNotReal: "未连接后端，数字不是真数据",
  createFirstEmployee: "先创建第一位员工",
  vaultEntrySpace: "保险库条目归属空间",
} as const;

// 状态标签按域注册：同一状态码在不同域说法可不同（task pending=待执行、
// terminal pending=待批单已建，未执行），故不设扁平总表；未登记状态由
// 调用方回落原码/原标签（诚实显示，不编造说法）。各岛自备表已迁入此处。
export const TASK_STATUS_LABEL: Record<string, string> = {
  pending_assignment: "待指派",
  pending: "待执行",
  running: "执行中",
  reviewing: "复核中",
  completed: "已完成",
  failed: "失败",
  cancelled: "已取消",
};

export const TERMINAL_STATUS_LABEL: Record<string, string> = {
  pending: "待批单已建，未执行",
  executed: "已执行",
  note: "",
  error: "失败",
};

export const COMPUTER_STATE_LABEL: Record<string, string> = {
  stopped: "已停止（无会话）",
  booting: "启动中",
  running: "运行中",
  suspended: "已暂停",
  error: "异常",
};

export const COMPUTER_OUTCOME_LABEL: Record<string, string> = {
  ran: "已完成",
  failed: "失败",
  running: "进行中",
  allowed: "已批准",
  denied: "已拒绝",
  waiting: "等待中",
};
