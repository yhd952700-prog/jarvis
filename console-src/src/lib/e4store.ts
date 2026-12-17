/* E4 本地存储（Wave 3）：后端无端点、纯本机偏好/备注/模板/草稿的持久化。
   口径：凡经本模块存取的一律是「仅本机」——换设备、清浏览器数据即丢，
   UI 上写明「仅本机」，绝不冒充后端同步。键前缀 jarvis.e4.v1。 */
const PREFIX = "jarvis.e4.v1:";
function read<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(PREFIX + key);
    if (raw == null) return fallback;
    const parsed: unknown = JSON.parse(raw);
    /* 形状守卫：损坏/旧版 localStorage 可能是任意 JSON（数字/字符串/
       数组/对象互串），类型与 fallback 不一致即回退，防 .map/.split
       等调用方崩溃（fullaccept 损坏状态验收）。 */
    if (Array.isArray(fallback) !== Array.isArray(parsed)) return fallback;
    if (typeof parsed !== typeof fallback) return fallback;
    if (fallback !== null && typeof fallback === "object" && parsed === null) return fallback;
    return parsed as T;
  } catch {
    return fallback;
  }
}
function write(key: string, value: unknown) {
  try {
    localStorage.setItem(PREFIX + key, JSON.stringify(value));
  } catch {
    /* 存储满/禁用即静默放弃，不阻塞主流程 */
  }
}
export interface BotTemplate {
  id: string;
  name: string;
  job: string;
  brief: string;
  color: string;
  shape: string;
  createdAt: number;
}
export const e4store = {
  /* ---- 界面偏好 ---- */
  get sidebarCollapsed(): boolean { return read("ui.sidebarCollapsed", false); },
  setSidebarCollapsed(v: boolean) { write("ui.sidebarCollapsed", v); },
  get miniMode(): boolean { return read("ui.miniMode", false); },
  setMiniMode(v: boolean) { write("ui.miniMode", v); },
  get fontSize(): string { return read("ui.fontSize", "标准"); },
  setFontSize(v: string) { write("ui.fontSize", v); },
  get nightSchedule(): { enabled: boolean; start: string; end: string } {
    return read("ui.nightSchedule", { enabled: false, start: "22:00", end: "07:00" });
  },
  setNightSchedule(v: { enabled: boolean; start: string; end: string }) { write("ui.nightSchedule", v); },
  get dnd(): { enabled: boolean; start: string; end: string } {
    return read("ui.dnd", { enabled: false, start: "22:00", end: "08:00" });
  },
  setDnd(v: { enabled: boolean; start: string; end: string }) { write("ui.dnd", v); },
  get maskSecrets(): boolean { return read("ui.maskSecrets", false); },
  setMaskSecrets(v: boolean) { write("ui.maskSecrets", v); },
  get meetingMode(): boolean { return read("ui.meetingMode", false); },
  setMeetingMode(v: boolean) { write("ui.meetingMode", v); },
  get notifLevels(): Record<string, boolean> {
    return read("ui.notifLevels", { info: true, warn: true, urgent: true });
  },
  setNotifLevels(v: Record<string, boolean>) { write("ui.notifLevels", v); },
  /* ---- 按 Bot ---- */
  botNote(botId: string): string { return read(`bot.note.${botId}`, ""); },
  setBotNote(botId: string, v: string) { write(`bot.note.${botId}`, v); },
  botWelcome(botId: string): string { return read(`bot.welcome.${botId}`, ""); },
  setBotWelcome(botId: string, v: string) { write(`bot.welcome.${botId}`, v); },
  /* ---- Bot 模板（本地） ---- */
  botTemplates(): BotTemplate[] { return read("bot.templates", [] as BotTemplate[]); },
  saveBotTemplate(t: BotTemplate) {
    write("bot.templates", [t, ...e4store.botTemplates().filter((x) => x.id !== t.id)]);
  },
  deleteBotTemplate(id: string) {
    write("bot.templates", e4store.botTemplates().filter((x) => x.id !== id));
  },
  /* ---- 最近使用（Bot id，最近在前，最多 8 个） ---- */
  recentBots(): string[] { return read("bot.recent", [] as string[]); },
  touchRecentBot(id: string) {
    write("bot.recent", [id, ...e4store.recentBots().filter((x) => x !== id)].slice(0, 8));
  },
  /* ---- 多标签页（打开的 Bot id 列表） ---- */
  openTabs(): string[] { return read("ui.openTabs", [] as string[]); },
  setOpenTabs(v: string[]) { write("ui.openTabs", v); },
  /* ---- 对话置顶（session id 列表） ---- */
  pinnedSessions(): string[] { return read("chat.pinned", [] as string[]); },
  setPinnedSessions(v: string[]) { write("chat.pinned", v); },
  /* ---- 草稿（按 session） ---- */
  draft(sessionId: string): string { return read(`chat.draft.${sessionId}`, ""); },
  setDraft(sessionId: string, v: string) { write(`chat.draft.${sessionId}`, v); },
  /* ---- 预算提醒（本地阈值，美元/月） ---- */
  budgetAlert(): { enabled: boolean; usd: number } {
    return read("cost.budgetAlert", { enabled: false, usd: 10 });
  },
  setBudgetAlert(v: { enabled: boolean; usd: number }) { write("cost.budgetAlert", v); },
  /* ---- 成本上限锁死（本地锁标记；额度本身走后端 caps 端点） ---- */
  costCapLocked(): boolean { return read("cost.capLocked", false); },
  setCostCapLocked(v: boolean) { write("cost.capLocked", v); },
  /* ---- 图片标注（354：按附件路径存，仅本机） ---- */
  annotations(path: string): { x: number; y: number; text: string }[] {
    return read(`file.annotations.${path}`, [] as { x: number; y: number; text: string }[]);
  },
  setAnnotations(path: string, v: { x: number; y: number; text: string }[]) {
    write(`file.annotations.${path}`, v);
  },
  /* ---- 知识库异步上传任务（368：本机跟踪的 job id 列表） ---- */
  ingestJobs(): { job_id: string; filename: string; at: number }[] {
    return read("knowledge.ingestJobs", [] as { job_id: string; filename: string; at: number }[]);
  },
  addIngestJob(j: { job_id: string; filename: string; at: number }) {
    write("knowledge.ingestJobs", [j, ...e4store.ingestJobs().filter((x) => x.job_id !== j.job_id)].slice(0, 20));
  },
};
