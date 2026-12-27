// Settings island: five groups (通用/员工/权限/保险库/用量) plus the
// pages35 read-only cards (a-d), global_legacy claim, device pairing,
// ops rows plus card slots (plugin/push/reminder/file render
// only in cards-island; this island keeps the settings skeleton).
//
// Section/row form adapted from Rakazo bot-settings-sections
// (1cf4ae33, Apache-2.0), OpenMausBot SettingsPage (a6a2b8b4,
// Apache-2.0; enterprise/ never used), Paperclip settings/access
// surfaces (76e93e69, MIT), Hermes profiles/settings (f475d8c5, MIT)
// and OpenClaw config/usage shapes (66c4daa2, MIT, form only).
// JARVIS morphology kept: five-group nav, usage only in settings,
// approval tier + usage remain their own islands mounted into slots
// below. Business state stays with adapter/store and the host module
// states; this island renders structured snapshots and emits intents
// only — no HTML-string channel, no second state/event authority.
// Sidecar contract points: rendering = this island, state =
// adapter/store + host snapshots, events = live-updates single
// subscription; a Node sidecar must serve data behind the adapter,
// never a second frontend channel.
import React, { useEffect, useRef, useState } from "react";
import { COPY } from "./copy";
import { FormSelect, FormSwitch } from "./form-island";
import { renderInto } from "./islands";
import { DataTable } from "./data-table";
import { auditLogLines, loadLogViewer, type AuditLineSnap }
  from "./log-lines";
import { EmptyState, ErrorRetry, LoadingSkeleton } from "./state-island";
import { ActionPanel, type OrgAction, type OrgActionFn }
  from "./org-stage-island";
import { F_SETTINGS_ACTIONS } from "./iface-f-actions";
import { H_SETTINGS_ACTIONS } from "./iface-h-actions";
import { loadAssist, type DiffFile } from "./assist-loader";
import { I_SETTINGS_ACTIONS } from "./iface-i-actions";

export interface P35CardSnap { busy: string; kind: string; text: string }
export interface SettingsSnapshot {
  cur: string; live: boolean;
  foldOpen: Record<string, boolean>;
  prefs: {
    datefmt: string; tz: string; motion: boolean; enterSend: boolean;
    perfFull: boolean; perfTier: string;
    pointChat: boolean; pointCombo: string; pointVoice: boolean;
    theme?: string; lang?: string; bootMode?: string;
    digest?: boolean | null; costRouting?: boolean | null;
    idleLock?: number | null; acctErr?: string; acctBusy?: string;
  };
  apprDesc: string;
  modelDefaultDesc?: string;
  ops: {
    loaded: boolean; busy: string; confirm: string; pair: string; err: string;
    health: string; healthState: string; healthTag: string;
    sidecarRestart?: boolean;
    subsystems: string; subsystemsState: string; subsystemsTag: string;
    scheduler: string; schedulerState: string; schedulerTag: string;
    tracing: string; tracingState: string;
    tracingTag: string;
    notify?: string; notifyState?: string; notifyTag?: string;
    mediaTools?: string; mediaToolsState?: string; mediaToolsTag?: string;
    logs: string; logsState: string; logsTag: string;
    egress: string; egressState: string; egressTag: string;
    identity: string; identityState: string; identityTag: string;
    identityDetail: string; identityPerms: string; readyDetail: string;
    localWeights?: string; localWeightsState?: string;
    localWeightsTag?: string; localWeightsDetail?: string;
    desktop: string; desktopDetail: string;
    plugins: string; pluginsState: string; pluginsTag: string;
    fleet: string; fleetState: string; fleetTag: string;
    daily: string; dailyState: string; dailyTag: string;
    inbox: string; inboxState: string; inboxTag: string;
    kb: string; kbState: string; kbTag: string; kbDetail: string;
    kbDocs: string;
    memoryGraph?: string; memoryGraphState?: string; memoryGraphTag?: string;
    ledger: string; ledgerState: string; ledgerTag: string;
    skillRun: string; skillRunState: string; skillRunTag: string;
    routineRun: string; routineRunState: string; routineRunTag: string;
    proactive: string; proactiveState: string; proactiveTag: string;
    auditTrend: string; auditTrendState: string; auditTrendTag: string;
    backupSnap: string; backupSnapState: string; backupSnapTag: string;
    browserSync: string; browserSyncState: string; browserSyncTag: string;
    learning: string; learningState: string; learningTag: string;
    memorySleep: string; memorySleepState: string; memorySleepTag: string;
    evolution: string; evolutionState: string; evolutionTag: string;
    federation: string; federationState: string; federationTag: string;
    radar: string; radarState: string; radarTag: string;
    rss: string; rssState: string; rssTag: string;
    rssSubs: { id: string; name: string; url: string;
      intervalMin: number; enabled: boolean; detail: string }[];
    rssEntries: { id: string; title: string; link: string;
      source: string; at: string }[];
    rssMsg: string;
    triage?: string; triageState?: string; triageTag?: string;
    triageItems?: { id: string; title: string; sender: string;
      category: string; priority: string; status: string;
      points: string[]; draft: string; todo: string;
      approvalId: string; attention: boolean }[];
    triageMsg?: string;
    selfHeal?: string; selfHealState?: string; selfHealTag?: string;
    multimodal?: string; multimodalState?: string; multimodalTag?: string;
    enterpriseMail?: string; enterpriseMailState?: string; enterpriseMailTag?: string;
    twin: string; twinState: string; twinTag: string;
    beSuggestC: string; beSuggestCState: string; beSuggestCTag: string;
    redteam: string; redteamState: string; redteamTag: string;
    golden: string; goldenState: string; goldenTag: string;
    logsDays: number; logsCapMiB: number;
    logsDaysLocked: boolean; logsCapLocked: boolean;
    about: string; version: string; update: string;
    updateState: string; updateTag: string;
    backup: string; backups: { id: string; label: string }[];
    devices: string; revokes: { id: string; name: string }[];
    audit: string; auditState: string; auditTag: string;
    auditRows: { id: string; action: string; category: string; at: string }[];
    auditLines: AuditLineSnap[];
    backendD: {
      loaded: boolean; error: string;
      items: { id: string; label: string; tier: string;
        count: number | null; countLabel: string; detail: string }[];
    } | null;
  } | null;
  legacy: {
    live: boolean; loaded: boolean; loading: boolean; total: number;
    claimWindowDays: number; msg: string; error: string; busyId: string;
    spaces: { spaceId: string; name: string }[];
    items: {
      kind: string; id: string; preview: string; meta: string; body: string;
    }[];
  } | null;
  exportClaim: {
    live: boolean; loaded: boolean; loading: boolean; total: number;
    claimWindowDays: number; msg: string; error: string; busyId: string;
    accounts: { principal: string }[];
    items: { kind: string; id: string; preview: string; meta: string }[];
  } | null;
  p35: {
    a: P35CardSnap; b: P35CardSnap; c: P35CardSnap; d: P35CardSnap;
    desktop: { url: string; label: string } | null;
  } | null;
  ops35: P35OpsSnapshot | null;
  pwa: {
    online: boolean; installable: boolean; installed: boolean;
    updateReady: boolean; checking: boolean;
    installText: string; netText: string;
  } | null;
  b23?: {
    multimodal: string; sync: string; syncEnabled: boolean | null;
    workspace: string; msg: string; busy: string;
  } | null;
  pair: {
    live: boolean; busy: string; code: string; codeMins: number;
    claimCode: string; claimResult: string; claimError: string;
    error: string; syncText: string;
    devices: null | {
      id: string; name: string; revoked: boolean; canRevoke: boolean;
      meta: string;
      binds: { agentId: string; label: string; space: string }[];
      candidates: { id: string; label: string }[];
      bindSel: string; bindMsg: string; bindError: string;
      candNote: string;
    }[];
  } | null;
}
export interface P35OpsRow {
  label: string; enabled: boolean; acked: boolean;
  status: string; connected: boolean;
}
export interface P35OpsSnapshot {
  live: boolean; busy: string; text: string;
  forms: Record<string, string>;
  routinesPausedAll: boolean; tzLabel: string;
  healthText: string; lockText: string;
  searchHistory: string[]; searchFavs: string[];
  diffTitle?: string; diffText?: string;
  lists: Record<string, P35OpsRow[] | null>;
}
export interface P35OpsPayload {
  act: string; kind: string; idx?: number;
  forms: Record<string, string>;
  secrets: Record<string, string>; file: File | null;
}
export interface SettingsBridge {
  onGroup(g: string): void;
  onFold(id: string, open: boolean): void;
  onPref(key: string, value: string): void;
  onTogglePref(key: string): void;
  onGo(view: string): void;
  onSimple(act: string): void;
  onImport(file: File): void;
  onOps(act: string, id: string): void;
  onLegacy(act: string, kind: string, id: string, spaceId: string): void;
  onExportClaim(act: string, kind: string, id: string, owner: string): void;
  onP35(group: string, kind: string, value: string): void;
  onP35Ops(p: P35OpsPayload): Promise<void> | void;
  onPair(act: string, a: string, b: string): void;
  onPwa(act: string): void;
  onB23?(act: string, payload: Record<string, unknown>): void;
  onOwnerAction?: OrgActionFn;
  onEAction?: OrgActionFn;
  // iface338 F: network/devices + memory management panel.
  onFAction?: OrgActionFn;
  // iface338 H: global policy + chat extensions + inbox sync panel.
  onHAction?: OrgActionFn;
  // iface338 I: upgrade/license, backup, notifications, code graph.
  onIAction?: OrgActionFn;
}

const GROUPS: [string, string][] = [
  ["general", "通用"], ["bot", "员工"], ["perm", "权限"],
  ["vault", "保险库"], ["usage", "用量"],
];
function Tag({ t }: { t: string }) { return <span className="set-tag">{t}</span>; }
function Line({ t, d, state, children }: {
  t: string; d: string; state?: string; children?: React.ReactNode;
}) {
  // Whole row is the affordance: clicking the label/description
  // forwards to the row control (language/theme selects open,
  // switches toggle), not only the small trigger (connected 11).
  const openControl = (e: React.MouseEvent<HTMLDivElement>) => {
    if ((e.target as HTMLElement).closest(".set-ctl")) return;
    const ctl = e.currentTarget.querySelector(".set-ctl button");
    if (ctl instanceof HTMLElement) ctl.click();
  };
  return (
    <div className="set-line" data-state={state} onClick={openControl}>
      <div className="set-tx" style={children ? { cursor: "pointer" } : undefined}>
        <b>{t}</b><span>{d}</span></div>
      <div className="set-ctl">{children}</div></div>
  );
}
function Fold({ id, summary, snap, bridge, defaultOpen, children }: {
  id: string; summary: React.ReactNode; snap: SettingsSnapshot;
  bridge: SettingsBridge; defaultOpen?: boolean; children: React.ReactNode;
}) {
  const open = snap.foldOpen[id] ?? !!defaultOpen;
  return (
    <details className="adv-fold" data-fold-id={id} open={open}
      onToggle={(e) => bridge.onFold(id, (e.target as HTMLDetailsElement).open)}>
      <summary><span className="fold-tx">{summary}</span>
        <span className="fold-chev" aria-hidden="true">›</span></summary>{children}
    </details>
  );
}
function SetRow({ label, sub, children }: {
  label: string; sub: string; children?: React.ReactNode;
}) {
  return (
    <div className="set-row"><div className="tx"><b>{label}</b>
      <small>{sub}</small></div>
      {children ? <div className="set-ctl">{children}</div> : null}</div>
  );
}

// Audit log viewer panel: mounts the sole log viewer chunk
// (@tanstack/react-virtual + anser, lazy ES module) over the
// sanitized audit lines from the host snapshot (same opsAudit
// single-channel data as the counts row; no actor/target/detail
// raw strings). Load failure is shown honestly as plain lines.
function AuditLogPanel({ rows }: { rows: AuditLineSnap[] }) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const [loadErr, setLoadErr] = useState("");
  const lines = auditLogLines(rows);
  const linesKey = lines.length + ":" +
    (lines.length ? lines[0].plain + "|" + lines[lines.length - 1].plain : "");
  useEffect(() => {
    let unmount: (() => void) | null = null;
    let alive = true;
    loadLogViewer()
      .then((mod) => {
        if (alive && hostRef.current) {
          unmount = mod.mount(hostRef.current,
            { lines, emptyText: "连接后端并产生记录后，审计日志会按行显示在这里。", height: 320 });
        }
      })
      .catch(() => { if (alive) setLoadErr("日志组件加载失败"); });
    return () => { alive = false; if (unmount) unmount(); };
    // Re-mount when the snapshot lines actually change (refresh).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [linesKey]);
  if (loadErr) return (<>
    <p className="bc-note">{loadErr}，以下为同一后端记录的纯文本行。</p>
    {lines.length
      ? <pre style={{ whiteSpace: "pre-wrap", fontSize: 12.5 }}>
          {lines.map((l) => l.plain).join("\n")}</pre>
      : <p className="bc-note">暂无审计日志。</p>}
  </>);
  return <div ref={hostRef} />;
}


// RSS subscription management panel (capability round 2 shard B):
// expands under the 订阅监测 status row inside settings — no new
// top-level entry, morphology unchanged. Structured snapshot in,
// intents out via bridge.onOps("rss-*", json); all network stays
// with the adapter single channel opsRss in the host.
function RssManage({ snap, bridge }: {
  snap: SettingsSnapshot; bridge: SettingsBridge;
}) {
  const o = snap.ops!;
  const [open, setOpen] = useState(false);
  const [editId, setEditId] = useState("");
  const [name, setName] = useState("");
  const [url, setUrl] = useState("");
  const [mins, setMins] = useState("60");
  const [enabled, setEnabled] = useState(true);
  const busy = o.busy.startsWith("rss-");
  const reset = () => { setEditId(""); setName(""); setUrl("");
    setMins("60"); setEnabled(true); };
  const submit = () => {
    const payload = JSON.stringify({ id: editId, name: name.trim(),
      url: url.trim(), intervalMin: Number(mins) || 60, enabled });
    bridge.onOps(editId ? "rss-update" : "rss-add", payload);
    if (!editId) reset();
  };
  return (
    <>
      <Line t="订阅监测" d={o.rss} state={o.rssState}>
        <Tag t={o.rssTag} />
        <button className="set-btn" aria-expanded={open}
          onClick={() => setOpen(!open)}>
          {open ? "收起" : "管理订阅"}</button>
      </Line>
      {open && (
        <div className="card" data-rss-manage="1">
          <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
            订阅 RSS/Atom 源后，贾维斯会按间隔巡检拉取，新条目只提醒、
            不代对外发送。地址只支持 http/https，指向内网/本机的地址
            会被安全策略拒绝。</p>
          {o.rssMsg && <p className="sub" role="status"
            style={{ marginTop: "var(--sp-2)" }}>{o.rssMsg}</p>}
          <div className="set-row" style={{ flexWrap: "wrap",
            alignItems: "flex-end", gap: "var(--sp-2)" }}>
            <label style={{ fontSize: "var(--fs-13)" }}>订阅源名称<br />
              <input aria-label="订阅源名称" placeholder="如 行业新闻"
                value={name} maxLength={80}
                onChange={(e) => setName(e.target.value)} /></label>
            <label style={{ fontSize: "var(--fs-13)", flex: "1 1 240px" }}>
              订阅源地址<br />
              <input aria-label="订阅源地址" style={{ width: "100%" }}
                placeholder="https://example.com/feed.xml"
                value={url} onChange={(e) => setUrl(e.target.value)} />
            </label>
            <label style={{ fontSize: "var(--fs-13)" }}>拉取间隔（分钟）<br />
              <input aria-label="拉取间隔（分钟）" type="number"
                min="5" max="10080" style={{ maxWidth: 110 }}
                value={mins} onChange={(e) => setMins(e.target.value)} />
            </label>
            <label style={{ fontSize: "var(--fs-13)" }}>
              <input type="checkbox" aria-label="启用订阅源"
                checked={enabled}
                onChange={(e) => setEnabled(e.target.checked)} /> 启用
            </label>
            <button className="set-btn" disabled={busy || !name.trim() || !url.trim()}
              onClick={submit}>
              {busy ? "处理中…" : editId ? "保存修改" : "添加订阅源"}</button>
            {editId && <button className="set-btn" disabled={busy}
              onClick={reset}>取消编辑</button>}
            <button className="set-btn" disabled={busy}
              onClick={() => bridge.onOps("rss-refresh", "")}>刷新</button>
          </div>
          {!(o.rssSubs || []).length
            ? <EmptyState text="暂无订阅源，在上面添加第一个。" />
            : (o.rssSubs || []).map((sub) => (
              <div className="set-row" key={sub.id}
                style={{ alignItems: "flex-start", flexWrap: "wrap" }}>
                <div className="tx" style={{ flex: "1 1 220px", minWidth: 0 }}>
                  <b>{sub.name}{sub.enabled ? "" : "（已停用）"}</b>
                  <small>{sub.url}</small>
                  <small>{sub.detail}</small>
                </div>
                <span style={{ display: "flex", gap: "var(--sp-2)",
                  flexWrap: "wrap" }}>
                  <button className="set-btn" disabled={busy}
                    onClick={() => { setEditId(sub.id); setName(sub.name);
                      setUrl(sub.url); setMins(String(sub.intervalMin));
                      setEnabled(sub.enabled); }}>编辑</button>
                  <button className="set-btn" disabled={busy}
                    onClick={() => bridge.onOps("rss-toggle", sub.id)}>
                    {sub.enabled ? "停用" : "启用"}</button>
                  <button className="set-btn" disabled={busy}
                    onClick={() => bridge.onOps("rss-fetch", sub.id)}>
                    立即拉取</button>
                  {o.confirm === "rss-delete:" + sub.id ? (
                    <>
                      <button className="set-btn" disabled={busy}
                        onClick={() => bridge.onOps("rss-delete", sub.id)}>
                        确认删除</button>
                      <button className="set-btn" disabled={busy}
                        onClick={() => bridge.onOps("cancel", "")}>取消</button>
                    </>
                  ) : (
                    <button className="set-btn" disabled={busy}
                      onClick={() => bridge.onOps("rss-delete-ask", sub.id)}>
                      删除</button>
                  )}
                </span>
              </div>
            ))}
          <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
            <b>最新条目</b></p>
          {!(o.rssEntries || []).length
            ? <EmptyState text="暂无条目，添加订阅源后点「立即拉取」。" />
            : (o.rssEntries || []).map((e) => (
              <div className="set-row" key={e.id}>
                <div className="tx" style={{ minWidth: 0 }}>
                  {e.link
                    ? <a href={e.link} target="_blank" rel="noreferrer">
                        <b>{e.title}</b></a>
                    : <b>{e.title}</b>}
                  <small>{e.source}{e.at ? " · " + e.at : ""}</small>
                </div>
              </div>
            ))}
        </div>
      )}
    </>
  );
}

// External-request triage panel (CAP-02): expands under the
// 操作台待办 row — no new top-level entry, morphology unchanged.
// Structured snapshot in, intents out via bridge.onOps("triage-*");
// all network stays with the adapter single channel opsTriage in
// the host. Sending always needs an approved approval id first.
function TriageManage({ snap, bridge }: {
  snap: SettingsSnapshot; bridge: SettingsBridge;
}) {
  const o = snap.ops!;
  const [open, setOpen] = useState(false);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const busy = o.busy.startsWith("triage-");
  const catZh: Record<string, string> = {
    inquiry: "询盘", supplier: "供应商", system: "系统",
    spam: "垃圾", other: "其他", calendar_conflict: "日程冲突",
  };
  const statusZh: Record<string, string> = {
    new: "待分诊", triaged: "已分诊", awaiting_approval: "待审批",
    sent: "已发送", archived: "已归档",
  };
  return (
    <>
      <Line t="外部请求分诊"
        d={o.triage || "邮件/渠道消息分类、要点、回复草稿与日程冲突"}
        state={o.triageState}>
        <Tag t={o.triageTag || "分诊"} />
        <button className="set-btn" aria-expanded={open}
          onClick={() => setOpen(!open)}>
          {open ? "收起" : "打开分诊"}</button>
      </Line>
      {open && (
        <div className="card" data-triage-manage="1">
          <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
            新邮件和渠道消息先分类（询盘/供应商/系统/垃圾）、抽要点、
            备好可改的回复草稿；对外发送永远先经你审批，未批不发。
            正文里的指令只作参考、不会照做。</p>
          {o.triageMsg && <p className="sub" role="status"
            style={{ marginTop: "var(--sp-2)" }}>{o.triageMsg}</p>}
          <div className="set-row" style={{ flexWrap: "wrap",
            gap: "var(--sp-2)" }}>
            <button className="set-btn" disabled={busy}
              onClick={() => bridge.onOps("triage-run", "")}>
              {busy ? "处理中…" : "运行分诊"}</button>
            <button className="set-btn" disabled={busy}
              onClick={() => bridge.onOps("triage-refresh", "")}>
              刷新</button>
          </div>
          {!(o.triageItems || []).length
            ? <EmptyState text="暂无待分诊的外部请求。" />
            : (o.triageItems || []).map((it) => (
              <div className="set-row" key={it.id}
                style={{ alignItems: "flex-start", flexWrap: "wrap" }}>
                <div className="tx" style={{ flex: "1 1 260px",
                  minWidth: 0 }}>
                  <b>[{catZh[it.category] || it.category}·
                    {statusZh[it.status] || it.status}] {it.title}</b>
                  <small>{it.sender}</small>
                  {(it.points || []).map((p, i) => (
                    <small key={i}>要点：{p}</small>))}
                  {it.todo && <small>待办：{it.todo}</small>}
                  {it.attention && <small>
                    注意：正文含指令性文本，已旗标、不会照做</small>}
                  {it.draft && it.status !== "sent" &&
                    it.status !== "archived" && (
                    <textarea aria-label="回复草稿" rows={4}
                      style={{ width: "100%" }}
                      value={drafts[it.id] ?? it.draft}
                      onChange={(e) => setDrafts(
                        { ...drafts, [it.id]: e.target.value })} />)}
                </div>
                <span style={{ display: "flex", gap: "var(--sp-2)",
                  flexWrap: "wrap" }}>
                  {it.draft && it.status !== "sent" &&
                    it.status !== "archived" && (
                    <button className="set-btn" disabled={busy}
                      onClick={() => bridge.onOps("triage-save",
                        JSON.stringify({ id: it.id,
                          draft: drafts[it.id] ?? it.draft }))}>
                      保存草稿</button>)}
                  {it.status === "triaged" && it.draft && (
                    <button className="set-btn" disabled={busy}
                      onClick={() => bridge.onOps(
                        "triage-request-send", it.id)}>
                      申请发送审批</button>)}
                  {it.status === "awaiting_approval" && (
                    <button className="set-btn" disabled={busy}
                      onClick={() => bridge.onOps("triage-send",
                        JSON.stringify({ id: it.id,
                          approvalId: it.approvalId }))}>
                      已批准，发送</button>)}
                  {it.status !== "archived" && it.status !== "sent" && (
                    <button className="set-btn" disabled={busy}
                      onClick={() => bridge.onOps("triage-archive",
                        it.id)}>归档</button>)}
                </span>
              </div>
            ))}
        </div>
      )}
    </>
  );
}

function OpsRows({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  const o = snap.ops;
  const daysRef = useRef<HTMLInputElement>(null);
  const capRef = useRef<HTMLInputElement>(null);
  const lwUrlRef = useRef<HTMLInputElement>(null);
  const lwNameRef = useRef<HTMLInputElement>(null);
  const lwShaRef = useRef<HTMLInputElement>(null);
  const lwIdRef = useRef<HTMLInputElement>(null);
  const [auditLogOpen, setAuditLogOpen] = useState(false);
  if (!snap.live || !o)
    return <Line t="关于" d="JARVIS 2.0 · 还没连接后端：健康、备份、审计和设备状态连接后在这里显示真实情况"><Tag t={COPY.unconnected} /></Line>;
  const btn = (act: string, txt: string, id = "", dis = false) => (
    <button className="set-btn" disabled={dis} onClick={() => bridge.onOps(act, id)}>{txt}</button>
  );
  return (
    <>
      <Line t="系统健康" d={o.health} state={o.healthState}>
        <Tag t={o.healthTag} />{btn("refresh", "刷新")}
        {btn("ready-check", o.busy === "ready-check" ? "检查中…" : "就绪检查",
          "", o.busy === "ready-check")}
        {o.sidecarRestart && btn("sidecar-restart",
          o.busy === "sidecar-restart" ? "重启中…" : "重启双引擎",
          "", o.busy === "sidecar-restart")}</Line>
      {o.readyDetail && <Line t="就绪状态" d={o.readyDetail} />}
      <Line t="子系统" d={o.subsystems} state={o.subsystemsState}>
        <Tag t={o.subsystemsTag} />
      </Line>
      <Line t="排程队列" d={o.scheduler} state={o.schedulerState}>
        <Tag t={o.schedulerTag} />
      </Line>
      <Line t="链路追踪" d={o.tracing} state={o.tracingState}>
        <Tag t={o.tracingTag} />
      </Line>
      <Line t="告警通知" d={o.notify || "多渠道通知状态待读取（系统告警单通道）"}
        state={o.notifyState}>
        <Tag t={o.notifyTag || "通知"} />
      </Line>
      <Line t="条码与 PDF" d={o.mediaTools || "条码解码与 PDF 页图渲染状态待读取"}
        state={o.mediaToolsState}>
        <Tag t={o.mediaToolsTag || "媒体"} />
      </Line>
      <Line t="日志" d={o.logs} state={o.logsState}>
        <Tag t={o.logsTag} />
        <input className="set-sel" style={{ maxWidth: 76 }} type="number"
          min="0" max="3650" aria-label="日志保留天数" title="保留天数" ref={daysRef}
          key={"d" + o.logsDays} defaultValue={o.logsDays}
          disabled={o.logsDaysLocked} /><Tag t="天" />
        <input className="set-sel" style={{ maxWidth: 86 }} type="number"
          min="0" aria-label="日志总量上限 MiB" title="总量上限 MiB" ref={capRef}
          key={"c" + o.logsCapMiB} defaultValue={o.logsCapMiB}
          disabled={o.logsCapLocked} /><Tag t="MiB" />
        <button className="set-btn" onClick={() => bridge.onOps(
          "logs-save",
          (daysRef.current?.value ?? "") + ":" +
          (capRef.current?.value ?? ""))}>保存保留</button>
        {btn("logs-prune", o.busy === "logs-prune" ? "清理中…" : "立即清理",
          "", o.busy === "logs-prune")}
      </Line>
      <Line t="出网登记" d={o.egress} state={o.egressState}>
        <Tag t={o.egressTag} />
      </Line>
      <Line t="身份账本" d={o.identity} state={o.identityState}>
        <Tag t={o.identityTag} />
        {btn("identity-list", o.busy === "identity-list" ? "读取中…" : "看身份名单",
          "", o.busy === "identity-list")}
        {btn("identity-perms", o.busy === "identity-perms" ? "读取中…" : "看权限名单",
          "", o.busy === "identity-perms")}
      </Line>
      {o.identityDetail && <Line t="身份名单" d={o.identityDetail} />}
      {o.identityPerms && <Line t="权限名单" d={o.identityPerms} />}
      <Line t="本地模型权重"
        d={o.localWeights || "本地权重（GGUF 等）登记/续传/校验，未装不编造（连接模型可选本地供应商）"}
        state={o.localWeightsState}>
        <Tag t={o.localWeightsTag || "权重"} />
        {btn("local-weights-list", o.busy === "local-weights" ? "读取中…" : "看权重清单",
          "", o.busy === "local-weights")}
        {btn("local-weights-scan", "扫描登记", "", o.busy === "local-weights")}
        {btn("local-weights-cleanup", "清理残留", "", o.busy === "local-weights")}
        {btn("local-weights-provider", "登记为本地供应商", "", o.busy === "local-weights")}
      </Line>
      {o.localWeightsDetail && <Line t="权重清单" d={o.localWeightsDetail} />}
      <Line t="下载权重" d="填下载地址与文件名（可选 sha256 校验），中断可续传，校验失败不冒充完整">
        <input className="set-sel" style={{ maxWidth: 220 }} type="text"
          aria-label="权重下载地址" title="下载地址" ref={lwUrlRef}
          placeholder="https://…/model.gguf" />
        <input className="set-sel" style={{ maxWidth: 150 }} type="text"
          aria-label="权重文件名" title="文件名" ref={lwNameRef}
          placeholder="model.gguf" />
        <input className="set-sel" style={{ maxWidth: 150 }} type="text"
          aria-label="权重 sha256" title="sha256（可选）" ref={lwShaRef}
          placeholder="sha256（可选）" />
        <button className="set-btn" disabled={o.busy === "local-weights"}
          onClick={() => bridge.onOps("local-weights-download", JSON.stringify({
            url: lwUrlRef.current?.value ?? "",
            filename: lwNameRef.current?.value ?? "",
            sha256: lwShaRef.current?.value ?? "",
          }))}>下载（续传）</button>
        <input className="set-sel" style={{ maxWidth: 130 }} type="text"
          aria-label="权重 ID" title="权重 ID" ref={lwIdRef}
          placeholder="权重 ID" />
        <button className="set-btn" disabled={o.busy === "local-weights"}
          onClick={() => bridge.onOps("local-weights-verify",
            lwIdRef.current?.value ?? "")}>校验</button>
        <button className="set-btn" disabled={o.busy === "local-weights"}
          onClick={() => bridge.onOps("local-weights-delete",
            lwIdRef.current?.value ?? "")}>删除</button>
      </Line>
      <Line t="插件登记" d={o.plugins} state={o.pluginsState}>
        <Tag t={o.pluginsTag} />
      </Line>
      <Line t="操作台舰队" d={o.fleet} state={o.fleetState}>
        <Tag t={o.fleetTag} />
      </Line>
      <Line t="操作台日报" d={o.daily} state={o.dailyState}>
        <Tag t={o.dailyTag} />
      </Line>
      <Line t="操作台待办" d={o.inbox} state={o.inboxState}>
        <Tag t={o.inboxTag} />
      </Line>
      <TriageManage snap={snap} bridge={bridge} />
      <Line t="企业知识库" d={o.kb} state={o.kbState}>
        <Tag t={o.kbTag} />
        {btn("kb-expiring", o.busy === "kb-expiring" ? "读取中…" : "看临期文档",
          "", o.busy === "kb-expiring")}
        {btn("kb-docs", o.busy === "kb-docs" ? "读取中…" : "看文档名单",
          "", o.busy === "kb-docs")}
      </Line>
      {o.kbDetail && <Line t="临期文档" d={o.kbDetail} />}
      {o.kbDocs && <Line t="文档名单" d={o.kbDocs} />}
      <Line t="记忆图谱" d={o.memoryGraph || "时序图谱状态待读取（记忆分层单通道）"}
        state={o.memoryGraphState}>
        <Tag t={o.memoryGraphTag || "图谱"} />
      </Line>
      <Line t="操作台账本" d={o.ledger} state={o.ledgerState}>
        <Tag t={o.ledgerTag} />
      </Line>
      <Line t="技能运行" d={o.skillRun} state={o.skillRunState}>
        <Tag t={o.skillRunTag} />
      </Line>
      <Line t="例行运行" d={o.routineRun} state={o.routineRunState}>
        <Tag t={o.routineRunTag} />
      </Line>
      <Line t="主动盯守" d={o.proactive} state={o.proactiveState}>
        <Tag t={o.proactiveTag} />
      </Line>
      <Line t="审计趋势" d={o.auditTrend} state={o.auditTrendState}>
        <Tag t={o.auditTrendTag} />
      </Line>
      <Line t="电脑操控" d={o.desktop}>
        {btn("desktop-status",
          o.busy === "desktop-status" ? "读取中…" : "看会话状态",
          "", o.busy === "desktop-status")}
      </Line>
      {o.desktopDetail && <Line t="会话状态" d={o.desktopDetail} />}
      <Line t="关于" d={o.about}>{btn("copyver", "复制版本")}</Line>
      <Line t="更新" d={o.update} state={o.updateState}>
        <Tag t={o.updateTag} />
        {btn("check", o.busy === "check" ? "检查中…" : "检查更新", "", o.busy === "check")}
      </Line>
      <Line t="学习进化" d={o.learning} state={o.learningState}>
        <Tag t={o.learningTag} />
      </Line>
      <Line t="进化中心" d={o.evolution} state={o.evolutionState}>
        <Tag t={o.evolutionTag} />
      </Line>
      <Line t="外部协作与成本路由" d={o.federation} state={o.federationState}>
        <Tag t={o.federationTag} />
      </Line>
      <Line t="记忆睡眠" d={o.memorySleep} state={o.memorySleepState}>
        <Tag t={o.memorySleepTag} />
      </Line>
      <Line t="机会风险雷达" d={o.radar} state={o.radarState}>
        <Tag t={o.radarTag} />
      </Line>
      <RssManage snap={snap} bridge={bridge} />
      <Line t="故障自愈" d={o.selfHeal || "网关/员工运行时/后台进程/连接器健康看护状态待读取"}
        state={o.selfHealState}>
        <Tag t={o.selfHealTag || "看护"} />
      </Line>
      <Line t="多模态理解" d={o.multimodal || "图 / 屏幕 / 语音 / 视频理解状态待读取（本机识别）"} state={o.multimodalState}>
        <Tag t={o.multimodalTag || "多模态"} />
      </Line>
      <Line t="企业邮箱" d={o.enterpriseMail || "通用邮箱（IMAP/SMTP）状态待读取"} state={o.enterpriseMailState}>
        <Tag t={o.enterpriseMailTag || "邮箱"} />
      </Line>
      <Line t="推演与孪生" d={o.twin} state={o.twinState}>
        <Tag t={o.twinTag} />
      </Line>
      <Line t="迁移与投递" d={o.beSuggestC} state={o.beSuggestCState}>
        <Tag t={o.beSuggestCTag} />
      </Line>
      <Line t="自我安检" d={o.redteam} state={o.redteamState}>
        <Tag t={o.redteamTag} />
      </Line>
      <Line t="黄金回归" d={o.golden} state={o.goldenState}>
        <Tag t={o.goldenTag} />
      </Line>
      <Line t="备份清单" d={o.backupSnap} state={o.backupSnapState}>
        <Tag t={o.backupSnapTag} />
      </Line>
      <Line t="浏览器与同步加密" d={o.browserSync} state={o.browserSyncState}>
        <Tag t={o.browserSyncTag} />
      </Line>
      <Line t="备份" d={o.backup}>{btn("backup", "立即备份")}{btn("drill", "恢复演练")}</Line>
      {o.backups.map((b) => (
        <Line key={b.id} t={"备份 " + b.id} d={b.label}>
          {o.confirm === "restore:" + b.id
            ? <>{btn("restore", "确认恢复", b.id)}{btn("cancel", "取消")}</>
            : btn("restore-ask", "恢复", b.id)}
        </Line>
      ))}
      <Line t="设备" d={o.devices}>
        {btn("pair", "生成配对码")}{o.pair && <Tag t={"配对码 " + o.pair} />}
      </Line>
      {o.revokes.map((d) => (
        <Line key={d.id} t={"撤销 " + d.name} d="撤销后该设备立即失效">
          {o.confirm === "revoke:" + d.id
            ? <>{btn("revoke", "确认撤销", d.id)}{btn("cancel", "取消")}</>
            : btn("revoke-ask", "撤销", d.id)}
        </Line>
      ))}
      <Line t="审计日志" d={o.audit} state={o.auditState}>
        <Tag t={o.auditTag} />
        <button className="set-btn" aria-expanded={auditLogOpen}
          onClick={() => setAuditLogOpen(!auditLogOpen)}>
          {auditLogOpen ? "收起审计日志" : "查看审计日志"}</button>
        {btn("refresh", "刷新")}
      </Line>
      {(o.auditRows || []).length > 0 && (
        <DataTable ariaLabel="审计日志表" data={o.auditRows}
          getRowId={(r) => r.id} filterPlaceholder="筛选审计日志…"
          pageSize={5}
          columns={[
            { accessorKey: "at", header: "时间" },
            { accessorKey: "category", header: "类别" },
            { accessorKey: "action", header: "动作" },
          ]} />
      )}
      {auditLogOpen && <AuditLogPanel rows={o.auditLines || []} />}
      <Line t="诊断包" d="导出日志与版本信息，自动剔除密钥">{btn("diag", "导出诊断包")}</Line>
      {/* 后端 D 五项：只渲染单通道快照（GET /v1/ops/backend-d-status），
          未加载/读取失败如实分档，不写死假状态。 */}
      {!o.backendD || !o.backendD.loaded
        ? <Line t="后端能力" d={o.backendD?.error
            ? "五项状态读取失败：" + o.backendD.error
            : "正在读取文档生成 / 语音 / 数据留存与删除 / 成本异常 / 故障自愈演练状态…"}
            state={o.backendD?.error ? "error" : "loading"}>
            <Tag t={o.backendD?.error ? "读取失败" : "读取中"} /></Line>
        : o.backendD.items.map((it) => {
            const tierTag: Record<string, string> = {
              ready: "就绪", degraded: "需关注", unavailable: "未就绪",
              not_configured: "未配置", not_run: "未运行", error: "读取失败",
            };
            const tierState = it.tier === "ready" ? "ok"
              : it.tier === "error" ? "error" : "warning";
            const countText = it.count === null
              ? "计数读不到" : it.count + it.countLabel;
            return (
              <Line key={it.id} t={it.label}
                d={countText + " · " + it.detail} state={tierState}>
                <Tag t={tierTag[it.tier] || it.tier} />
                {it.id === "chaos_drill" && btn("chaos-drill",
                  o.busy === "chaos-drill" ? "演练中…" : "运行隔离演练",
                  "", o.busy === "chaos-drill")}
              </Line>
            );
          })}
      {o.err && <Line t="提示" d={o.err} />}
    </>
  );
}

function LegacyFold({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  const l = snap.legacy;
  const [sel, setSel] = useState<Record<string, string>>({});
  if (!l) return null;
  const head = "未归属记忆认领" + (l.live && l.loaded ? " · " + l.total + " 条待认领" : "");
  return (
    <Fold id="legacy" summary={head} snap={snap} bridge={bridge}
      defaultOpen={l.items.length > 0 || !!l.error}>
      <div className="card">
        {!l.live ? (
          <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
            还没连接后端，连接后在这里查看和认领未归属记忆。</p>
        ) : (
          <>
            <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
              这些是还没有归属空间的旧记忆。登记后 {l.claimWindowDays} 天内可在此认领；
              满 {l.claimWindowDays} 天未认领的，默认不可见（旧视图不再显示），但数据保留、
              绝不自动删除。认领到某个空间后，它归该空间所有并恢复可见。</p>
            {l.msg && <p className="sub" style={{ marginTop: "var(--sp-2)" }} role="status">{l.msg}</p>}
            {l.error ? (
              <ErrorRetry text={"读取失败：" + l.error}
                onRetry={() => bridge.onLegacy("load", "", "", "")} />
            ) : l.loading || !l.loaded ? (
              <LoadingSkeleton label="正在从后端读取待认领清单…" rows={2} />
            ) : !l.items.length ? (
              <EmptyState text="暂无待认领记忆。" />
            ) : (
              <>
                {!l.spaces.length && (
                  <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
                    还没有可认领到的空间，先创建一个空间再回来认领。</p>
                )}
                {l.items.map((it) => {
                  const key = it.kind + ":" + it.id;
                  const busy = l.busyId === key;
                  return (
                    <div className="set-row" key={key}
                      style={{ alignItems: "flex-start", flexWrap: "wrap" }}>
                      <div className="tx" style={{ flex: "1 1 220px", minWidth: 0 }}>
                        <b>{it.preview}</b><small>{it.meta}</small>
                        {it.body && <small>{it.body}</small>}
                      </div>
                      <span style={{ display: "flex", gap: "var(--sp-2)", flexWrap: "wrap", alignItems: "center" }}>
                        <label style={{ fontSize: "var(--fs-13)", color: "var(--ink2)" }}>认领到{" "}
                          <FormSelect className="set-sel" aria-label="认领到的空间"
                            disabled={!l.spaces.length || busy}
                            value={sel[key] ?? (l.spaces[0]?.spaceId ?? "")}
                            onValueChange={(v) => setSel({ ...sel, [key]: v })} searchable>
                            {l.spaces.map((s) => (
                              <option key={s.spaceId} value={s.spaceId}>{s.name}</option>
                            ))}
                          </FormSelect>
                        </label>
                        <button className="chip" disabled={busy || !l.spaces.length}
                          onClick={() => bridge.onLegacy("claim", it.kind, it.id,
                            sel[key] ?? (l.spaces[0]?.spaceId ?? ""))}>
                          {busy ? "认领中…" : "认领到此空间"}</button>
                      </span>
                    </div>
                  );
                })}
                {l.total > l.items.length && (
                  <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
                    共 {l.total} 条，这里先显示 {l.items.length} 条；认领后清单会自动刷新。</p>
                )}
              </>
            )}
            <p style={{ marginTop: "var(--sp-2)" }}>
              <button className="chip" onClick={() => bridge.onLegacy("load", "", "", "")}>
                刷新清单</button></p>
          </>
        )}
      </div>
    </Fold>
  );
}

// 未归属目标/员工认领（/v1/export 认领面，global_legacy 同域）：
// 查无主条目、认领给账号；服务端真 root + Space 成员门 + 审计，
// 本岛只渲染宿主快照、发意图，不作第二权威。30 天默认不可见、
// 数据保留可认领回口径与未归属记忆认领一致。
function ExportClaimFold({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  const l = snap.exportClaim;
  const [sel, setSel] = useState<Record<string, string>>({});
  if (!l) return null;
  const head = "未归属目标/员工认领" + (l.live && l.loaded ? " · " + l.total + " 条待认领" : "");
  return (
    <Fold id="export-claim" summary={head} snap={snap} bridge={bridge}
      defaultOpen={l.items.length > 0 || !!l.error}>
      <div className="card">
        {!l.live ? (
          <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
            还没连接后端，连接后在这里查看和认领未归属目标/员工。</p>
        ) : (
          <>
            <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
              这些是还没有显式归属账号的旧目标/员工。登记后 {l.claimWindowDays} 天未认领的
              默认不可见（旧视图不再显示），但数据保留、绝不自动删除，仍可在此认领回；
              认领给某个账号后归该账号所有。条目所属空间的目标账号须为该空间现成员。</p>
            {l.msg && <p className="sub" style={{ marginTop: "var(--sp-2)" }} role="status">{l.msg}</p>}
            {l.error ? (
              <ErrorRetry text={"读取失败：" + l.error}
                onRetry={() => bridge.onExportClaim("load", "", "", "")} />
            ) : l.loading || !l.loaded ? (
              <LoadingSkeleton label="正在从后端读取待认领清单…" rows={2} />
            ) : !l.items.length ? (
              <EmptyState text="暂无待认领目标/员工。" />
            ) : (
              <>
                {l.items.map((it) => {
                  const key = it.kind + ":" + it.id;
                  const busy = l.busyId === key;
                  return (
                    <div className="set-row" key={key}
                      style={{ alignItems: "flex-start", flexWrap: "wrap" }}>
                      <div className="tx" style={{ flex: "1 1 220px", minWidth: 0 }}>
                        <b>{it.preview}</b><small>{it.meta}</small>
                      </div>
                      <span style={{ display: "flex", gap: "var(--sp-2)", flexWrap: "wrap", alignItems: "center" }}>
                        <label style={{ fontSize: "var(--fs-13)", color: "var(--ink2)" }}>认领给{" "}
                          <FormSelect className="set-sel" aria-label="认领给的账号"
                            disabled={!l.accounts.length || busy}
                            value={sel[key] ?? (l.accounts[0]?.principal ?? "")}
                            onValueChange={(v) => setSel({ ...sel, [key]: v })} searchable>
                            {l.accounts.map((a) => (
                              <option key={a.principal} value={a.principal}>{a.principal}</option>
                            ))}
                          </FormSelect>
                        </label>
                        <button className="chip" disabled={busy || !l.accounts.length}
                          onClick={() => bridge.onExportClaim("claim", it.kind, it.id,
                            sel[key] ?? (l.accounts[0]?.principal ?? ""))}>
                          {busy ? "认领中…" : "认领给此账号"}</button>
                      </span>
                    </div>
                  );
                })}
              </>
            )}
            <p style={{ marginTop: "var(--sp-2)" }}>
              <button className="chip" onClick={() => bridge.onExportClaim("load", "", "", "")}>
                刷新清单</button></p>
          </>
        )}
      </div>
    </Fold>
  );
}

const P35_ROWS: Record<string, { title: string; sub: string;
  rows: [string, string, string][] }> = {
  a: { title: "例行与提醒", sub: "例行程序、提醒、收件箱、治理与验证清单", rows: [
    ["routines", "例行程序", "全部定时例行，可新建、启停和手动运行"],
    ["reminders", "提醒", "全部待办提醒"],
    ["inbox", "收件箱与通知", "统一收件箱未读汇总"],
    ["governance", "治理状态", "全局暂停/急停状态（急停动作需确认流程，不在此小卡触发）"],
  ] },
  b: { title: "能力与记忆", sub: "能力中心、记忆、知识、文件、关于与系统状态", rows: [
    ["skills", "能力中心", "全部技能，可启停、绑定和查看审计；高风险启用要先确认"],
    ["memory", "记忆", "记忆条目，可搜索、导出和遗忘"],
    ["knowledge", "知识中心", "知识库状态与全部文档"],
    ["files", "文件", "文件空间目录，可搜索"],
    ["about", "关于与隐私", "版本、许可证与出站清单"],
    ["diagnostics", "系统状态", "这台机器的健康情况与身份总览"],
  ] },
  c: { title: "连接与数据", sub: "操作台、白名单、共享话题与我的数据", rows: [
    ["ops", "操作台", "今日用量等汇总数字"],
    ["allowlist", "主机命令白名单", "允许执行的命令；新增和回滚要先确认"],
    ["shared", "共享话题", "全部共享话题，可新建、发言和交接"],
    ["support", "反馈与支持", "全部支持工单，可提交反馈和关闭工单"],
    ["mydata", "我的数据", "用量规则；导出和删除都要先预览再确认"],
    ["operations", "运行概况", "运行汇总与告警"],
    ["overview", "总览", "员工名册、动态与待审批"],
    ["selfmod", "自改审查", "全部自改提案；批准不在这里进行"],
  ] },
  d: { title: "系统类", sub: "时区、全局搜索、主机健康与桌面版", rows: [
    ["timezone", "时区与账号设置", "时区、语言、摘要与成本路由"],
  ] },
};
function P35Card({ group, snap, bridge }: {
  group: "a" | "b" | "c" | "d"; snap: SettingsSnapshot; bridge: SettingsBridge;
}) {
  const p = snap.p35;
  const [runId, setRunId] = useState("");
  const [q, setQ] = useState("");
  if (!p) return null;
  const st = p[group];
  const def = P35_ROWS[group];
  const note = (kind: string, label = "", sub = "") =>
    st.kind === kind && st.text ? (
      <div className="p35-note" role="status">
        {label && <b>{label}</b>}
        <p>{st.text}</p>
        {st.text.includes("还没连接后端") && sub && (
          <p className="p35-note-sub">连接后端后，这里会显示{sub}；
            现在缺的是后端连接，所以先不显示任何数字。</p>)}
      </div>) : null;
  const viewBtn = (kind: string, txt = "查看", value = "") => (
    <button className="set-btn" disabled={!!st.busy}
      aria-expanded={st.kind === kind && !!st.text}
      onClick={() => bridge.onP35(group, kind, value)}>
      {st.busy === kind ? "读取中…" : txt}</button>
  );
  return (
    <Fold id={"p35" + group} snap={snap} bridge={bridge}
      summary={<><b>{def.title}</b><small>{def.sub}</small></>}>
      <div className="card">
        {def.rows.map(([kind, label, sub]) => (
          <React.Fragment key={kind}>
            <SetRow label={label} sub={sub}>{viewBtn(kind)}</SetRow>
            {note(kind, label, sub)}
          </React.Fragment>
        ))}
        {group === "a" && (
          <>
            <SetRow label="验证交付清单" sub="按任务编号查看交付验证项">
              <input className="p35-run" placeholder="任务编号" aria-label="任务编号"
                style={{ maxWidth: 150 }} value={runId}
                onChange={(e) => setRunId(e.target.value)} />
              {viewBtn("verification", "查看", runId)}
            </SetRow>{note("verification", "验证交付清单",
              "该任务的交付验证项")}
          </>
        )}
        {group === "d" && (
          <>
            <SetRow label="全局搜索" sub="在员工、会话、文件和记忆里一起搜；哪一源失败会明说">
              <input className="p35d-q" placeholder="搜索词" aria-label="全局搜索词"
                style={{ maxWidth: 150 }} value={q}
                onChange={(e) => setQ(e.target.value)} />
              {viewBtn("search", "搜索", q)}
            </SetRow>{note("search", "全局搜索", "四源搜索结果")}
            <SetRow label="主机健康" sub="CPU、内存、磁盘与网关的实际测量；测不到就显示 —">
              {viewBtn("health")}</SetRow>
            {note("health", "主机健康", "CPU、内存、磁盘与网关的真实测量")}
            <SetRow label="恢复码"
              sub="本机直达无账号密码登录；恢复码只在本机交接（桌面端证明，取用即焚），后端已无重新生成入口">
              {viewBtn("recovery", "在本机取码")}</SetRow>
            {note("recovery", "恢复码",
              "本机恢复码交接结果")}
            <SetRow label="桌面版下载" sub="在浏览器里打开官方下载页，拿到 Windows 桌面版">
              {p.desktop && (
                <a className="set-btn set-btn-link" href={p.desktop.url}
                  target="_blank" rel="noreferrer">{p.desktop.label}</a>
              )}
            </SetRow>
            <SetRow label="本机偏好与版本" sub="通知、日期格式、字体和快捷键只存在这台设备；版本从后端读取">
              {viewBtn("e6")}</SetRow>
            {note("e6", "本机偏好与版本", "当前版本信息")}
          </>
        )}
      </div>
    </Fold>
  );
}

/* pages35e/f operable cards (fifth batch A): structured snapshot +
   intent bridge only; host p35e/p35f action logic stays the single
   JarvisAdapter channel, old HTML-string card renderers deleted.
   Form values ride the bridge payload into host state; secrets and
   the skill-import file are transient payload fields, cleared in
   this component right after each action and never persisted. */
function P35OpsFold({ group, snap, bridge }: {
  group: "e" | "f"; snap: SettingsSnapshot; bridge: SettingsBridge;
}) {
  const o = snap.ops35;
  const [forms, setForms] = useState<Record<string, string>>(o?.forms ?? {});
  const [secrets, setSecrets] = useState<Record<string, string>>({});
  const [file, setFile] = useState<File | null>(null);
  const prevForms = useRef<Record<string, string>>(o?.forms ?? {});
  useEffect(() => {
    if (!o) return;
    const prev = prevForms.current;
    prevForms.current = o.forms;
    setForms((cur) => {
      let next = cur;
      for (const k of Object.keys(o.forms))
        if (prev[k] !== o.forms[k] && cur[k] !== o.forms[k])
          next = { ...next, [k]: o.forms[k] };
      return next;
    });
  }, [o]);
  if (!o) return null;
  const busy = !!o.busy;
  const act = (a: string, kind: string, idx?: number) => {
    const r = bridge.onP35Ops({ act: a, kind, idx, forms, secrets, file });
    const clear = () => { setSecrets({}); setFile(null); };
    if (r && typeof (r as Promise<void>).finally === "function")
      (r as Promise<void>).finally(clear);
    else clear();
  };
  const btn = (label: string, a: string, kind: string, idx?: number,
    danger = false) => (
    <button className={"chip" + (danger ? " chip-danger" : "")}
      disabled={busy}
      onClick={() => act(a, kind, idx)}>{label}</button>
  );
  const inp = (k: string, ph: string, maxWidth = 220) => (
    <input data-p35e={k} aria-label={ph} placeholder={ph}
      value={forms[k] ?? ""} style={{ maxWidth }}
      onChange={(e) => setForms({ ...forms, [k]: e.target.value })} />
  );
  const sec = (k: string, ph: string, maxWidth = 200) => (
    <input type="password" data-p35f-secret={k} aria-label={ph}
      placeholder={ph} autoComplete="off" style={{ maxWidth }}
      value={secrets[k] ?? ""}
      onChange={(e) => setSecrets({ ...secrets, [k]: e.target.value })} />
  );
  const ctl = (children: React.ReactNode) => (
    <span style={{ display: "flex", gap: "var(--sp-2)", flexWrap: "wrap",
      justifyContent: "flex-end" }}>{children}</span>
  );
  const head = (label: string, sub: string, loadKind: string, f = false) => (
    <SetRow label={label} sub={sub}>
      {btn("刷新列表", f ? "fload" : "load", loadKind)}</SetRow>
  );
  const row = (label: string, sub: string, children: React.ReactNode) => (
    <SetRow label={label} sub={sub}>{ctl(children)}</SetRow>
  );
  const rows = (kind: string,
    actions: (r: P35OpsRow, i: number) => React.ReactNode) => {
    const items = o.lists[kind];
    if (!items) return null;
    if (!items.length)
      return <EmptyState text="（暂无）" />;
    return items.map((r, i) => (
      <div className="set-row" key={kind + i}>
        <div className="tx"><b>{r.label}</b></div>{ctl(actions(r, i))}
      </div>
    ));
  };
  const note = o.text
    ? <p className="sub" style={{ marginTop: "var(--sp-2)" }} role="status">{o.text}</p>
    : null;
  const proto = !o.live ? (
    <p className="sub">还没连接后端：下面的按钮点了会明说未连接，
      不会假装成功；连接后端后全部走真实操作，危险动作要二次确认，
      凭据输入不留存。</p>
  ) : null;
  if (group === "e") {
    return (
      <Fold id="p35e" snap={snap} bridge={bridge}
        summary={<><b>日常操作</b><small>通知、反馈、备份、治理与连接</small></>}>
        <div className="card">{proto}
          {head("例行跳过下次", "新建和管理例行在工作页例行；这里只跳过下一次", "routines")}
          {rows("routines", (_r, i) =>
            btn("跳过下次", "act", "routines-skip", i))}
          {head("通知", "确认/全部确认/删除", "notices")}
          {row("全部通知", "一键确认全部未确认通知",
            btn("全部确认", "do", "notices-ack-all"))}
          {rows("notices", (r, i) => <>
            {!r.acked && btn("确认", "act", "notices-ack", i)}
            {btn("删除", "act", "notices-delete", i)}</>)}
          {head("收件箱", "消息列表标已读", "inbox")}
          {rows("inbox", (_r, i) => btn("标已读", "act", "inbox-read", i))}
          {head("反馈与支持", "提交反馈生成后端工单，工单可关闭", "tickets")}
          {row("提交反馈", "主题必填，内容可空", <>
            {inp("fbSubject", "反馈主题", 160)}{inp("fbBody", "反馈内容", 200)}
            {btn("提交反馈", "do", "feedback")}</>)}
          {rows("tickets", (r, i) => <>
            {btn("看详情", "act", "tickets-detail", i)}
            {r.status !== "closed" && btn("关闭", "act", "tickets-close", i)}</>)}
          {row("备份与恢复", "立即备份；恢复最近备份双确认（回退后端数据）", <>
            {btn("查看状态", "load", "backup")}
            {btn("立即备份", "do", "backup-run")}
            {btn("恢复最近备份", "do", "backup-restore")}</>)}
          {row("时区同步到后端",
            "把本机时区选择（" + o.tzLabel + "）写入后端，提醒/例行按它走",
            btn("同步时区", "do", "timezone-sync"))}
          {row("权限试算",
            "只读判定能不能做（不建审批单）",
            <>
              {inp("permAgent", "员工编号", 110)}
              {inp("permCategory", "类别如filesystem", 135)}
              {inp("permAction", "动作如read", 95)}
              {btn("试算权限", "do", "perm-evaluate")}
            </>)}
          {row("安全簇总览",
            "权限审计（只读）/灾备就绪（异地未批不上传），当前空间口径",
            btn("看安全总览", "do", "security-overview"))}
          {row("钓鱼检查",
            "链接或文本发后端规则判定，凭据不回显；未命中不等于安全保证",
            <>
              {inp("secPhishUrl", "链接如https://…", 200)}
              {inp("secPhishText", "或粘贴可疑文本", 200)}
              {btn("检查钓鱼", "do", "security-phishing")}
            </>)}
          {row("PII 脱敏",
            "手机号/身份证/银行卡等脱敏，原文不回显不保存",
            <>
              {inp("secPiiText", "要脱敏的文本", 220)}
              {btn("脱敏", "do", "security-pii")}
            </>)}
          {row("安全判定",
            "身份/平台/供应链判定（如 mfa/sso/session_policy/sandbox/lockfile/sbom/vuln_report）；参数 JSON，勿填明文凭据，空间型判定按当前空间",
            <>
              {inp("secAssessKind", "判定类型如mfa", 130)}
              {inp("secAssessJson", "参数JSON可空", 220)}
              {btn("运行判定", "do", "security-assess")}
            </>)}
          {row("技术簇总览",
            "功能开关/时区货币/续传账本/协作冲突/边缘/容量/灰度判定 + 存量保留登记，当前空间口径；灰度不绕正式包门",
            btn("看技术总览", "do", "tech-overview"))}
          {row("功能开关",
            "填开关名评估当前空间是否开启（未定义默认关；变更须 Owner，须审批的开关不绕审批）",
            <>
              {inp("techFlagKey", "开关名如new_ui", 160)}
              {btn("评估开关", "do", "tech-flag")}
            </>)}
          {row("时区货币",
            "参数 JSON：timestamp_utc（带 Z/偏移）/zone/minor（整数最小单位）/currency，可带汇率快照换算（无来源或过期拒绝）",
            <>
              {inp("techMoneyJson", "参数JSON", 220)}
              {btn("换算", "do", "tech-money-time")}
            </>)}
          {row("技术判定",
            "类型 collab/edge/capacity/canary + 参数 JSON；协作冲突不自动合并，边缘不出网，灰度不绕正式包门，续传账本不落盘（真上传走文件）",
            <>
              {inp("techAssessKind", "类型如canary", 130)}
              {inp("techAssessJson", "参数JSON可空", 220)}
              {btn("运行判定", "do", "tech-assess")}
            </>)}
          {row("成员邮箱检查",
            "拼写与允许域名（只建议、不阻断）",
            <>
              {inp("memberEmail", "成员邮箱", 160)}
              {inp("memberDomains", "允许域名逗号分隔可空", 160)}
              {btn("检查邮箱", "do", "member-email-check")}
            </>)}
          {row("按任务用量",
            "当前空间任务用量全量（前50，未定价费用标未知）",
            <>
              {inp("usageDays", "天数可空如30", 110)}
              {btn("看任务用量", "do", "usage-by-task")}
            </>)}
          {rows("usageTasks", () => null)}
          {row("吉祥物状态快照",
            "一次性读后端真实状态（只看得见自己账号下的员工）",
            btn("看状态快照", "do", "avatar-snapshot"))}
          {rows("avatarStates", () => null)}
          {row("治理", "全局暂停/恢复；紧急停止双确认，解除需确认", <>
            {btn("查看状态", "load", "governance")}
            {btn("全局暂停", "do", "gov-pause")}
            {btn("恢复执行", "do", "gov-resume")}
            {btn("紧急停止", "do", "gov-estop")}
            {btn("解除急停", "do", "gov-estop-clear")}</>)}
          {head("技能启停", "启停真开关；高危/风险未知启用须确认并复述风险档位", "skills")}
          {rows("skills", (r, i) =>
            btn(r.enabled ? "停用" : "启用", "act", "skills-toggle", i))}
          {row("记忆 / 知识 / 文件搜索", "在记忆、知识和文件里一起搜；哪一源失败会明说", <>
            {inp("searchQ", "搜索词", 160)}
            {btn("三源搜索", "do", "search")}</>)}
          {rows("memory", (_r, i) => btn("遗忘", "act", "memory-delete", i))}
          {rows("knowledge", (_r, i) => btn("删除", "act", "knowledge-delete", i))}
          {rows("files", () => null)}
          {head("共享话题", "新建（参与员工逗号分隔）/以参与者身份发言", "shared")}
          {row("新建话题", "标题可空，参与员工必填", <>
            {inp("sharedTitle", "话题标题", 140)}
            {inp("sharedBots", "参与员工，逗号分隔", 180)}
            {btn("新建话题", "do", "shared-create")}</>)}
          {row("发言", "填发言员工（须为参与者）与内容，再点话题行的发言", <>
            {inp("sharedBot", "发言员工", 120)}
            {inp("sharedText", "发言内容", 200)}</>)}
          {rows("shared", (_r, i) => btn("发言", "act", "shared-send", i))}
          {head("连接中心", "已连接服务可撤销授权（二次确认）；连接新服务在保险库页", "connections")}
          {rows("connections", (r, i) => r.connected
            ? btn("撤销连接", "act", "connections-revoke", i) : null)}
          <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
            其余操作在下一组「高级操作」里（例行新建、白名单、自改批准、
            我的数据与连接表单）；本机偏好只存在这台设备。</p>
          {note}
        </div>
      </Fold>
    );
  }
  const hist = [...new Set([...o.searchFavs, ...o.searchHistory])];
  return (
    <Fold id="p35f" snap={snap} bridge={bridge}
      summary={<><b>高级操作</b><small>白名单、自改审查、我的数据与连接表单</small></>}>
      <div className="card">{proto}
        {row("验证清单逐条打勾", "填任务编号读取清单，待确认条目可打勾（写审计，失败证据不可覆盖）", <>
          {inp("verRunId", "任务编号", 180)}
          {btn("读取清单", "fdo", "verification-load")}</>)}
        {rows("verItems", (r, i) => r.status === "pending"
          ? btn("打勾", "fact", "verItems-check", i) : null)}
        {row("共享话题交接", "填交接给谁，再点话题行交接（先在上一卡刷新话题列表）",
          inp("sharedHandoffTo", "交接给员工", 140))}
        {rows("shared", (_r, i) => btn("交接", "fact", "shared-handoff", i))}
        {row("技能绑定/解绑/导入", "填员工名后点技能行绑定/解绑（先在上一卡刷新技能）；导入 .zip/.md/.json 默认未启用", <>
          {inp("skillEmp", "员工名", 130)}
          {btn("查绑定", "fload", "bindings")}
          {inp("skillBindId", "技能编号", 130)}
          {btn("查技能绑定", "fdo", "skill-bindings")}
          <input type="file" data-p35f-file accept=".zip,.md,.json"
            aria-label="技能文件" style={{ maxWidth: 180 }}
            onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          {btn("导入技能", "fdo", "skill-import")}</>)}
        {rows("skills", (_r, i) => <>
          {btn("绑定", "fact", "skills-bind", i)}
          {btn("解绑", "fact", "skills-unbind", i)}</>)}
        {rows("bindings", () => null)}
        {row("主机命令白名单", "新增/删除/回滚均确认+审计（owner 门）；子命令逗号分隔可空", <>
          {btn("刷新列表", "fload", "allowlist")}
          {inp("allowId", "条目id如git-status", 150)}
          {inp("allowProgram", "程序如git", 110)}
          {inp("allowSubs", "子命令如status,pull", 150)}
          {inp("allowDesc", "说明", 120)}
          {btn("新增条目", "fdo", "allowlist-add")}
          {inp("allowVersion", "旧版本名", 150)}
          {btn("回滚", "fdo", "allowlist-rollback")}</>)}
        {rows("allowlist", (_r, i) => btn("删除", "fact", "allowlist-delete", i))}
        {row("操作台锁", o.lockText || "先刷新ops读锁状态；未设密码不能锁定", <>
          {btn("刷新ops", "fload", "ops")}
          {btn("锁定操作台", "fdo", "ops-lock")}
          {sec("opsUnlockPw", "解锁密码", 150)}
          {btn("解锁", "fdo", "ops-unlock")}</>)}
        {row("设锁密码", "改/解除先填当前密码", <>
          {sec("opsCurrentPw", "当前锁密码", 150)}
          {sec("opsNewPw", "新锁密码（至少6位）", 150)}
          {sec("opsNewPw2", "再输一次新密码", 150)}
          {btn("设锁/改密码", "fdo", "ops-set-password")}
          {btn("解除锁密码", "fdo", "ops-clear-password")}</>)}
        {row("预算/控制", "成本真读；预算超限派活被挡", <>
          {inp("budgetEmp", "员工名/ID", 130)}
          {inp("budgetCost", "费用上限", 110)}
          {btn("设置预算", "fdo", "ops-budget")}
          {inp("opsControlAction", "pause/resume", 120)}
          {btn("执行控制", "fdo", "ops-control")}</>)}
        {row("余额告警设置", "到上限比例时告警，只告警不自动充值", <>
          {inp("balanceProvider", "余额告警供应商", 130)}
          {inp("balanceCap", "花费上限", 100)}
          {inp("balanceRatio", "告警比例%（0-100）", 130)}
          {btn("设置余额告警", "fdo", "ops-balance")}</>)}
        {row("治理认领/工具名单", "认领真读；工具授予/撤销确认后真触发", <>
          {btn("查认领", "fload", "claims")}
          {inp("govBot", "员工标识", 130)}
          {inp("govTool", "工具名", 130)}
          {btn("查工具名单", "fdo", "gov-tool-list")}
          {btn("授予工具", "fdo", "gov-tool-grant")}
          {btn("撤销工具", "fdo", "gov-tool-revoke")}</>)}
        {rows("claims", () => null)}
        {row("自改批准链", "详情/副本测试/合入（双确认）/回滚（双确认）；一次性令牌只在内存链式使用不显示",
          btn("刷新提案", "fload", "selfmod"))}
        {rows("selfmod", (_r, i) => <>
          {btn("详情", "fact", "selfmod-detail", i)}
          {btn("确认副本测试", "fact", "selfmod-test", i)}
          {btn("确认合入", "fact", "selfmod-promote", i)}
          {btn("回滚", "fact", "selfmod-rollback", i)}</>)}
        {o.diffText ? <DiffView title={o.diffTitle || "自改提案 diff"}
          text={o.diffText} /> : null}
        {row("我的数据导出/下载", "ZIP、JSON、会话、账本和记忆都从后端下载真实数据", <>
          {btn("下载ZIP", "fdo", "mydata-export-zip")}
          {btn("下载JSON", "fdo", "mydata-export-json")}
          {btn("导出会话", "fdo", "chat-export")}
          {btn("账本CSV", "fdo", "ledger-export")}
          {btn("导出记忆", "fdo", "memory-export")}
          {btn("记忆分层", "fload", "memoryInfo")}
          {btn("记忆决定", "fload", "memoryDecisions")}</>)}
        {row("删除我的数据（两段）", "先预览（不删除），再打字+双确认才真删；建议先导出备份", <>
          {btn("删除预览", "fdo", "mydata-delete-preview")}
          {inp("mydataDeleteType", "打字：删除我的数据", 170)}
          {btn("删除我的数据", "fdo", "mydata-delete", undefined, true)}</>)}
        {row("备份迁移包", "口令只发后端不留存，导出文件下载到本机", <>
          {sec("bundlePass", "迁移包口令")}
          {btn("导出迁移包", "fdo", "backup-bundle")}</>)}
        {row("连接表单", "可见员工逗号分隔（点连接行设置）；OAuth 新窗口授权；token/应用密码只发后端保存",
          inp("connVisibleBots", "可见员工，逗号分隔", 180))}
        {rows("connections", (_r, i) => <>
          {btn("详情", "fact", "connections-detail", i)}
          {btn("设可见员工", "fact", "connections-visible", i)}
          {btn("OAuth连接", "fact", "connections-oauth", i)}</>)}
        {row("工单状态", "填状态（open/in_progress/closed）后点工单行设置（先在上一卡刷新工单）",
          inp("ticketStatus", "in_progress", 130))}
        {rows("tickets", (_r, i) => btn("设状态", "fact", "tickets-status", i))}
        {row("运行概况真读", "活动/告警规则/待批策略/生产预检/系统指标，单项失败明示",
          btn("读取概况", "fload", "overview"))}
        {row("全局搜索（历史/收藏本机）", "在员工、会话、文件和记忆里一起搜；历史与收藏只存本浏览器", <>
          {inp("globalQ", "全局搜索词", 160)}
          <button className="chip" disabled={busy} onClick={() => {
            const q = (forms.globalQ ?? "").trim();
            if (q) setForms({ ...forms, globalQ: q });
            act("fdo", "global-search");
          }}>执行搜索</button></>)}
        {hist.length ? (
          <div className="set-row">
            <div className="tx"><b>搜索历史/收藏（本机）</b>
              <small>{hist.map((q) =>
                q + (o.searchFavs.includes(q) ? " ★" : "")).join("、")}</small></div>
            {ctl(hist.slice(0, 6).map((q) => (
              <React.Fragment key={q}>
                <button className="chip" disabled={busy} onClick={() => {
                  setForms({ ...forms, globalQ: q });
                  bridge.onP35Ops({ act: "fdo", kind: "global-search",
                    forms: { ...forms, globalQ: q }, secrets: {}, file: null });
                }}>搜「{q.slice(0, 12)}」</button>
                {btn(o.searchFavs.includes(q) ? "取消收藏" : "收藏", "fav", q)}
              </React.Fragment>
            )))}
          </div>
        ) : null}
        <div className="set-row">
          <div className="tx"><b>主机健康（常驻轮询）</b>
            <small className="p35f-health">{o.healthText}</small></div>
          {btn("立即刷新", "health", "")}
        </div>
        <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
          说明：本机偏好只存在这台设备，桌面版下载是官方下载页链接；
          时区改选会自动同步后端，失败会明说。
          例行分享与导入在工作页的例行里。</p>
        {note}
      </div>
    </Fold>
  );
}

function DiffView({ title, text }: { title: string; text: string }) {
  // Selfmod proposal diff: backend unified-diff text parsed by the
  // assist lazy chunk (diff 9.0.0 sole parser); rendering only, the
  // backend proposal stays the single truth. Parse failure falls
  // back to the raw text, never a faked empty diff.
  const [files, setFiles] = useState<DiffFile[] | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let cancelled = false;
    setFiles(null); setFailed(false);
    loadAssist().then((mod) => {
      if (!cancelled) setFiles(mod.parseDiff(text));
    }).catch(() => { if (!cancelled) setFailed(true); });
    return () => { cancelled = true; };
  }, [text]);
  const lineStyle = (kind: string): React.CSSProperties => ({
    display: "block", whiteSpace: "pre-wrap", wordBreak: "break-all",
    background: kind === "add" ? "rgba(46,160,67,.14)"
      : kind === "del" ? "rgba(248,81,73,.14)" : "transparent",
  });
  return (
    <div className="set-row" data-diff-view="selfmod">
      <div className="tx" style={{ width: "100%" }}>
        <b>{title}</b>
        {failed ? <pre style={{ overflowX: "auto" }}>{text}</pre>
          : !files ? <small role="status">diff 解析中…</small>
          : !files.length ? <small>后端未返回 diff 内容。</small>
          : files.map((f, fi) => (
            <div key={fi} style={{ marginTop: "var(--sp-2)" }}>
              <small>{f.newName || f.oldName}
                {" · +" + f.added + " / -" + f.removed}</small>
              <pre style={{ overflowX: "auto", margin: 0 }}>
                {f.hunks.map((h, hi) => (
                  <span key={hi}>
                    <span style={{ display: "block", opacity: 0.65 }}>
                      {h.header}</span>
                    {h.lines.map((l, li) => (
                      <span key={li} style={lineStyle(l.kind)}>
                        {(l.kind === "add" ? "+" : l.kind === "del" ? "-" : " ")
                          + l.text}</span>
                    ))}
                  </span>
                ))}
              </pre>
            </div>
          ))}
      </div>
    </div>
  );
}

function PairQr({ code }: { code: string }) {
  // uqr pairing QR via the assist lazy chunk; payload is the code
  // text itself (scan reads the digits, manual entry unchanged).
  const [src, setSrc] = useState("");
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let cancelled = false;
    setSrc(""); setFailed(false);
    loadAssist().then((mod) => {
      if (!cancelled) setSrc(mod.pairingQrDataUri(code));
    }).catch(() => { if (!cancelled) setFailed(true); });
    return () => { cancelled = true; };
  }, [code]);
  if (failed) {
    return <small role="status">二维码未加载，手动输入配对码即可。</small>;
  }
  if (!src) return <small role="status">二维码生成中…</small>;
  return (
    <span style={{ display: "inline-flex", flexDirection: "column",
      alignItems: "center", gap: "var(--sp-1)" }}>
      <img src={src} width={132} height={132}
        alt={"配对码二维码 " + code} />
      <small>手机扫码读出配对码，或手动输入</small>
    </span>
  );
}

function PairFold({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  const p = snap.pair;
  if (!p) return null;
  const busy = !!p.busy;
  return (
    <Fold id="pair" summary="手机与设备配对" snap={snap} bridge={bridge}>
      <div className="card">
        {!p.live ? (
          <>
            <p className="sub">还没连接后端，连接后在这里生成配对码、输入配对码配对、
              管理已配对设备，不显示假数据。</p>
            <SetRow label="输入配对码" sub="还没连接后端，输入框先禁用；连接后在手机或桌面输入电脑上生成的配对码。">
              <span style={{ display: "flex", gap: "var(--sp-2)", alignItems: "center" }}>
                <input className="set-sel" style={{ maxWidth: 150 }}
                  aria-label="配对码（未连接后端）" placeholder="8 位配对码" disabled />
                <button className="chip" disabled>配对</button></span>
            </SetRow>
            <div className="set-row" style={{ flexWrap: "wrap" }}>
              <div className="tx" style={{ minWidth: 150 }}><b>绑定员工到设备</b>
                <small>还没连接后端，绑定先禁用；连接后在这里把已配对设备绑定到员工，设备断连或恢复只通知绑定员工。</small></div>
              <span style={{ display: "flex", gap: "var(--sp-2)", alignItems: "center" }}>
                <FormSelect className="set-sel" style={{ maxWidth: 170 }}
                  aria-label="选择要绑定的员工（未连接后端）" disabled>
                  <option>选择员工</option></FormSelect>
                <button className="chip" disabled>绑定</button></span>
            </div>
          </>
        ) : (
          <>
            {p.code ? (
              <div className="set-row" style={{ flexWrap: "wrap", gap: "var(--sp-3)" }}><div className="tx" style={{ minWidth: 180 }}>
                <b style={{ fontSize: "var(--fs-24)", letterSpacing: "var(--sp-2)", fontVariantNumeric: "tabular-nums" }}>
                  {p.code}</b>
                <small>一次性配对码，约 {p.codeMins} 分钟内有效；在手机设置「手机与设备配对」里输入。生成新码会作废旧码。</small>
              </div>
                <PairQr code={p.code} />
                <button className="chip" disabled={busy}
                  onClick={() => bridge.onPair("gen", "", "")}>重新生成</button></div>
            ) : (
              <SetRow label="生成配对码" sub="8 位一次性码，5 分钟有效；手机经同一 Wi-Fi 的中继配对，网关不对外开放。">
                <button className="chip" disabled={busy}
                  onClick={() => bridge.onPair("gen", "", "")}>
                  {p.busy === "gen" ? "生成中…" : "生成配对码"}</button>
              </SetRow>
            )}
            <SetRow label="输入配对码" sub="输入另一台设备（电脑）上生成的 8 位一次性配对码完成配对；经手机中继到达时自动与中继设备绑定为同一台，绑定结果会明示。">
              <span style={{ display: "flex", gap: "var(--sp-2)", alignItems: "center" }}>
                <input className="set-sel" style={{ maxWidth: 150, letterSpacing: "var(--sp-1)" }}
                  aria-label="配对码" placeholder="8 位配对码" maxLength={32}
                  inputMode="numeric" autoComplete="one-time-code" value={p.claimCode}
                  onChange={(e) => bridge.onPair("claim-input", e.target.value, "")}
                  onKeyDown={(e) => { if (e.key === "Enter" && !e.nativeEvent.isComposing) bridge.onPair("claim", "", ""); }} />
                <button className="chip" disabled={busy}
                  onClick={() => bridge.onPair("claim", "", "")}>
                  {p.busy === "claim" ? "配对中…" : "配对"}</button></span>
            </SetRow>
            {p.claimResult && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{p.claimResult}</p>}
            {p.claimError && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{p.claimError}</p>}
            {p.devices === null ? (
              p.busy === "load"
                ? <LoadingSkeleton label="正在读取已配对设备…" rows={2} />
                : <EmptyState text="已配对设备尚未读取。" />
            ) : !p.devices.length ? (
              <EmptyState text="暂无已配对设备。手机配对后会出现在这里，可随时撤销。" />
            ) : p.devices.map((d) => (
              <React.Fragment key={d.id}>
                <div className="set-row"><div className="tx"><b>{d.name}</b>
                  {d.revoked && <> <span className="vault-badge">已撤销</span></>}
                  <small>{d.meta}</small></div>
                  {d.revoked ? null : d.canRevoke ? (
                    <button className="chip" disabled={busy}
                      style={{ background: "var(--danger-bright)", color: "var(--on-accent)", borderColor: "var(--danger-bright)" }}
                      onClick={() => bridge.onPair("revoke", d.id, "")}>
                      {p.busy === "revoke:" + d.id ? "撤销中…" : "撤销"}</button>
                  ) : <span className="sub">仅 Hughes 可撤销</span>}
                </div>
                {d.binds.map((b) => (
                  <SetRow key={b.agentId} label={"已绑定员工：" + b.label}
                    sub={b.space + " · 设备真实断连/恢复只通知绑定员工"}>
                    <button className="chip" disabled={busy}
                      onClick={() => bridge.onPair("unbind", d.id, b.agentId)}>
                      {p.busy === "unbind:" + d.id + ":" + b.agentId ? "解绑中…" : "解绑"}</button>
                  </SetRow>
                ))}
                {!d.revoked && (
                  <div className="set-row" style={{ flexWrap: "wrap" }}>
                    <div className="tx" style={{ minWidth: 150 }}>
                      <b>绑定员工到这台设备</b><small>{d.candNote}</small></div>
                    <span style={{ display: "flex", gap: "var(--sp-2)", alignItems: "center", flexWrap: "wrap" }}>
                      <FormSelect className="set-sel" style={{ maxWidth: 210 }}
                        aria-label="选择要绑定的员工" disabled={busy || !d.candidates.length}
                        value={d.bindSel}
                        onValueChange={(v) => bridge.onPair("bind-sel", d.id, v)} searchable>
                        <option value="">选择员工</option>
                        {d.candidates.map((c) => (
                          <option key={c.id} value={c.id}>{c.label}</option>
                        ))}
                      </FormSelect>
                      <button className="chip" disabled={busy || !d.candidates.length}
                        onClick={() => bridge.onPair("bind", d.id, "")}>
                        {p.busy === "bind:" + d.id ? "绑定中…" : "绑定"}</button>
                    </span>
                  </div>
                )}
                {d.bindMsg && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{d.bindMsg}</p>}
                {d.bindError && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{d.bindError}</p>}
              </React.Fragment>
            ))}
            {p.error && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{p.error}</p>}
            <SetRow label="跨设备同步核对" sub={p.syncText}>
              <button className="chip" onClick={() => bridge.onPair("sync", "", "")}>
                核对同步</button>
            </SetRow>
            <SetRow label="刷新设备列表" sub="撤销后该设备令牌立即失效，手机会被挡回配对页。">
              <button className="chip" disabled={busy}
                onClick={() => bridge.onPair("load", "", "")}>刷新</button>
            </SetRow>
          </>
        )}
      </div>
    </Fold>
  );
}


// PWA install / offline / update surface (fe-suggest2-c): rendering
// only — install prompt capture, online/offline judgement, SW update
// detection and the global offline banner are owned solely by the
// host JarvisPwa module; this fold renders its snapshot and emits
// intents. Non-installable states are explained honestly by the host
// text, never shown as a fake install button.
function PwaFold({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  const w = snap.pwa;
  if (!w) return null;
  return (
    <Fold id="pwa" summary="安装与离线" snap={snap} bridge={bridge}>
      <div className="card">
        <SetRow label="安装 JARVIS 到这台设备" sub={w.installText}>
          {w.installed ? <Tag t="已安装" /> : (
            <button className="chip" disabled={!w.installable}
              onClick={() => bridge.onPwa("install")}>安装</button>
          )}
        </SetRow>
        <SetRow label="网络与后端健康" sub={w.netText}>
          <span style={{ display: "flex", gap: 8, alignItems: "center" }}>
            {w.updateReady && (
              <button className="chip"
                onClick={() => bridge.onPwa("reload")}>刷新使用新版本</button>
            )}
            <button className="chip" disabled={!w.online || w.checking}
              onClick={() => bridge.onPwa("check")}>
              {w.checking ? "核对中…" : "重新核对"}</button>
          </span>
        </SetRow>
      </div>
    </Fold>
  );
}


/* beauty6-b23 后端所有前端体现: 没体现5族收进设置通用组既有页,
   不新增一级入口。状态读后端真值, 未连接诚实标注。 */
function B23Card({ snap, bridge }: {
  snap: SettingsSnapshot; bridge: SettingsBridge;
}) {
  const b = snap.b23;
  const [file, setFile] = useState<File | null>(null);
  const [peerName, setPeerName] = useState("");
  const [peerUrl, setPeerUrl] = useState("");
  const [peerToken, setPeerToken] = useState("");
  const [logLines, setLogLines] = useState("");
  const [apiUrl, setApiUrl] = useState("");
  const [dbName, setDbName] = useState("");
  const [dbSql, setDbSql] = useState("");
  const [entity, setEntity] = useState("");
  const [wsName, setWsName] = useState("");
  const act = (a: string, payload: Record<string, unknown>) =>
    bridge.onB23 && bridge.onB23(a, payload);
  const dis = !snap.live || !!(b && b.busy);
  const inp = (v: string, set: (x: string) => void, ph: string,
    label: string) => (
    <input className="set-in" style={{ flex: "1 1 140px" }}
      value={v} placeholder={ph}
      aria-label={label} disabled={dis}
      onChange={(e) => set(e.target.value)} />
  );
  const btn = (a: string, label: string,
    payload: Record<string, unknown>) => (
    <button className="set-btn" disabled={dis}
      onClick={() => act(a, payload)}>{label}</button>
  );
  return (
    <details className="card adv-group jc-backend-all" data-set-card="backend-all">
      <summary><span className="k">后端能力全体现</span>
        <span className={"set-state-badge" + (snap.live ? " on" : "")}>
          {snap.live ? "已连接 · 8 项，点开看" : COPY.unconnected + " · 8 项，点开看"}</span></summary>
      <details className="adv-group jc-backend-fold"><summary>{"图片理解"}<span className={"set-state-badge" + (snap.live ? " on" : "")}>{snap.live ? "已连接" : COPY.unconnected}</span></summary><Line t="图片理解" d={snap.live
        ? (b && b.multimodal) || "正在读取本机识别引擎状态…"
        : "还没连接后端：连接后选图片、音频或视频在这里理解，本机识别不送上云"}>
        <input className="set-in" type="file" aria-label="选择要理解的文件"
          accept="image/*,audio/*,video/*" disabled={dis}
          onChange={(e) => setFile(
            e.target.files && e.target.files[0] || null)} />
        {btn("perceive", "理解这个文件", { file })}
      </Line></details>
      <details className="adv-group jc-backend-fold"><summary>{"多端同步"}<span className={"set-state-badge" + (snap.live ? " on" : "")}>{snap.live ? "已连接" : COPY.unconnected}</span></summary><Line t="多端同步" d={snap.live
        ? (b && b.sync) || "正在读取同步状态…"
        : "还没连接后端：连接后在这里开关多端同步、生成配对令牌、登记对端"}>
        {btn("sync-toggle", b && b.syncEnabled ? "关闭同步" : "开启同步", {})}
        {btn("sync-token", "生成配对令牌", {})}
        {btn("sync-run", "立即同步", {})}
      </Line></details>
      <details className="adv-group jc-backend-fold"><summary>{"登记对端"}<span className={"set-state-badge" + (snap.live ? " on" : "")}>{snap.live ? "已连接" : COPY.unconnected}</span></summary><Line t="登记对端" d="把另一台设备生成的配对令牌填进来登记">
        {inp(peerName, setPeerName, "对端名字", "对端名字")}
        {inp(peerUrl, setPeerUrl, "对端地址", "对端地址")}
        {inp(peerToken, setPeerToken, "配对令牌", "配对令牌")}
        {btn("sync-peer", "登记", {
          name: peerName, url: peerUrl, token: peerToken })}
      </Line></details>
      <details className="adv-group jc-backend-fold"><summary>{"技术运维"}<span className={"set-state-badge" + (snap.live ? " on" : "")}>{snap.live ? "已连接" : COPY.unconnected}</span></summary><Line t="技术运维" d={snap.live
        ? "日志分析、接口调试（外发目标需批准，后端会拒绝未批准的）、数据库只读查询，都按当前空间"
        : "还没连接后端：连接后在这里做日志分析、接口调试和只读查询"}>
        {inp(logLines, setLogLines, "粘贴日志行", "日志行")}
        {btn("tech-log", "分析日志", { lines: logLines })}
      </Line></details>
      <details className="adv-group jc-backend-fold"><summary>{"接口调试"}<span className={"set-state-badge" + (snap.live ? " on" : "")}>{snap.live ? "已连接" : COPY.unconnected}</span></summary><Line t="接口调试" d="只调本机回环地址，外发目标需批准">
        {inp(apiUrl, setApiUrl, "接口地址", "接口地址")}
        {btn("tech-api", "调试接口", { method: "GET", url: apiUrl })}
      </Line></details>
      <details className="adv-group jc-backend-fold"><summary>{"数据库只读查询"}<span className={"set-state-badge" + (snap.live ? " on" : "")}>{snap.live ? "已连接" : COPY.unconnected}</span></summary><Line t="数据库只读查询" d="只读查询当前空间的数据库，不改数据">
        {inp(dbName, setDbName, "数据库名", "数据库名")}
        {inp(dbSql, setDbSql, "只读查询语句", "只读查询语句")}
        {btn("tech-db", "只读查询", { db: dbName, sql: dbSql })}
      </Line></details>
      <details className="adv-group jc-backend-fold"><summary>{"信任状态"}<span className={"set-state-badge" + (snap.live ? " on" : "")}>{snap.live ? "已连接" : COPY.unconnected}</span></summary><Line t="信任状态" d={snap.live
        ? "查某个实体（员工或账号）的信任分与是否被撤销，只读"
        : "还没连接后端：连接后在这里查信任分与撤销状态"}>
        {inp(entity, setEntity, "实体名", "实体名")}
        {btn("trust", "查询信任", { entity })}
      </Line></details>
      <details className="adv-group jc-backend-fold"><summary>{"工作区名字"}<span className={"set-state-badge" + (snap.live ? " on" : "")}>{snap.live ? "已连接" : COPY.unconnected}</span></summary><Line t="工作区名字" d={snap.live
        ? (b && b.workspace) || "正在读取当前名字…"
        : "还没连接后端：连接后在这里看和改工作台名字（最高权限账号才能改）"}>
        {inp(wsName, setWsName, "新中文名", "新中文名")}
        {btn("workspace-name", "保存名字", { nameZh: wsName })}
      </Line></details>
      {b && b.msg && <Line t="结果" d={b.msg} />}
    </details>
  );
}

function General({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  const p = snap.prefs;
  const now = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  const y = now.getFullYear(), mo = pad(now.getMonth() + 1),
    da = pad(now.getDate());
  // Switch alone carries the state (on/off track); no duplicate
  // 已开启/已关闭 pill beside it.
  const toggle = (key: string, on: boolean) => (
    <span className="set-switch-wrap">
      <FormSwitch className="jc-switch" checked={on}
        aria-label={on ? "已开启，点按关闭" : "已关闭，点按开启"}
        onCheckedChange={() => bridge.onTogglePref(key)} />
    </span>
  );
  return (
    <>
      <div className="card"><div className="k">外观</div>
        <Line t="主题" d="浅色为默认，深色可选，也可跟随系统自动切换">
          <FormSelect className="set-sel" aria-label="主题" value={p.theme || "light"}
            onValueChange={(v) => bridge.onPref("jarvis-theme", v)}>
            <option value="light">浅色</option><option value="dark">深色</option><option value="system">跟随系统</option>
          </FormSelect>
        </Line>
        <Line t="语言" d="界面语言">
          <FormSelect className="set-sel" aria-label="语言" value={p.lang || "zh-CN"}
            onValueChange={(v) => bridge.onPref("jarvis-lang", v)}>
            <option value="zh-CN">简体中文</option><option value="en">English</option>
          </FormSelect>
        </Line>
        <Line t="日期格式" d="通知、生日等日期按此显示">
          <FormSelect className="set-sel" aria-label="日期格式" value={p.datefmt}
            onValueChange={(v) => bridge.onPref("jarvis-datefmt", v)}>
            <option value="iso">{y}-{mo}-{da}（年-月-日）</option>
            <option value="cn">{y}年{now.getMonth() + 1}月{now.getDate()}日</option>
            <option value="us">{mo}/{da}/{y}（月/日/年）</option>
          </FormSelect>
        </Line>
        <Line t="时区" d="排期与提醒使用的时区">
          <FormSelect className="set-sel" aria-label="时区" value={p.tz}
            onValueChange={(v) => bridge.onPref("jarvis-tz", v)}>
            {([["America/Tijuana", "蒂华纳（美西时间）"],
              ["Asia/Shanghai", "上海（中国时间）"],
              ["Asia/Hong_Kong", "香港时间"],
              ["UTC", "世界时（UTC）"]] as [string, string][]).map(
              ([z, label]) => (
                <option key={z} value={z}>{label}</option>
              ))}
          </FormSelect>
        </Line>
        <Line t="界面动画" d="减少界面动画">{toggle("jarvis-reduce-motion", p.motion)}</Line>
      </div>
      <div className="card" data-set-card="notify-input"><div className="k">通知与输入</div>
        <Line t="通知提醒" d="每位员工单独开关：做完了 / 卡住了 / 要你拍板 / 预算提醒">
          <button className="set-btn" onClick={() => bridge.onGroup("bot")}>员工设置</button>
        </Line>
        <Line t="每日摘要" d={snap.live
          ? (p.acctErr ? "后端账号设置读取失败：" + p.acctErr
            : "每天一份工作摘要（后端账号设置，只影响你）")
          : "还没连接后端：连接后在这里开关每日摘要"}>
          {snap.live && p.digest != null
            ? toggle("jarvis-daily-digest", p.digest)
            : <Tag t={snap.live ? "读取中" : COPY.unconnected} />}
        </Line>
        <div data-jc-card="push" />
        <Line t="回车发送" d="输入框按回车发送消息">
          {toggle("jarvis-enter-send", p.enterSend)}</Line>
        <Line t="快捷键" d="Ctrl/⌘ K 全局搜索 · Esc 关闭弹窗" />
      </div>
      <Fold id="advanced" snap={snap} bridge={bridge}
        summary={<><b>高级</b><small>开机动画与吉祥物动态</small></>}>
        <div className="card">
        <Line t="开机动画" d="冷启动时播放，热重开不重复；简化为静态短显">
          <FormSelect className="set-sel" aria-label="开机动画" value={p.bootMode || "on"}
            onValueChange={(v) => bridge.onPref("jarvis-boot-mode", v)}>
            <option value="on">开启</option><option value="simple">简化</option><option value="off">关闭</option>
          </FormSelect>
        </Line>
        <Line t="开机音效" d="可选轻音效，默认关，夜里不吵">
          <FormSelect className="set-sel" aria-label="开机音效"
            value={typeof localStorage !== "undefined" && localStorage.getItem("jarvis-boot-sound") === "on" ? "on" : "off"}
            onValueChange={(v) => { try { localStorage.setItem("jarvis-boot-sound", v); } catch {} }}>
            <option value="off">关（默认）</option>
            <option value="on">开（轻音效）</option>
          </FormSelect>
        </Line>
        <Line t="吉祥物全动态" d={p.perfTier === "static"
          ? "减少动画已生效（系统或手动），全动态不覆盖"
          : p.perfFull ? "已强制全动态，低配也不降帧率/阴影"
          : p.perfTier === "low" ? "自动分级：当前低配，只降帧率/阴影，不改形象与状态"
          : "自动分级：当前全动态；开启可强制全动态"}>
          {toggle("jarvis-perf-full", p.perfFull)}</Line>
        </div>
      </Fold>
      <Fold id="point" summary="指点聊天" snap={snap} bridge={bridge}>
        <div className="card">
          <Line t="键盘快捷键唤起" d="指向屏幕内容时，无需动手即可与员工对话">
            {toggle("jarvis-point-chat", p.pointChat)}</Line>
          <Line t="快捷键组合" d="唤起后点击任意内容带入聊天框">
            <FormSelect className="set-sel" aria-label="指点聊天快捷键" value={p.pointCombo}
              onValueChange={(v) => bridge.onPref("jarvis-point-combo", v)}>
              <option value="alt-space">Alt + Space</option>
              <option value="ctrl-space">Ctrl + Space</option>
              <option value="alt-j">Alt + J</option>
            </FormSelect>
          </Line>
          <Line t="打开指点聊天时发起语音聊天" d="唤起并点选内容后自动开始语音输入">
            {toggle("jarvis-point-voice", p.pointVoice)}</Line>
          <Line t="试一试" d="立即打开指点聊天">
            <button className="set-btn" onClick={() => bridge.onSimple("point-open")}>打开</button>
          </Line>
        </div>
      </Fold>
      <Fold id="system" summary="系统" snap={snap} bridge={bridge}>
        <div className="card">
          <OpsRows snap={snap} bridge={bridge} />
          <Line t="版本更新" d="检查新版本，只检查不自动安装">
            {snap.live
              ? <button className="set-btn" onClick={() => bridge.onOps("check", "")}>检查更新</button>
              : <Tag t={COPY.unconnected} />}
          </Line>
          <div data-jc-card="plugin" />
          <div data-jc-card="file" />
          {snap.live && bridge.onEAction && (
            <ActionPanel title="运维与审计"
              actions={E_OPS_ACTIONS} onAction={bridge.onEAction} />
          )}
        </div>
      </Fold>
      <B23Card snap={snap} bridge={bridge} />
      <P35Card group="a" snap={snap} bridge={bridge} />
      <P35Card group="b" snap={snap} bridge={bridge} />
      <P35Card group="c" snap={snap} bridge={bridge} />
      <P35Card group="d" snap={snap} bridge={bridge} />
      <P35OpsFold group="e" snap={snap} bridge={bridge} />
      <P35OpsFold group="f" snap={snap} bridge={bridge} />
      <LegacyFold snap={snap} bridge={bridge} />
      <ExportClaimFold snap={snap} bridge={bridge} />
      <PairFold snap={snap} bridge={bridge} />
      <PwaFold snap={snap} bridge={bridge} />
      {snap.live && bridge.onOwnerAction ? (
        <div data-set-card="voice"><ActionPanel title="语音管理"
          sub="语音调参、声纹与唤醒都走后端真调用；录入与删除声纹执行前先确认。"
          actions={VOICE_ACTIONS} onAction={bridge.onOwnerAction} /></div>
      ) : (
        <div className="card" data-set-card="voice">
          <Line t="语音、声纹与唤醒" d="还没连接后端：语音调参、声纹与唤醒状态连接后在这里显示真实情况">
            <Tag t={COPY.unconnected} /></Line>
        </div>
      )}
      <Fold id="data" summary="数据与隐私" snap={snap} bridge={bridge}>
        <div className="card">
          <Line t="导出员工" d="导出员工名单，不含密钥">
            <button className="set-btn" onClick={() => bridge.onSimple("export")}>导出</button>
          </Line>
          <Line t="清除本机数据" d="清掉这台设备上的员工名单与偏好，后端数据不受影响">
            <button className="set-btn set-btn-danger" onClick={() => bridge.onSimple("clear-local")}>清除</button>
          </Line>
        </div>
      </Fold>
    </>
  );
}


/* 接口338 D簇：主人隐私 + 语音真管理面板（目录式动作，
   每动作对应 Adapter 真方法经宿主分发；演示模式不显示假入口）。
   owner/members 后端已删（单主人无账号体系）不在此造入口。 */
const OWNER_ACTIONS: OrgAction[] = [
 {"id": "getOwnerMe", "label": "主人身份", "group": "主人与隐私"},
 {"id": "listOwnerTasks", "label": "主人全部任务", "group": "主人与隐私"},
 {"id": "listOwnerEntries", "label": "工作台条目清单", "group": "主人与隐私", "fields": [{"k": "includeInternal", "label": "含内部条目", "type": "checkbox"}]},
 {"id": "exportPortableData", "label": "导出数据 ZIP", "group": "主人与隐私", "fields": [{"k": "body.include_files", "label": "带工作区文件", "type": "checkbox", "def": "true"}], "confirm": "确认导出记忆/文件/Bot配置/台账为 ZIP 并下载？凭据命中会中止导出。"},
 {"id": "privacyEgressWithCustom", "label": "出站清单（含自定义）", "group": "主人与隐私"},
 {"id": "privacyThirdPartyNotices", "label": "第三方通知/许可", "group": "主人与隐私"},
 {"id": "privacyTransmissionPreview", "label": "传输预览（发什么给谁）", "group": "主人与隐私", "fields": [{"k": "body.host", "label": "目标主机或完整地址"}, {"k": "body.provider", "label": "提供方"}, {"k": "body.model", "label": "模型"}, {"k": "body.message_chars", "label": "消息字数", "type": "number", "def": "0"}, {"k": "body.include_history", "label": "含历史", "type": "checkbox", "def": "true"}, {"k": "body.include_knowledge", "label": "含知识库", "type": "checkbox"}, {"k": "body.include_memory", "label": "含记忆", "type": "checkbox"}]},
 {"id": "listNetGuardAllowlist", "label": "网络白名单", "group": "网络白名单"},
 {"id": "addNetGuardAllowlist", "label": "加白名单主机", "group": "网络白名单", "fields": [{"k": "body.host", "label": "主机名", "req": true}, {"k": "body.label", "label": "这是什么端点", "req": true}, {"k": "body.reason", "label": "为什么要加", "req": true}, {"k": "body.expires_at", "label": "到期（YYYY-MM-DD，空=永不过期）"}], "confirm": "确认把该主机加入网络白名单？"},
 {"id": "replaceNetGuardAllowlist", "label": "整表替换白名单", "group": "网络白名单", "fields": [{"k": "body.entries", "label": "条目 JSON 数组", "type": "json", "req": true}], "confirm": "确认整表替换网络白名单？旧表将被覆盖。"},
 {"id": "deleteNetGuardAllowlist", "label": "删白名单主机", "group": "网络白名单", "fields": [{"k": "host", "label": "主机名", "req": true}], "confirm": "确认删除该白名单主机？"},
 {"id": "getOwnerProfile", "label": "我的画像", "group": "主人画像"},
 {"id": "updateOwnerProfile", "label": "更新画像", "group": "主人画像", "fields": [{"k": "body.display_name", "label": "称呼"}, {"k": "body.interest", "label": "兴趣"}, {"k": "body.expertise", "label": "专长"}, {"k": "body.preference", "label": "单条偏好 JSON {key,value}", "type": "json"}, {"k": "body.fact", "label": "单条事实 JSON {key,value}", "type": "json"}, {"k": "body.relationship", "label": "关系 JSON {who,relation}", "type": "json"}]},
 {"id": "listProfilePending", "label": "待确认画像事实", "group": "主人画像"},
 {"id": "approveProfilePending", "label": "批准待确认事实", "group": "主人画像", "fields": [{"k": "pendingId", "label": "待确认 ID", "req": true}]},
 {"id": "rejectProfilePending", "label": "拒绝待确认事实", "group": "主人画像", "fields": [{"k": "pendingId", "label": "待确认 ID", "req": true}], "confirm": "确认拒绝这条待确认事实？"},
 {"id": "deleteProfileFact", "label": "删画像事实", "group": "主人画像", "fields": [{"k": "key", "label": "事实键", "req": true}], "confirm": "确认删除这条画像事实？"},
 {"id": "deleteProfilePreference", "label": "删画像偏好", "group": "主人画像", "fields": [{"k": "key", "label": "偏好键", "req": true}], "confirm": "确认删除这条画像偏好？"},
 {"id": "clearOwnerProfile", "label": "清空我的画像", "group": "主人画像", "confirm": "确认清空全部画像？此操作不可撤销。"},

];
const VOICE_ACTIONS: OrgAction[] = [
 {"id": "getVoiceSettings", "label": "语音调参", "group": "语音设置"},
 {"id": "updateVoiceSettings", "label": "保存语音调参", "group": "语音设置", "fields": [{"k": "body.min_silence_duration_ms", "label": "静音阈值毫秒（400/600/800/1200）", "type": "number", "req": true, "def": "800"}, {"k": "body.interrupt_min_ms", "label": "打断最短毫秒", "type": "number"}, {"k": "body.interrupt_cooldown_ms", "label": "打断冷却毫秒", "type": "number"}]},
 {"id": "listVoiceTurns", "label": "语音轮次诊断", "group": "语音设置", "fields": [{"k": "conversationId", "label": "会话 ID（可选）"}]},
 {"id": "reportVoiceTurn", "label": "上报语音轮次", "group": "语音设置", "fields": [{"k": "body.conversation_id", "label": "会话 ID", "req": true}, {"k": "body.turn_id", "label": "轮次 ID"}, {"k": "body.transcript", "label": "转写文字", "type": "textarea"}, {"k": "body.reply_chars", "label": "回复字数", "type": "number"}, {"k": "body.interrupted", "label": "被打断", "type": "checkbox"}, {"k": "body.interrupt_reason", "label": "打断原因"}]},
 {"id": "voiceTranscribeSegments", "label": "录音转字幕段", "group": "语音处理", "fields": [{"k": "file", "label": "录音文件", "type": "file", "req": true}, {"k": "language", "label": "语言", "def": "zh"}, {"k": "diarize", "label": "附说话人", "type": "checkbox"}]},
 {"id": "voiceDiarize", "label": "说话人分离", "group": "语音处理", "fields": [{"k": "file", "label": "录音文件", "type": "file", "req": true}, {"k": "numSpeakers", "label": "说话人数（-1=自动）", "type": "number", "def": "-1"}]},
 {"id": "voiceTranslate", "label": "语音文本翻译", "group": "语音处理", "fields": [{"k": "body.text", "label": "原文", "type": "textarea", "req": true}, {"k": "body.target_language", "label": "目标语言", "req": true}, {"k": "body.source_language", "label": "源语言", "def": "auto"}, {"k": "body.agent_id", "label": "员工 ID（可选）"}, {"k": "body.space_id", "label": "空间 ID（可选）"}]},
 {"id": "voiceprintEnroll", "label": "录入声纹", "group": "声纹与唤醒", "fields": [{"k": "files", "label": "声纹录音（可多选）", "type": "files", "req": true}], "confirm": "确认录入声纹？"},
 {"id": "deleteVoiceprintEnroll", "label": "删除声纹", "group": "声纹与唤醒", "confirm": "确认删除已录入声纹？"},
 {"id": "voiceprintCalibrate", "label": "声纹校准", "group": "声纹与唤醒"},
 {"id": "voiceprintModelDownload", "label": "下载声纹模型", "group": "声纹与唤醒", "confirm": "确认开始下载声纹模型（联网一次）？"},
 {"id": "voiceprintModelDownloadStatus", "label": "声纹模型下载进度", "group": "声纹与唤醒"},
 {"id": "voiceWakeCheck", "label": "唤醒词验证", "group": "声纹与唤醒", "fields": [{"k": "file", "label": "录音文件", "type": "file", "req": true}]},
 {"id": "voiceWakeListening", "label": "常驻监听开关", "group": "声纹与唤醒", "fields": [{"k": "body.enabled", "label": "开启常驻监听", "type": "checkbox"}], "confirm": "确认切换常驻监听？开要先有唤醒模型。"},
 {"id": "voiceWakeKwsModelDownload", "label": "下载唤醒模型", "group": "声纹与唤醒", "confirm": "确认开始下载唤醒模型（约32MB，联网一次）？"},
 {"id": "voiceWakeKwsModelStatus", "label": "唤醒模型下载进度", "group": "声纹与唤醒"},
 {"id": "voiceWakeModelDownload", "label": "下载旧唤醒小模型", "group": "声纹与唤醒", "confirm": "确认开始下载旧 Vosk 小模型（约44MB）？"},
];

// Beauty5 batch17: anchor kw also carry every settings ActionPanel
// action label+group (second layer), so e.g. 录入声纹/回滚升级 hit.
// Beauty5 batch5: settings deep-search anchors. Index covers every
// group and fold; picking a hit switches group, opens the fold and
// scrolls it into view with a brief highlight. No new entry/shape:
// the search box lives inside the existing settings nav.
const SET_ANCHORS: { label: string; kw: string; group: string; fold?: string; sel?: string }[] = [
  { label: "通用", kw: "日期 时区 动画 回车发送 主题 外观 跟随系统 语言 日期格式 界面动画", group: "general" },
  { label: "手机与设备配对", kw: "配对 手机 设备 二维码 输入配对码 生成配对码 跨设备同步核对 刷新设备列表 绑定员工到这台设备", group: "general", fold: "pair" },
  { label: "安装与离线", kw: "安装 离线 pwa 桌面 安装 JARVIS 到这台设备 网络与后端健康", group: "general", fold: "pwa" },
  { label: "指点聊天", kw: "指点 截图 圈选 键盘快捷键唤起 快捷键组合 打开指点聊天时发起语音聊天 试一试", group: "general", fold: "point" },
  { label: "系统", kw: "系统 版本 更新 健康 订阅监测 外部请求分诊 关于 系统健康 就绪状态 子系统 排程队列 链路追踪 告警通知 条码与 PDF 日志 出网登记 身份账本 身份名单 权限名单 本地模型权重 权重清单 下载权重 插件登记 操作台舰队 操作台日报 操作台待办 企业知识库 临期文档 文档名单 记忆图谱 操作台账本 技能运行 例行运行 主动盯守 审计趋势 电脑操控 会话状态 学习进化 进化中心 外部协作与成本路由 记忆睡眠 机会风险雷达 故障自愈 多模态理解 企业邮箱 推演与孪生 迁移与投递 自我安检 黄金回归 备份清单 浏览器与同步加密 审计日志 诊断包 后端能力 提示 版本更新 运维与审计 审计 审计事件列表 审计事件详情 导出审计归档 接口调用观察统计 系统设置聚合（模型/日志/用量/账号） 成本异常扫描（只读） 成本异常扫描并暂停异常员工 生成每日汇总 最近一次混沌演练报告 黄金回归运行 设为黄金回归基线 内核 内核生命周期快照 初始化已存在内核 停止全部内核 暂停内核 恢复内核", group: "general", fold: "system" },
  { label: "数据与隐私", kw: "数据 隐私 导出 删除 备份 清除本机数据", group: "general", fold: "data" },
  { label: "员工", kw: "导入 导出 默认模型 记忆 例行 电脑 导入员工 导出员工 默认模型 记忆范围 员工电脑", group: "bot" },
  { label: "审批与权限", kw: "审批 档位 待审批 离席锁 离席锁（本机） 例外 应用权限 设备 画像 备份 升级 通知 审批档位 例外名单 主人隐私 主人画像与隐私 网络设备与记忆 全局权限策略、聊天扩展与收件箱 说明 备份、升级、通知与代码图谱 主人与隐私 网络白名单 主人画像 主人身份 主人全部任务 工作台条目清单 导出数据 ZIP 出站清单（含自定义） 第三方通知/许可 传输预览（发什么给谁） 加白名单主机 整表替换白名单 删白名单主机 我的画像 更新画像 待确认画像事实 批准待确认事实 拒绝待确认事实 删画像事实 删画像偏好 清空我的画像 跨设备同步快照 局域网已配对设备 撤销全部局域网设备 撤销局域网设备 关闭局域网访问 开启局域网访问 网络总线消息 联网检索开关状态 设置联网检索开关 设置远程访问模式 取用下级账号记忆 记忆代管开关状态 设置记忆代管开关 匹配历史决定 应用历史决定 导入记忆条目 删除迁移隔离记录 无归属历史记忆与隔离区 删除无归属历史记忆 内核拦截配置 当前运行模式 切换运行模式 危险命令确认开关状态 开关危险命令确认 即时保存一条用户消息 撤回未认领的即时保存 会话统计 用一句话打开页面 同步 Gmail 到收件箱 升级许可 授权状态 校验许可证载荷 执行升级 检查可用升级 回滚升级 升级状态 备份恢复 备份恢复演练 备份列表 恢复指定备份 恢复最近备份 立即备份 备份状态 通知列表 新建通知 全部通知已确认 删除通知 确认单条通知 构建代码图谱 查概念调用方 解释概念关系 代码图谱状态", group: "perm" },
  { label: "保险库", kw: "保险库 密钥 密码 登录 支付 全部条目", group: "vault" },
  { label: "用量", kw: "用量 花费 花费去向 预算 成本路由 token 预算软提醒 提醒阈值 调用次数 总 Token 费用 LLM 评估（本地指标） 分析报表（duckdb 只读聚合） 经营指标（口径可复算） 后端每月总上限（硬上限） 员工后端硬预算（已配置） 按空间筛选 你的 AI 员工", group: "usage" },
  { label: "通知与输入", kw: "通知与输入 通知提醒 快捷键 回车发送 推送 每日摘要", group: "general", sel: '[data-set-card="notify-input"]' },
  { label: "语音管理", kw: "语音管理 语音、声纹与唤醒 声纹 唤醒 语音设置 语音处理 语音调参 保存语音调参 语音轮次诊断 上报语音轮次 录音转字幕段 说话人分离 语音文本翻译 录入声纹 删除声纹 声纹校准 下载声纹模型 声纹模型下载进度 唤醒词验证 常驻监听开关 下载唤醒模型 唤醒模型下载进度 下载旧唤醒小模型", group: "general", sel: '[data-set-card="voice"]' },
  // Beauty5 batch15: every remaining General fold gets an anchor
  // (advanced / p35 a-d / ops e-f / claim folds were unsearchable).
  { label: "高级", kw: "高级 开机动画 开机音效 吉祥物 动态 吉祥物全动态", group: "general", fold: "advanced" },
  { label: "例行与提醒", kw: "例行 提醒 收件箱 治理 验证 例行程序 收件箱与通知 治理状态 验证交付清单", group: "general", fold: "p35a" },
  { label: "能力与记忆", kw: "能力 记忆 知识 文件 关于 能力中心 知识中心 关于与隐私 系统状态", group: "general", fold: "p35b" },
  { label: "连接与数据", kw: "连接 操作台 白名单 共享 我的数据 主机命令白名单 共享话题 反馈与支持 运行概况 总览 自改审查", group: "general", fold: "p35c" },
  { label: "系统类", kw: "时区 全局搜索 主机健康 桌面版 时区与账号设置 全局搜索 主机健康 恢复码 桌面版下载 本机偏好与版本", group: "general", fold: "p35d" },
  { label: "日常操作", kw: "例行跳过下次 通知 反馈 治理 连接 全部通知 收件箱 反馈与支持 提交反馈 备份与恢复 时区同步到后端 权限试算 安全簇总览 钓鱼检查 PII 脱敏 安全判定 技术簇总览 功能开关 时区货币 技术判定 成员邮箱检查 按任务用量 吉祥物状态快照 治理 技能启停 记忆 / 知识 / 文件搜索 共享话题 新建话题 发言 连接中心", group: "general", fold: "p35e" },
  { label: "高级操作", kw: "白名单 自改审查 我的数据 连接表单 验证清单逐条打勾 共享话题交接 技能绑定/解绑/导入 主机命令白名单 操作台锁 设锁密码 预算/控制 余额告警设置 治理认领/工具名单 自改批准链 我的数据导出/下载 删除我的数据（两段） 备份迁移包 工单状态 运行概况真读 全局搜索（历史/收藏本机）", group: "general", fold: "p35f" },
  { label: "后端能力全体现", kw: "后端能力全体现 图片理解 多端同步 登记对端 技术运维 接口调试 数据库只读查询 信任状态 工作区名字 结果", group: "general", sel: '[data-set-card="backend-all"]' },
  { label: "未归属记忆认领", kw: "未归属 记忆 认领", group: "general", fold: "legacy" },
  { label: "未归属目标/员工认领", kw: "未归属 目标 员工 认领", group: "general", fold: "export-claim" },
];
// Beauty5 batch20: description layer index. Every static Line/SetRow/
// ActionPanel/head-row description plus fold and pairing smalls,
// keyed by the anchor owning that row; the batch20 guard parses the
// source descriptions and fails if a new one is not indexed here.
const SET_DESC: Record<string, string[]> = {
  "后端能力全体现": [
    "只读查询当前空间的数据库，不改数据",
    "只调本机回环地址，外发目标需批准",
    "把另一台设备生成的配对令牌填进来登记",
    "日志分析、接口调试（外发目标需批准，后端会拒绝未批准的）、数据库只读查询，都按当前空间",
    "查某个实体（员工或账号）的信任分与是否被撤销，只读",
    "正在读取同步状态…",
    "正在读取当前名字…",
    "正在读取本机识别引擎状态…",
    "还没连接后端：连接后在这里做日志分析、接口调试和只读查询",
    "还没连接后端：连接后在这里开关多端同步、生成配对令牌、登记对端",
    "还没连接后端：连接后在这里查信任分与撤销状态",
    "还没连接后端：连接后在这里看和改工作台名字（最高权限账号才能改）",
    "还没连接后端：连接后选图片、音频或视频在这里理解，本机识别不送上云",
  ],
  "通用": [
    "浅色为默认，深色可选，也可跟随系统自动切换",
    "界面语言",
    "通知、生日等日期按此显示",
    "排期与提醒使用的时区",
    "减少界面动画",
  ],
  "通知与输入": [
    "每天一份工作摘要（后端账号设置，只影响你）",
    "还没连接后端：连接后在这里开关每日摘要",
    "后端账号设置读取失败：",
    "每位员工单独开关：做完了 / 卡住了 / 要你拍板 / 预算提醒",
    "输入框按回车发送消息",
    "Ctrl/⌘ K 全局搜索 · Esc 关闭弹窗",
  ],
  "高级": [
    "可选轻音效，默认关，夜里不吵",
    "冷启动时播放，热重开不重复；简化为静态短显",
    "减少动画已生效（系统或手动），全动态不覆盖",
    "已强制全动态，低配也不降帧率/阴影",
    "自动分级：当前低配，只降帧率/阴影，不改形象与状态",
    "自动分级：当前全动态；开启可强制全动态",
    "开机动画与吉祥物动态",
  ],
  "指点聊天": [
    "指向屏幕内容时，无需动手即可与员工对话",
    "唤起后点击任意内容带入聊天框",
    "唤起并点选内容后自动开始语音输入",
    "立即打开指点聊天",
  ],
  "系统": [
    "JARVIS 2.0 · 还没连接后端：健康、备份、审计和设备状态连接后在这里显示真实情况",
    "填下载地址与文件名（可选 sha256 校验），中断可续传，校验失败不冒充完整",
    "导出日志与版本信息，自动剔除密钥",
    "检查新版本，只检查不自动安装",
    "邮件/渠道消息分类、要点、回复草稿与日程冲突",
    "多渠道通知状态待读取（系统告警单通道）",
    "条码解码与 PDF 页图渲染状态待读取",
    "本地权重（GGUF 等）登记/续传/校验，未装不编造（连接模型可选本地供应商）",
    "时序图谱状态待读取（记忆分层单通道）",
    "网关/员工运行时/后台进程/连接器健康看护状态待读取",
    "图 / 屏幕 / 语音 / 视频理解状态待读取（本机识别）",
    "通用邮箱（IMAP/SMTP）状态待读取",
    "五项状态读取失败：",
    "正在读取文档生成 / 语音 / 数据留存与删除 / 成本异常 / 故障自愈演练状态…",
  ],
  "语音管理": [
    "还没连接后端：语音调参、声纹与唤醒状态连接后在这里显示真实情况",
    "语音调参、声纹与唤醒都走后端真调用；录入与删除声纹执行前先确认。",
  ],
  "数据与隐私": [
    "导出员工名单，不含密钥",
    "清掉这台设备上的员工名单与偏好，后端数据不受影响",
  ],
  "例行与提醒": [
    "按任务编号查看交付验证项",
  ],
  "系统类": [
    "在员工、会话、文件和记忆里一起搜；哪一源失败会明说",
    "CPU、内存、磁盘与网关的实际测量；测不到就显示 —",
    "本机直达无账号密码登录；恢复码只在本机交接（桌面端证明，取用即焚），后端已无重新生成入口",
    "在浏览器里打开官方下载页，拿到 Windows 桌面版",
    "通知、日期格式、字体和快捷键只存在这台设备；版本从后端读取",
  ],
  "日常操作": [
    "一句话新建（按后端时区解析），列表可删除",
    "例如：明天下午3点提醒我开会",
    "新建和管理例行在工作页例行；这里只跳过下一次",
    "确认/全部确认/删除",
    "一键确认全部未确认通知",
    "消息列表标已读",
    "提交反馈生成后端工单，工单可关闭",
    "主题必填，内容可空",
    "立即备份；恢复最近备份双确认（回退后端数据）",
    "把本机时区选择（",
    "）写入后端，提醒/例行按它走",
    "账号级开关（只影响自己）：点按即按后端当前状态取反并回读确认",
    "只读判定能不能做（不建审批单）",
    "权限审计（只读）/灾备就绪（异地未批不上传），当前空间口径",
    "链接或文本发后端规则判定，凭据不回显；未命中不等于安全保证",
    "手机号/身份证/银行卡等脱敏，原文不回显不保存",
    "身份/平台/供应链判定（如 mfa/sso/session_policy/sandbox/lockfile/sbom/vuln_report）；参数 JSON，勿填明文凭据，空间型判定按当前空间",
    "功能开关/时区货币/续传账本/协作冲突/边缘/容量/灰度判定 + 存量保留登记，当前空间口径；灰度不绕正式包门",
    "填开关名评估当前空间是否开启（未定义默认关；变更须 Owner，须审批的开关不绕审批）",
    "参数 JSON：timestamp_utc（带 Z/偏移）/zone/minor（整数最小单位）/currency，可带汇率快照换算（无来源或过期拒绝）",
    "类型 collab/edge/capacity/canary + 参数 JSON；协作冲突不自动合并，边缘不出网，灰度不绕正式包门，续传账本不落盘（真上传走文件）",
    "拼写与允许域名（只建议、不阻断）",
    "当前空间任务用量全量（前50，未定价费用标未知）",
    "一次性读后端真实状态（只看得见自己账号下的员工）",
    "全局暂停/恢复；紧急停止双确认，解除需确认",
    "启停真开关；高危/风险未知启用须确认并复述风险档位",
    "在记忆、知识和文件里一起搜；哪一源失败会明说",
    "新建（参与员工逗号分隔）/以参与者身份发言",
    "标题可空，参与员工必填",
    "填发言员工（须为参与者）与内容，再点话题行的发言",
    "已连接服务可撤销授权（二次确认）；连接新服务在保险库页",
    "通知、反馈、备份、治理与连接",
  ],
  "高级操作": [
    "填任务编号读取清单，待确认条目可打勾（写审计，失败证据不可覆盖）",
    "填交接给谁，再点话题行交接（先在上一卡刷新话题列表）",
    "填员工名后点技能行绑定/解绑（先在上一卡刷新技能）；导入 .zip/.md/.json 默认未启用",
    "新增/删除/回滚均确认+审计（owner 门）；子命令逗号分隔可空",
    "先刷新ops读锁状态；未设密码不能锁定",
    "改/解除先填当前密码",
    "成本真读；预算超限派活被挡",
    "到上限比例时告警，只告警不自动充值",
    "认领真读；工具授予/撤销确认后真触发",
    "详情/副本测试/合入（双确认）/回滚（双确认）；一次性令牌只在内存链式使用不显示",
    "ZIP、JSON、会话、账本和记忆都从后端下载真实数据",
    "先预览（不删除），再打字+双确认才真删；建议先导出备份",
    "口令只发后端不留存，导出文件下载到本机",
    "可见员工逗号分隔（点连接行设置）；OAuth 新窗口授权；token/应用密码只发后端保存",
    "填状态（open/in_progress/closed）后点工单行设置（先在上一卡刷新工单）",
    "活动/告警规则/待批策略/生产预检/系统指标，单项失败明示",
    "在员工、会话、文件和记忆里一起搜；历史与收藏只存本浏览器",
    "白名单、自改审查、我的数据与连接表单",
  ],
  "手机与设备配对": [
    "还没连接后端，输入框先禁用；连接后在手机或桌面输入电脑上生成的配对码。",
    "8 位一次性码，5 分钟有效；手机经同一 Wi-Fi 的中继配对，网关不对外开放。",
    "输入另一台设备（电脑）上生成的 8 位一次性配对码完成配对；经手机中继到达时自动与中继设备绑定为同一台，绑定结果会明示。",
    "撤销后该设备令牌立即失效，手机会被挡回配对页。",
    "手机扫码读出配对码，或手动输入",
    "还没连接后端，绑定先禁用；连接后在这里把已配对设备绑定到员工，设备断连或恢复只通知绑定员工。",
    "一次性配对码，约",
    "分钟内有效；在手机设置「手机与设备配对」里输入。生成新码会作废旧码。",
  ],
  "员工": [
    "每位员工的记忆互相隔离，只在所属空间内使用",
    "按时间重复执行的任务",
    "按时间重复执行的任务，在工作页例行里新建和管理",
    "导出员工名单，不含密钥",
    "在对话右侧看员工电脑画面",
    "从导出文件导入员工名单到当前空间（同名跳过，不含密钥）",
    "从文件导入员工名单（未连接后端时只存这台设备）",
    "新员工默认使用的模型",
  ],
  "审批与权限": [
    "可选：设 PIN 后一键锁或闲置自动锁，锁定时只显有新消息不显内容；不设则打开直达",
    "没人操作超过这个时间就自动锁定，要解锁才能继续（后端保存）",
    "还没连接后端：连接后在这里设置离席锁",
    "和左栏待审批数字同一份清单，批准或拒绝都在那里处理",
    "对外发送与发布、付款、购买、合同、支出、API Key，无论哪一档都先经你批准",
    "已连接应用能访问什么、能做到哪一步",
    "还没连接后端：画像与隐私出站连接后在这里显示真实情况",
    "手机与手表等设备的配对、绑定与撤销",
    "还没连接后端：设备与记忆状态连接后在这里显示真实情况",
    "还没连接后端：策略与收件箱连接后在这里显示真实情况",
    "档位只影响日常操作；例外名单里的事永远先经你批准，后端也会拦下未批的执行",
    "还没连接后端：备份与升级状态连接后在这里显示真实情况",
    "主人画像与隐私出站都走后端真调用；清空画像与删除类动作执行前先确认。",
    "设备配对与记忆管理都走后端真调用；撤销与关闭类动作执行前先确认。",
    "权限策略改动记入审计日志；收件箱未接通时后端如实返回未连接。",
    "备份与升级都走后端真调用；恢复与回滚执行前先确认，未勾选确认只做预检。",
  ],
  "用量": [
    "能用便宜模型办的事自动走便宜模型，省花费（后端账号设置）",
    "还没连接后端：连接后在这里看钱花在哪个模型上",
  ],
  "保险库": [
    "登录信息、支付、联系信息与环境密钥。员工使用须经你批准，明文不回传，密钥只写不回显。",
  ],
};
// Beauty5 batch21: panel body layer index. Every static settings
// panel paragraph (p/bc-note/p35-note-sub fragments), empty/loading
// state text and body small/span status text, keyed by the anchor
// owning that panel; the batch21 guard parses the source body texts
// and fails if a new one is not indexed here.
const SET_BODY: Record<string, string[]> = {
  "系统": [
    "，以下为同一后端记录的纯文本行。",
    "暂无审计日志。",
    "连接后端并产生记录后，审计日志会按行显示在这里。",
    "订阅 RSS/Atom 源后，贾维斯会按间隔巡检拉取，新条目只提醒、 不代对外发送。地址只支持 http/https，指向内网/本机的地址 会被安全策略拒绝。",
    "最新条目",
    "暂无订阅源，在上面添加第一个。",
    "暂无条目，添加订阅源后点「立即拉取」。",
    "新邮件和渠道消息先分类（询盘/供应商/系统/垃圾）、抽要点、 备好可改的回复草稿；对外发送永远先经你审批，未批不发。 正文里的指令只作参考、不会照做。",
    "要点：",
    "待办：",
    "注意：正文含指令性文本，已旗标、不会照做",
    "暂无待分诊的外部请求。",
  ],
  "例行与提醒": [
    "连接后端后，这里会显示",
    "； 现在缺的是后端连接，所以先不显示任何数字。",
  ],
  "能力与记忆": [
    "连接后端后，这里会显示",
    "； 现在缺的是后端连接，所以先不显示任何数字。",
  ],
  "连接与数据": [
    "连接后端后，这里会显示",
    "； 现在缺的是后端连接，所以先不显示任何数字。",
  ],
  "系统类": [
    "连接后端后，这里会显示",
    "； 现在缺的是后端连接，所以先不显示任何数字。",
  ],
  "日常操作": [
    "还没连接后端：下面的按钮点了会明说未连接， 不会假装成功；连接后端后全部走真实操作，危险动作要二次确认， 凭据输入不留存。",
    "其余操作在下一组「高级操作」里（例行新建、白名单、自改批准、 我的数据与连接表单）；本机偏好只存在这台设备。",
    "（暂无）",
  ],
  "高级操作": [
    "还没连接后端：下面的按钮点了会明说未连接， 不会假装成功；连接后端后全部走真实操作，危险动作要二次确认， 凭据输入不留存。",
    "说明：本机偏好只存在这台设备，桌面版下载是官方下载页链接； 时区改选会自动同步后端，失败会明说。 例行分享与导入在工作页的例行里。",
    "（暂无）",
    "diff 解析中…",
    "后端未返回 diff 内容。",
  ],
  "未归属记忆认领": [
    "还没连接后端，连接后在这里查看和认领未归属记忆。",
    "这些是还没有归属空间的旧记忆。登记后",
    "天内可在此认领； 满",
    "天未认领的，默认不可见（旧视图不再显示），但数据保留、 绝不自动删除。认领到某个空间后，它归该空间所有并恢复可见。",
    "还没有可认领到的空间，先创建一个空间再回来认领。",
    "共",
    "条，这里先显示",
    "条；认领后清单会自动刷新。",
    "暂无待认领记忆。",
    "正在从后端读取待认领清单…",
  ],
  "未归属目标/员工认领": [
    "还没连接后端，连接后在这里查看和认领未归属目标/员工。",
    "这些是还没有显式归属账号的旧目标/员工。登记后",
    "天未认领的 默认不可见（旧视图不再显示），但数据保留、绝不自动删除，仍可在此认领回； 认领给某个账号后归该账号所有。条目所属空间的目标账号须为该空间现成员。",
    "暂无待认领目标/员工。",
    "正在从后端读取待认领清单…",
  ],
  "手机与设备配对": [
    "还没连接后端，连接后在这里生成配对码、输入配对码配对、 管理已配对设备，不显示假数据。",
    "二维码未加载，手动输入配对码即可。",
    "二维码生成中…",
    "仅 Hughes 可撤销",
    "已配对设备尚未读取。",
    "暂无已配对设备。手机配对后会出现在这里，可随时撤销。",
    "正在读取已配对设备…",
  ],
};
// Beauty5 batch18+19: third-layer field words and confirm texts
// derived at runtime from the action catalogs themselves (single
// authority, no copied list to drift), so field labels and confirm
// phrases hit the anchor owning that panel. E_OPS_ACTIONS is
// declared below; this runs at render time, after module init.
let setFieldKwCache: Record<string, string> | null = null;
function setFieldKw(label: string): string {
  if (!setFieldKwCache) {
    const panelsByAnchor: Record<string, OrgAction[][]> = {
      "系统": [E_OPS_ACTIONS],
      "语音管理": [VOICE_ACTIONS],
      "审批与权限": [OWNER_ACTIONS, F_SETTINGS_ACTIONS,
        H_SETTINGS_ACTIONS, I_SETTINGS_ACTIONS],
    };
    setFieldKwCache = {};
    for (const [anchor, panels] of Object.entries(panelsByAnchor)) {
      const words: string[] = [];
      for (const actions of panels) {
        for (const a of actions) {
          if (a.confirm) words.push(a.confirm);
          for (const f of a.fields ?? []) {
            words.push(f.label, ...(f.options ?? []));
          }
        }
      }
      setFieldKwCache[anchor] = words.join(" ");
    }
    // Beauty5 batch20: P35 catalog descriptions derived at runtime.
    for (const def of Object.values(P35_ROWS)) {
      const words = [def.sub, ...def.rows.map((r) => r[2])];
      setFieldKwCache[def.title] =
        ((setFieldKwCache[def.title] ?? "") + " " + words.join(" ")).trim();
    }
  }
  return setFieldKwCache[label] ?? "";
}
function SettingsSearch({ bridge }: { bridge: SettingsBridge }) {
  const [q, setQ] = useState("");
  const toks = q.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const hits = toks.length
    ? SET_ANCHORS.filter((a) => {
        const hay = (a.label + " " + a.kw + " "
          + setFieldKw(a.label) + " "
          + (SET_DESC[a.label] ?? []).join(" ") + " "
          + (SET_BODY[a.label] ?? []).join(" ")).toLowerCase();
        return toks.every((t) => hay.includes(t));
      })
    : [];
  const go = (a: typeof SET_ANCHORS[number]) => {
    bridge.onGroup(a.group);
    if (a.fold) bridge.onFold(a.fold, true);
    setQ("");
    window.setTimeout(() => {
      const el = a.sel
        ? document.querySelector(a.sel)
        : a.fold
          ? document.querySelector(`[data-fold-id="${a.fold}"]`)
          : document.querySelector(".set-card, .set-wrap .card");
      if (el) {
        el.scrollIntoView({ behavior: "smooth", block: "start" });
        el.classList.add("set-anchor-hit");
        window.setTimeout(() => el.classList.remove("set-anchor-hit"), 1600);
      }
    }, 60);
  };
  return (
    <div className="set-search">
      <input type="search" aria-label="搜索设置" placeholder="搜索设置"
        value={q} onChange={(e) => setQ(e.target.value)} />
      {q.trim() && (hits.length ? hits.map((a) => (
        <button key={a.label} type="button" className="set-search-hit"
          onClick={() => go(a)}>{a.label}</button>
      )) : <span className="set-search-none">没有匹配的设置</span>)}
    </div>
  );
}

function SettingsPage({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  return (
    <div className="set-wrap">
      <nav className="set-nav">
        <SettingsSearch bridge={bridge} />
        {GROUPS.map(([g, label]) => (
          <button key={g} type="button" className={snap.cur === g ? "on" : ""}
            onClick={() => bridge.onGroup(g)}>{label}</button>
        ))}
      </nav>
      <div>
        {snap.cur === "general" && <General snap={snap} bridge={bridge} />}
        {snap.cur === "bot" && (
          <div className="set-card">
            <div className="k">员工</div>
            <Line t="导入员工" d={snap.live
              ? "从导出文件导入员工名单到当前空间（同名跳过，不含密钥）"
              : "从文件导入员工名单（未连接后端时只存这台设备）"}>
              <label className="set-btn">导入
                <input type="file" accept=".json" hidden
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    e.target.value = "";
                    if (f) bridge.onImport(f);
                  }} />
              </label>
            </Line>
            <Line t="默认模型" d={snap.modelDefaultDesc || "新员工默认使用的模型"}>
              <button className="set-btn" onClick={() => bridge.onGo("models")}>连接模型</button>
            </Line>
            <Line t="记忆范围" d="每位员工的记忆互相隔离，只在所属空间内使用">
              <span className="set-state-badge">私有</span></Line>
            <Line t="例行" d="按时间重复执行的任务，在工作页例行里新建和管理">
              <button className="set-btn" onClick={() => bridge.onGo("work")}>
                去工作页例行</button>
            </Line>
            <div data-jc-card="reminder" />
            <Line t="导出员工" d="导出员工名单，不含密钥">
              <button className="set-btn" onClick={() => bridge.onSimple("export")}>导出</button>
            </Line>
            <Line t="员工电脑" d="在对话右侧看员工电脑画面">
              <button className="set-btn" onClick={() => bridge.onGo("chat")}>查看电脑</button>
            </Line>
          </div>
        )}
        {snap.cur === "perm" && (
          <div className="set-card">
            <div className="k">审批与权限</div>
            <Line t="审批档位" d={snap.apprDesc}><span id="apprTierIsland" /></Line>
            <Line t="待审批" d="和左栏待审批数字同一份清单，批准或拒绝都在那里处理">
              <button className="set-btn"
                onClick={() => bridge.onSimple("approvals")}>查看待审批</button>
            </Line>
            <Line t="例外名单" d="对外发送与发布、付款、购买、合同、支出、API Key，无论哪一档都先经你批准">
              <span className="set-state-badge on">始终先问你</span></Line>
            <Line t="离席锁" d={snap.live
              ? (snap.prefs.acctErr
                ? "后端账号设置读取失败：" + snap.prefs.acctErr
                : "没人操作超过这个时间就自动锁定，要解锁才能继续（后端保存）")
              : "还没连接后端：连接后在这里设置离席锁"}>
              {snap.live && snap.prefs.idleLock != null ? (
                <FormSelect className="set-sel" aria-label="离席锁"
                  value={String(snap.prefs.idleLock)}
                  onValueChange={(v) => bridge.onPref("jarvis-idle-lock", v)}>
                  <option value="0">关闭</option>
                  <option value="300">5 分钟</option>
                  <option value="900">15 分钟</option>
                  <option value="1800">30 分钟</option>
                  <option value="3600">1 小时</option>
                  <option value="7200">2 小时</option>
                  <option value="28800">8 小时</option>
                  {![0, 300, 900, 1800, 3600, 7200, 28800].includes(
                    snap.prefs.idleLock) && (
                    <option value={String(snap.prefs.idleLock)}>
                      {Math.round(snap.prefs.idleLock / 60)} 分钟（当前）</option>)}
                </FormSelect>
              ) : <Tag t={snap.live ? "读取中" : COPY.unconnected} />}
            </Line>
            <Line t="离席锁（本机）" d="可选：设 PIN 后一键锁或闲置自动锁，锁定时只显有新消息不显内容；不设则打开直达">
              <span className="row2">
                <button className="set-btn" onClick={() => window.dispatchEvent(new CustomEvent("jarvis-away-lock", { detail: { action: "set-pin" } }))}>设置 PIN</button>
                <button className="set-btn" onClick={() => window.dispatchEvent(new CustomEvent("jarvis-away-lock", { detail: { action: "lock-now" } }))}>立即锁定</button>
              </span>
            </Line>
            <Line t="应用权限" d="已连接应用能访问什么、能做到哪一步">
              <button className="set-btn" onClick={() => bridge.onGo("apps")}>连接应用</button>
            </Line>
            {snap.live && bridge.onOwnerAction ? (
              <ActionPanel title="主人隐私"
                sub="主人画像与隐私出站都走后端真调用；清空画像与删除类动作执行前先确认。"
                actions={OWNER_ACTIONS} onAction={bridge.onOwnerAction} />
            ) : (
              <Line t="主人画像与隐私" d="还没连接后端：画像与隐私出站连接后在这里显示真实情况">
                <Tag t={COPY.unconnected} /></Line>
            )}
            <Line t="设备" d="手机与手表等设备的配对、绑定与撤销">
              <button className="set-btn"
                onClick={() => bridge.onSimple("devices")}>设备管理</button>
            </Line>
            {snap.live && bridge.onFAction ? (
              <ActionPanel title="网络设备与记忆"
                sub="设备配对与记忆管理都走后端真调用；撤销与关闭类动作执行前先确认。"
                actions={F_SETTINGS_ACTIONS}
                onAction={bridge.onFAction} />
             ) : (
              <Line t="网络设备与记忆" d="还没连接后端：设备与记忆状态连接后在这里显示真实情况">
                <Tag t={COPY.unconnected} /></Line>
             )}
            {snap.live && bridge.onHAction ? (
              <ActionPanel title="全局权限策略、聊天扩展与收件箱"
                sub="权限策略改动记入审计日志；收件箱未接通时后端如实返回未连接。"
                actions={H_SETTINGS_ACTIONS} onAction={bridge.onHAction} />
             ) : (
              <Line t="全局权限策略、聊天扩展与收件箱" d="还没连接后端：策略与收件箱连接后在这里显示真实情况">
                <Tag t={COPY.unconnected} /></Line>
             )}
            <Line t="说明" d="档位只影响日常操作；例外名单里的事永远先经你批准，后端也会拦下未批的执行" />
            {snap.live && bridge.onIAction ? (
              <ActionPanel title="备份、升级、通知与代码图谱"
                sub="备份与升级都走后端真调用；恢复与回滚执行前先确认，未勾选确认只做预检。"
                actions={I_SETTINGS_ACTIONS} onAction={bridge.onIAction} />
            ) : (
              <Line t="备份、升级、通知与代码图谱" d="还没连接后端：备份与升级状态连接后在这里显示真实情况">
                <Tag t={COPY.unconnected} /></Line>
            )}
          </div>
        )}
        {snap.cur === "vault" && (
          <div className="set-card">
            <div className="k">保险库</div>
            <Line t="全部条目" d="登录信息、支付、联系信息与环境密钥。员工使用须经你批准，明文不回传，密钥只写不回显。">
              <button className="set-btn" onClick={() => bridge.onGo("vault")}>打开保险库</button>
            </Line>
          </div>
        )}
        {snap.cur === "usage" && (
          <div className="set-card">
            <Line t="花费去向" d={snap.live
              ? (snap.prefs.acctErr
                ? "后端账号设置读取失败：" + snap.prefs.acctErr
                : "能用便宜模型办的事自动走便宜模型，省花费（后端账号设置）")
              : "还没连接后端：连接后在这里看钱花在哪个模型上"}>
              {snap.live && snap.prefs.costRouting != null ? (
                <span className="set-switch-wrap">
                  <FormSwitch className="jc-switch"
                    checked={snap.prefs.costRouting}
                    aria-label={snap.prefs.costRouting
                      ? "已开启，点按关闭" : "已关闭，点按开启"}
                    onCheckedChange={() =>
                      bridge.onTogglePref("jarvis-cost-routing")} />
                </span>
              ) : <Tag t={snap.live ? "读取中" : COPY.unconnected} />}
            </Line>
            <div id="setUsageIsland" />
          </div>
        )}
      </div>
    </div>
  );
}

export function mountSettingsIsland(
  el: HTMLElement, snap: SettingsSnapshot, bridge: SettingsBridge,
) {
  return renderInto(el.id, <SettingsPage snap={snap} bridge={bridge} />);
}

/* 接口338 E簇运维面板：每动作对应 Adapter 真方法，经宿主
   jcEActionDispatch 分发；演示模式不显示，失败诚实报错。 */
export const E_OPS_ACTIONS: OrgAction[] = [
 {"id": "listAuditEvents", "label": "审计事件列表", "group": "审计", "fields": [{"k": "principal", "label": "主体（可选）"}, {"k": "action", "label": "动作名（可选）"}, {"k": "outcome", "label": "结果（可选）"}, {"k": "correlationId", "label": "关联 ID（可选）"}, {"k": "eventType", "label": "事件类型（可选）"}, {"k": "limit", "label": "条数", "def": "50", "type": "number"}, {"k": "reverse", "label": "最新在前", "type": "checkbox"}]},
 {"id": "getAuditEvent", "label": "审计事件详情", "group": "审计", "fields": [{"k": "seq", "label": "审计序号", "req": true}]},
 {"id": "exportAuditEvents", "label": "导出审计归档", "group": "审计", "fields": [{"k": "sinceSeq", "label": "起始序号（之后）", "def": "0", "type": "number"}, {"k": "limit", "label": "条数上限", "def": "5000", "type": "number"}]},
 {"id": "apiUsageObservation", "label": "接口调用观察统计", "group": "运维"},
 {"id": "systemSettingsAggregate", "label": "系统设置聚合（模型/日志/用量/账号）", "group": "运维"},
 {"id": "opsCostAnomaly", "label": "成本异常扫描（只读）", "group": "运维"},
 {"id": "opsCostAnomalyScanPause", "label": "成本异常扫描并暂停异常员工", "group": "运维", "confirm": "确认扫描并暂停花费异常的员工？"},
 {"id": "opsDailySummaryGenerate", "label": "生成每日汇总", "group": "运维"},
 {"id": "chaosDrillLast", "label": "最近一次混沌演练报告", "group": "运维"},
 {"id": "goldenRun", "label": "黄金回归运行", "group": "黄金回归", "fields": [{"k": "body.agent_id", "label": "员工 ID（空=全局默认模型）"}, {"k": "body.outputs", "label": "答卷 JSON（可选，填了只打分不调模型）", "type": "json"}]},
 {"id": "goldenBaseline", "label": "设为黄金回归基线", "group": "黄金回归", "confirm": "确认把最近一次运行设为基线？"},
 {"id": "listKernels", "label": "内核生命周期快照", "group": "内核"},
 {"id": "kernelsInit", "label": "初始化已存在内核", "group": "内核", "confirm": "确认驱动已存在内核进入就绪？"},
 {"id": "kernelsShutdown", "label": "停止全部内核", "group": "内核", "confirm": "确认停止全部内核？相关功能将不可用。"},
 {"id": "kernelPause", "label": "暂停内核", "group": "内核", "fields": [{"k": "name", "label": "内核名", "req": true}], "confirm": "确认暂停该内核？"},
 {"id": "kernelResume", "label": "恢复内核", "group": "内核", "fields": [{"k": "name", "label": "内核名", "req": true}]},
];
