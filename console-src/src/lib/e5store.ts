/* E5 本地存储（Wave 4）：后端无端点、纯本机偏好/备注/收藏/模板的持久化。
   口径：凡经本模块存取的一律是「仅本机」——换设备、清浏览器数据即丢，
   UI 上写明「仅本机」，绝不冒充后端同步。键前缀 jarvis.e5.v1。 */
const PREFIX = "jarvis.e5.v1:";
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
export const e5store = {
  /* ---- 侧栏（401–420） ---- */
  get railWidth(): number { return read("ui.railWidth", 320); },
  setRailWidth(v: number) { write("ui.railWidth", v); },
  get railTint(): string { return read("ui.railTint", "默认"); },
  setRailTint(v: string) { write("ui.railTint", v); },
  get sortMode(): string { return read("ui.sortMode", "置顶优先"); },
  setSortMode(v: string) { write("ui.sortMode", v); },
  groupColor(groupId: string): string { return read(`ui.groupColor.${groupId}`, ""); },
  setGroupColor(groupId: string, v: string) { write(`ui.groupColor.${groupId}`, v); },
  hiddenBots(): string[] { return read("bot.hidden", [] as string[]); },
  setHiddenBots(v: string[]) { write("bot.hidden", v); },
  bottomBots(): string[] { return read("bot.bottom", [] as string[]); },
  setBottomBots(v: string[]) { write("bot.bottom", v); },
  deactivatedBots(): string[] { return read("bot.deactivated", [] as string[]); },
  lastSeen(botId: string): number { return read(`bot.lastSeen.${botId}`, 0); },
  setLastSeen(botId: string, v: number) { write(`bot.lastSeen.${botId}`, v); },
  setDeactivatedBots(v: string[]) { write("bot.deactivated", v); },
  /* ---- 消息（425–427、435） ---- */
  favMsgs(sessionId: string): string[] { return read(`chat.fav.${sessionId}`, [] as string[]); },
  setFavMsgs(sessionId: string, v: string[]) { write(`chat.fav.${sessionId}`, v); },
  pinnedMsgs(sessionId: string): string[] { return read(`chat.pinnedMsg.${sessionId}`, [] as string[]); },
  setPinnedMsgs(sessionId: string, v: string[]) { write(`chat.pinnedMsg.${sessionId}`, v); },
  sessNote(sessionId: string): string { return read(`chat.note.${sessionId}`, ""); },
  setSessNote(sessionId: string, v: string) { write(`chat.note.${sessionId}`, v); },
  reactions(sessionId: string): Record<string, string> { return read(`chat.reactions.${sessionId}`, {} as Record<string, string>); },
  setReactions(sessionId: string, v: Record<string, string>) { write(`chat.reactions.${sessionId}`, v); },
  /* ---- 附件（440-442）：服务端历史无附件字段，附件 {name,path} 只存本机，
     loadHistory 后按消息键回填；键用乐观消息文本（服务端存的文本另带「（附件：名）」后缀）。 */
  msgAtts(sessionId: string): Record<string, { name: string; path: string }> { return read(`chat.attach.${sessionId}`, {} as Record<string, { name: string; path: string }>); },
  setMsgAtt(sessionId: string, key: string, att: { name: string; path: string }) { const m = e5store.msgAtts(sessionId); m[key] = att; write(`chat.attach.${sessionId}`, m); },
  archivedSessions(): string[] { return read("chat.archived", [] as string[]); },
  setArchivedSessions(v: string[]) { write("chat.archived", v); },
  /* ---- 输入框（431–434、461） ---- */
  get composerLarge(): boolean { return read("ui.composerLarge", false); },
  setComposerLarge(v: boolean) { write("ui.composerLarge", v); },
  get sendMode(): string { return read("ui.sendMode", "回车发送"); },
  setSendMode(v: string) { write("ui.sendMode", v); },
  replyLength(botId: string): string { return read(`bot.replyLength.${botId}`, "标准"); },
  setReplyLength(botId: string, v: string) { write(`bot.replyLength.${botId}`, v); },
  memoryOff(botId: string): boolean { return read(`bot.memoryOff.${botId}`, false); },
  setMemoryOff(botId: string, v: boolean) { write(`bot.memoryOff.${botId}`, v); },
  botTags(botId: string): string[] { return read(`bot.tags.${botId}`, [] as string[]); },
  setBotTags(botId: string, v: string[]) { write(`bot.tags.${botId}`, v); },
  /* ---- 审批（470–471、479–480） ---- */
  approvalNote(approvalId: string): string { return read(`approval.note.${approvalId}`, ""); },
  setApprovalNote(approvalId: string, v: string) { write(`approval.note.${approvalId}`, v); },
  approvalTemplates(): string[] { return read("approval.templates", [] as string[]); },
  setApprovalTemplates(v: string[]) { write("approval.templates", v); },
  get approvalSound(): boolean { return read("ui.approvalSound", false); },
  setApprovalSound(v: boolean) { write("ui.approvalSound", v); },
  get approvalVibrate(): boolean { return read("ui.approvalVibrate", false); },
  setApprovalVibrate(v: boolean) { write("ui.approvalVibrate", v); },
  /* ---- 电脑（482、495） ---- */
  get computerZoom(): number { return read("ui.computerZoom", 100); },
  setComputerZoom(v: number) { write("ui.computerZoom", v); },
  get computerTz(): string { return read("ui.computerTz", ""); },
  setComputerTz(v: string) { write("ui.computerTz", v); },
  /* ---- 例行程序（496–497） ---- */
  routineTemplates(): { id: string; name: string; schedule: string }[] {
    return read("routine.templates", [] as { id: string; name: string; schedule: string }[]);
  },
  saveRoutineTemplate(t: { id: string; name: string; schedule: string }) {
    write("routine.templates", [t, ...e5store.routineTemplates().filter((x) => x.id !== t.id)]);
  },
  routineGroup(routineId: string): string { return read(`routine.group.${routineId}`, ""); },
  setRoutineGroup(routineId: string, v: string) { write(`routine.group.${routineId}`, v); },
  /* ---- 声音（458） ---- */
  get voiceVolume(): number { return read("ui.voiceVolume", 80); },
  setVoiceVolume(v: number) { write("ui.voiceVolume", v); },
};
