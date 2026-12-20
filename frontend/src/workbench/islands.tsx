// JARVIS workbench islands: roster + chat message list.
// Rendering logic adapted from OpenMausBot bot-panel rows / ChatRows and
// Rakazo chat column (Apache-2.0); state authority stays with the JARVIS
// adapter/store bridge — islands only render structured snapshots and emit
// intents. No HTML-string channel: avatars, empty states, approvals and
// suggestions all arrive as data and render as React nodes.
import React, { useEffect, useState } from "react";
import { createRoot, type Root } from "react-dom/client";
import { flushSync } from "react-dom";
import { splitMarkdownBlocks } from "./markdown-stream-blocks";
import {
  initialTranscriptFollow,
  transitionTranscriptFollow,
  wantsJumpToLatest,
  type TranscriptFollow,
} from "./transcript-follow";
import { EmptyState } from "./state-island";

export interface IslandEmployee {
  id: string; name: string; role: string; dept: string;
  status: string; statusLabel: string; statusColor: string;
  avatarSrc: string; avatarAlt: string;
  preview: string; unread: boolean; pinned: boolean;
}
export interface IslandMessage {
  from: string; text: string; time?: string; kind?: string; decided?: string;
  dir?: string;
}
export interface IslandApproval {
  requestId: string; title: string; detail: string; reserved: boolean;
}
export interface RosterSnapshot {
  employees: IslandEmployee[]; sel: string; query: string;
  spaceFilter: string; hiddenCount: number; total: number;
}
export interface ChatSnapshot {
  employee: IslandEmployee | null; messages: IslandMessage[];
  approvals: IslandApproval[]; suggestions: string[]; emptyCreate: boolean;
  kindLabels: Record<string, [string, string]>;
  // Ninth batch C (A-class session resume): older-history cursor state
  // from GET /v1/chat/history (page_size/before/olderCursor). Absent =
  // no older page known (demo mode or history not loaded yet).
  older?: { hasMore: boolean; loading: boolean };
}
interface Bridge {
  onPick(id: string): void;
  onCreate(): void;
  onUnhideAll(): void;
  onClearSpace(): void;
  onDecideApproval(index: number, ok: boolean): void;
  onDecidePermissionApproval(requestId: string, ok: boolean): void;
  onSuggestion(text: string): void;
  onLoadOlder(): void;
}
declare global { interface Window { JarvisIslands?: unknown } }

function Avatar({ employee }: { employee: IslandEmployee }) {
  return (
    <span className="av">
      <span className={"face av-anim-" + employee.status}>
        <img loading="lazy" decoding="async" src={employee.avatarSrc} alt={employee.avatarAlt} />
      </span>
      <span className="dot" style={{ background: employee.statusColor }} />
    </span>
  );
}

// Thirteenth batch A: roster show-more windowing (single authority in
// this island). The host snapshot stays the full filtered list; only
// rendering is windowed so hundreds of employees do not mount hundreds
// of rows (avatar imgs) at once. Search/space change resets the
// window; the selected employee is always inside the window.
const ROSTER_WINDOW = 80;
function Roster({ snap, bridge }: { snap: RosterSnapshot; bridge: Bridge }) {
  const [limit, setLimit] = useState(ROSTER_WINDOW);
  useEffect(() => { setLimit(ROSTER_WINDOW); },
    [snap.query, snap.spaceFilter]);
  if (!snap.employees.length) {
    if (!snap.total && !snap.query)
      return (
        <div className="empty-create">
          <button className="btn-p" onClick={() => bridge.onCreate()}>＋ 创建第一位员工</button>
        </div>
      );
    if (snap.query)
      return <EmptyState className="roster-empty-note" text="没有找到这位员工" />;
    if (snap.spaceFilter)
      return (
        <EmptyState variant="page" className="roster-space-empty"
          title="这个空间还没有成员" text="员工都在其他空间，或还没入职这个空间。"
          actionLabel="显示全部空间" onAction={() => bridge.onClearSpace()} />
      );
  }
  const selIdx = snap.employees.findIndex((e) => e.id === snap.sel);
  const shown = Math.min(snap.employees.length,
    Math.max(limit, selIdx + 1));
  const visible = snap.employees.slice(0, shown);
  let lastDept = "";
  return (
    <>
      {visible.map((e) => {
        const head = e.dept !== lastDept ? ((lastDept = e.dept), <div className="sec" key={"s" + e.dept}>{e.dept}</div>) : null;
        return (
          <React.Fragment key={e.id}>
            {head}
            <button className={"bot" + (snap.sel === e.id ? " sel" : "")} data-bot-id={e.id}
              onClick={() => bridge.onPick(e.id)}>
              <Avatar employee={e} />
              <span className="tx">
                <span className="nm"><b>{e.name}</b><span>{e.role}</span></span>
                {e.unread
                  ? <span className="pv pv-unread">● 未读</span>
                  : <span className="pv pv-st" style={{ color: e.statusColor }}>{e.preview}</span>}
              </span>
            </button>
          </React.Fragment>
        );
      })}
      {shown < snap.employees.length && (
        <button className="bot" onClick={() => setLimit(limit + ROSTER_WINDOW)}>
          <span className="tx"><span className="pv">
            显示更多（已显示 {shown} / {snap.employees.length} 位）</span></span>
        </button>
      )}
      {snap.hiddenCount > 0 && !snap.query && (
        <button className="bot" onClick={() => bridge.onUnhideAll()}>
          <span className="tx"><span className="pv">已隐藏 {snap.hiddenCount} 位 · 点此显示</span></span>
        </button>
      )}
    </>
  );
}

// Safe inline markdown subset (Hermes mdHTML semantics, structured React
// nodes instead of an HTML-string channel): **bold**, `code`, [text](https://…).
function inlineMd(text: string, keyBase: string): React.ReactNode[] {
  const out: React.ReactNode[] = [];
  const re = /\*\*([^*]+)\*\*|`([^`]+)`|\[([^\]]+)\]\((https?:[^)\s]+)\)/g;
  let last = 0, m: RegExpExecArray | null, i = 0;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    if (m[1] !== undefined) out.push(<b key={keyBase + i++}>{m[1]}</b>);
    else if (m[2] !== undefined) out.push(<code key={keyBase + i++}>{m[2]}</code>);
    else out.push(<a key={keyBase + i++} href={m[4]} target="_blank" rel="noreferrer">{m[3]}</a>);
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}
function MessageBody({ text }: { text: string }) {
  const blocks = splitMarkdownBlocks(text);
  if (!blocks || blocks.length <= 1) return <>{inlineMd(text, "m")}</>;
  return <>{blocks.map((b, i) => <span key={i} className="jc-stream-block">{inlineMd(b, "b" + i)}</span>)}</>;
}

function Chat({ snap, bridge }: { snap: ChatSnapshot; bridge: Bridge }) {
  const e = snap.employee;
  const msgs = snap.messages.filter((m) => m && typeof m.text === "string" && m.text !== "undefined");
  if (snap.emptyCreate)
    return (
      <div className="empty-create">
        <button className="btn-p" onClick={() => bridge.onCreate()}>＋ 创建第一位员工</button>
      </div>
    );
  return (
    <>
      {snap.older?.hasMore && (
        <div className="jc-older-row">
          <button type="button" className="chip" disabled={snap.older.loading}
            onClick={() => bridge.onLoadOlder()}>
            {snap.older.loading ? "正在加载更早消息…" : "加载更早消息"}
          </button>
        </div>
      )}
      {snap.approvals.map((a) => (
        <div className="kindcard kind-approval" key={a.requestId}>
          <div className="kk">审批请求{a.reserved ? " · 保留边界（Hughes 确认）" : ""}</div>
          {a.title}
          {a.detail && <div>{a.detail}</div>}
          <div className="acts">
            <button className="ok" onClick={() => bridge.onDecidePermissionApproval(a.requestId, true)}>批准</button>
            <button className="no" onClick={() => bridge.onDecidePermissionApproval(a.requestId, false)}>拒绝</button>
          </div>
        </div>
      ))}
      {msgs.map((m, i) => {
        if (m.kind && snap.kindLabels[m.kind]) {
          const [label, cls] = snap.kindLabels[m.kind];
          return (
            <div className={"kindcard " + cls} key={i}>
              <div className="kk">{label}</div>
              <MessageBody text={m.text} />
              {m.kind === "approval" && !m.decided ? (
                <div className="acts">
                  <button className="ok" onClick={() => bridge.onDecideApproval(i, true)}>批准</button>
                  <button className="no" onClick={() => bridge.onDecideApproval(i, false)}>拒绝</button>
                </div>
              ) : m.decided ? (
                <div className="kind-decided">{m.decided}</div>
              ) : null}
              <time>{m.time ?? ""}</time>
            </div>
          );
        }
        const prev = msgs[i - 1], next = msgs[i + 1];
        const cont = !!(prev && !prev.kind && prev.from === m.from);
        const tail = !(next && !next.kind && next.from === m.from);
        const time = tail ? <time>{m.time ?? ""}</time> : null;
        if (m.from === "me")
          return <div className={"msg me" + (cont ? " cont" : "")} key={i}><div><div className="bub" dir={m.dir}><MessageBody text={m.text} /></div>{time}</div></div>;
        return (
          <div className={"msg" + (cont ? " cont" : "")} key={i}>
            {cont ? <div className="mav-sp" /> : (
              <div className="mav">
                {e && <img loading="lazy" decoding="async" src={e.avatarSrc} alt={e.avatarAlt} />}
              </div>
            )}
            <div>
              {!cont && <div className="who"><b>{e?.name ?? "AI 员工"}</b>{e ? " · " + e.role : ""}</div>}
              <div className="bub" dir={m.dir}><MessageBody text={m.text} /></div>
              {time}
            </div>
          </div>
        );
      })}
      {snap.suggestions.length > 0 && (
        <div className="suggest-row">
          {snap.suggestions.map((t) => (
            <button className="chip suggest-chip" key={t} onClick={() => bridge.onSuggestion(t)}>{t}</button>
          ))}
        </div>
      )}
    </>
  );
}

// Transcript follow: only auto-scroll while following (OpenMausBot logic),
// replacing the old unconditional scrollTop=1e6 on every token.
export function followScroll(container: HTMLElement | null, state: { follow: TranscriptFollow }) {
  if (!container) return;
  if (state.follow.mode === "following") container.scrollTop = container.scrollHeight;
}
export function noteUserScroll(container: HTMLElement, state: { follow: TranscriptFollow }) {
  const atEnd = container.scrollHeight - container.scrollTop - container.clientHeight < 80;
  state.follow = transitionTranscriptFollow(state.follow, { type: atEnd ? "reachedEnd" : "navigated" });
  return wantsJumpToLatest(state.follow);
}

const roots = new Map<string, Root>();
export function renderInto(id: string, node: React.ReactNode) {
  const el = document.getElementById(id);
  if (!el) return false;
  let root = roots.get(id);
  if (root && !el.firstChild) { try { root.unmount(); } catch { /* already gone */ } roots.delete(id); root = undefined; }
  if (!root || (root as any)._jcEl !== el) {
    root = createRoot(el);
    (root as any)._jcEl = el;
    roots.set(id, root);
  }
  // Synchronous commit: host code mounts nested islands (usage /
  // approval slots inside settings) and reads layout right after a
  // render; an async commit would race those mounts.
  flushSync(() => root.render(<>{node}</>));
  return true;
}

export function mountIslands(bridge: Bridge) {
  const api = {
    renderRoster(id: string, snap: RosterSnapshot) {
      return renderInto(id, <Roster snap={snap} bridge={bridge} />);
    },
    renderChat(id: string, snap: ChatSnapshot) {
      return renderInto(id, <Chat snap={snap} bridge={bridge} />);
    },
    followScroll, noteUserScroll,
    initialFollow: () => ({ follow: initialTranscriptFollow(true) }),
  };
  window.JarvisIslands = api;
  return api;
}
