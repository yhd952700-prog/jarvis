/* E6 本机存储（Wave 5，551–600）：后端无端点的偏好/标注一律「仅本机」，
   UI 明示，绝不冒充后端同步。键前缀 jarvis.e6.v1。 */
const PREFIX = "jarvis.e6.v1:";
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
  } catch { return fallback; }
}
function write(key: string, value: unknown) {
  try { localStorage.setItem(PREFIX + key, JSON.stringify(value)); } catch { /* 静默 */ }
}
export interface FeedbackItem { id: string; kind: string; text: string; at: number }
export interface TaskMeta { priority: string; due: string; remindHours: number }
export const e6store = {
  get dateFormat(): string { return read("ui.dateFormat", "YYYY-MM-DD"); },
  setDateFormat(v: string) { write("ui.dateFormat", v); },
  get fontFamily(): string { return read("ui.fontFamily", "系统默认"); },
  setFontFamily(v: string) { write("ui.fontFamily", v); },
  get searchShortcut(): string { return read("ui.searchShortcut", "k"); },
  setSearchShortcut(v: string) { write("ui.searchShortcut", v); },
  get shortcutsEnabled(): boolean { return read("ui.shortcutsEnabled", true); },
  setShortcutsEnabled(v: boolean) { write("ui.shortcutsEnabled", v); },
  get notifSound(): boolean { return read("notif.sound", false); },
  setNotifSound(v: boolean) { write("notif.sound", v); },
  get notifEmail(): string { return read("notif.email", ""); },
  setNotifEmail(v: string) { write("notif.email", v); },
  feedback(): FeedbackItem[] { return read("feedback.items", [] as FeedbackItem[]); },
  addFeedback(kind: string, text: string): FeedbackItem {
    const item = { id: String(Date.now()), kind, text, at: Date.now() };
    write("feedback.items", [item, ...e6store.feedback()].slice(0, 100));
    return item;
  },
  deleteFeedback(id: string) { write("feedback.items", e6store.feedback().filter((x) => x.id !== id)); },
  searchHistory(): string[] { return read("search.history", [] as string[]); },
  pushSearchHistory(q: string) {
    const s = q.trim(); if (!s) return;
    write("search.history", [s, ...e6store.searchHistory().filter((x) => x !== s)].slice(0, 20));
  },
  clearSearchHistory() { write("search.history", []); },
  searchFavorites(): string[] { return read("search.favorites", [] as string[]); },
  toggleSearchFavorite(q: string): boolean {
    const cur = e6store.searchFavorites();
    const has = cur.includes(q);
    write("search.favorites", has ? cur.filter((x) => x !== q) : [q, ...cur].slice(0, 20));
    return !has;
  },
  taskMeta(taskId: string): TaskMeta {
    return read(`task.meta.${taskId}`, { priority: "普通", due: "", remindHours: 24 });
  },
  setTaskMeta(taskId: string, v: TaskMeta) { write(`task.meta.${taskId}`, v); },
  taskReminded(taskId: string): boolean { return read(`task.reminded.${taskId}`, false); },
  setTaskReminded(taskId: string, v: boolean) { write(`task.reminded.${taskId}`, v); },
};
export function fmtDate(ts: number | string | null | undefined): string {
  if (ts == null || ts === "") return "—";
  const d = typeof ts === "number" ? new Date(ts < 1e11 ? ts * 1000 : ts) : new Date(ts);
  if (isNaN(d.getTime())) return String(ts);
  const p = (n: number) => String(n).padStart(2, "0");
  const Y = d.getFullYear(), M = p(d.getMonth() + 1), D = p(d.getDate());
  const hm = `${p(d.getHours())}:${p(d.getMinutes())}`;
  switch (e6store.dateFormat) {
    case "DD/MM/YYYY": return `${D}/${M}/${Y} ${hm}`;
    case "MM/DD/YYYY": return `${M}/${D}/${Y} ${hm}`;
    case "YYYY年MM月DD日": return `${Y}年${M}月${D}日 ${hm}`;
    default: return `${Y}-${M}-${D} ${hm}`;
  }
}
export function applyFontFamily() {
  const map: Record<string, string> = {
    "系统默认": "",
    "衬线": "Georgia, 'Songti SC', 'SimSun', serif",
    "等宽": "ui-monospace, 'SF Mono', Consolas, monospace",
    "圆体": "'PingFang SC', 'Microsoft YaHei', 'Hiragino Sans GB', sans-serif",
  };
  const v = map[e6store.fontFamily] ?? "";
  document.body.style.fontFamily = v;
}
export function beep() {
  try {
    const AC = window.AudioContext || (window as any).webkitAudioContext;
    if (!AC) return;
    const ctx = new AC();
    const o = ctx.createOscillator(); const g = ctx.createGain();
    o.frequency.value = 880; g.gain.value = 0.08;
    o.connect(g); g.connect(ctx.destination);
    o.start(); o.stop(ctx.currentTime + 0.18);
    setTimeout(() => ctx.close().catch(() => {}), 400);
  } catch { /* 无音频设备即静默 */ }
}
