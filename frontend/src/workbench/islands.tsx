// JARVIS workbench islands: roster + chat message list.
// Rendering logic adapted from OpenMausBot bot-panel rows / ChatRows and
// Rakazo chat column (Apache-2.0); state authority stays with the JARVIS
// adapter/store bridge — islands only render structured snapshots and emit
// intents. No HTML-string channel: avatars, empty states, approvals and
// suggestions all arrive as data and render as React nodes.
import React from "react";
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
import { VirtualRows } from "./virtual-list";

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

// Roster rows render through the sole virtual-rows authority
// (virtual-list.tsx, TanStack Virtual MIT): hundreds of employees
// mount only the visible rows (plus overscan); the host snapshot
// stays the full filtered backend list. Department heads and the
// hidden-count footer are rows of the same list — no show-more
// window, no second rendering path.
type RosterRow =
  | { kind: "head"; dept: string }
  | { kind: "bot"; employee: IslandEmployee }
  | { kind: "hidden"; count: number };
function Roster({ snap, bridge }: { snap: RosterSnapshot; bridge: Bridge }) {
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
  const rows: RosterRow[] = [];
  let lastDept = "";
  for (const e of snap.employees) {
    if (e.dept !== lastDept) { lastDept = e.dept; rows.push({ kind: "head", dept: e.dept }); }
    rows.push({ kind: "bot", employee: e });
  }
  if (snap.hiddenCount > 0 && !snap.query)
    rows.push({ kind: "hidden", count: snap.hiddenCount });
  return (
    <VirtualRows
      count={rows.length}
      estimateSize={(i) => (rows[i].kind === "head" ? 30 : 64)}
      getItemKey={(i) => {
        const r = rows[i];
        return r.kind === "bot" ? "bot:" + r.employee.id
          : r.kind === "head" ? "head:" + r.dept : "hidden";
      }}
      renderRow={(i) => {
        const r = rows[i];
        if (r.kind === "head") return <div className="sec">{r.dept}</div>;
        if (r.kind === "hidden")
          return (
            <button className="bot" onClick={() => bridge.onUnhideAll()}>
              <span className="tx"><span className="pv">已隐藏 {r.count} 位 · 点此显示</span></span>
            </button>
          );
        const e = r.employee;
        return (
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
        );
      }}
    />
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

// Chat transcript rows render through the sole virtual-rows
// authority (virtual-list.tsx, TanStack Virtual MIT, dynamic
// measurement for variable-height bubbles): thousands of messages
// mount only the visible rows. Older-history loader, approval
// cards and suggestion chips are rows of the same list; message
// grouping (cont/tail) still reads neighbours from the full
// snapshot. Row gap matches the shell .col gap (12px).
type ChatRow =
  | { kind: "older" }
  | { kind: "approval"; approval: IslandApproval }
  | { kind: "msg"; index: number }
  | { kind: "suggest" };
function Chat({ snap, bridge }: { snap: ChatSnapshot; bridge: Bridge }) {
  const e = snap.employee;
  const msgs = snap.messages.filter((m) => m && typeof m.text === "string" && m.text !== "undefined");
  if (snap.emptyCreate)
    return (
      <div className="empty-create">
        <button className="btn-p" onClick={() => bridge.onCreate()}>＋ 创建第一位员工</button>
      </div>
    );
  const rows: ChatRow[] = [];
  if (snap.older?.hasMore) rows.push({ kind: "older" });
  for (const a of snap.approvals) rows.push({ kind: "approval", approval: a });
  msgs.forEach((_, i) => rows.push({ kind: "msg", index: i }));
  if (snap.suggestions.length > 0) rows.push({ kind: "suggest" });
  return (
    <VirtualRows
      count={rows.length}
      gap={12}
      estimateSize={(i) => (rows[i].kind === "msg" ? 76 : 48)}
      getItemKey={(i) => {
        const r = rows[i];
        return r.kind === "msg" ? "msg:" + r.index
          : r.kind === "approval" ? "approval:" + r.approval.requestId
          : r.kind;
      }}
      renderRow={(rowIndex) => {
        const r = rows[rowIndex];
        if (r.kind === "older")
          return (
            <div className="jc-older-row">
              <button type="button" className="chip" disabled={snap.older?.loading}
                onClick={() => bridge.onLoadOlder()}>
                {snap.older?.loading ? "正在加载更早消息…" : "加载更早消息"}
              </button>
            </div>
          );
        if (r.kind === "approval") {
          const a = r.approval;
          return (
            <div className="kindcard kind-approval">
              <div className="kk">审批请求{a.reserved ? " · 保留边界（Hughes 确认）" : ""}</div>
              {a.title}
              {a.detail && <div>{a.detail}</div>}
              <div className="acts">
                <button className="ok" onClick={() => bridge.onDecidePermissionApproval(a.requestId, true)}>批准</button>
                <button className="no" onClick={() => bridge.onDecidePermissionApproval(a.requestId, false)}>拒绝</button>
              </div>
            </div>
          );
        }
        if (r.kind === "suggest")
          return (
            <div className="suggest-row">
              {snap.suggestions.map((t) => (
                <button className="chip suggest-chip" key={t} onClick={() => bridge.onSuggestion(t)}>{t}</button>
              ))}
            </div>
          );
        const i = r.index;
        const m = msgs[i];
        if (m.kind && snap.kindLabels[m.kind]) {
          const [label, cls] = snap.kindLabels[m.kind];
          return (
            <div className={"kindcard " + cls}>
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
          return <div className={"msg me" + (cont ? " cont" : "")}><div><div className="bub" dir={m.dir}><MessageBody text={m.text} /></div>{time}</div></div>;
        return (
          <div className={"msg" + (cont ? " cont" : "")}>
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
      }}
    />
  );
}

// Transcript follow: only auto-scroll while following (OpenMausBot logic),
// replacing the old unconditional scrollTop=1e6 on every token.
export function followScroll(container: HTMLElement | null, state: { follow: TranscriptFollow }) {
  if (!container || state.follow.mode !== "following") return;
  // .stream/.ph-stream carry CSS scroll-behavior:smooth; following
  // must land instantly (same adaptation as the shell landBottom),
  // otherwise a long virtual transcript glides for seconds.
  container.scrollTo({ top: container.scrollHeight, behavior: "instant" as ScrollBehavior });
  // Virtual rows measure after mount and the total height settles
  // over the next frames; keep re-pinning (bounded) until the
  // height is stable so following lands at the true bottom.
  let last = container.scrollHeight, frames = 0;
  const pin = () => {
    if (state.follow.mode !== "following" || frames++ > 12) return;
    container.scrollTo({ top: container.scrollHeight, behavior: "instant" as ScrollBehavior });
    if (container.scrollHeight !== last) {
      last = container.scrollHeight;
      requestAnimationFrame(pin);
    }
  };
  requestAnimationFrame(pin);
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
