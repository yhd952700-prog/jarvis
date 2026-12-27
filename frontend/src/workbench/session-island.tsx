// Session history island (list / pin / find / view / export).
// Logic adapted from Hermes session hooks (MIT, upstream f475d8c5,
// apps/desktop/src/app/session + web SessionsPage: reconcile a server
// session list against local view prefs, dropping stale pins instead of
// resurrecting deleted sessions) and Rakazo thread find/pin shape
// (Apache-2.0, upstream 1cf4ae33, chat-find / message-pins: pinned
// threads first, find jumps to the matching thread). State authority
// stays with the JARVIS adapter/store bridge; the island renders a
// structured snapshot and emits intents only.
// Backend contract (existing single adapter channel, no new transport):
//   GET  /v1/chat/sessions            listChatSessions
//   GET  /v1/sessions/search          searchChatSessions
//   GET  /v1/chat/history?session_id= loadHistoryBySession
//   POST /v1/chat/export              exportChat
//   PATCH /v1/chat/sessions/{id}      renameChatSession
//   DELETE /v1/chat/sessions/{id}     deleteChatSession
//   POST /v1/chat/sessions/{id}/compact    compactChatSession (fe10)
//   POST /v1/chat/sessions/{id}/undo-last  undoLastTurn (fe10)
// The chat panel shell (title bar + session/room mount points) also
// lives here (sixth batch B): it replaces the host's jcPanel HTML-string
// singleton; session and room islands keep their own mount divs inside
// one shell, toggled by mode, so neither unmounts the other.
// Pin has no backend endpoint; like the employee pin it is a local view
// preference (jarvis-session-pins-v1) and is labelled as such in the UI.
// Search/export/view/rename/delete are real backend calls via the bridge.
import React, { useState } from "react";
import { createRoot, type Root } from "react-dom/client";
import { flushSync } from "react-dom";
import { EmptyState, LoadingSkeleton } from "./state-island";
import { loadAssist } from "./assist-loader";

export interface SessionRow {
  id: string; title: string; owner: string; pinned: boolean;
  count?: number;
  // Hermes lifecycle (backend truth via adapter): ended sessions
  // refuse sends (409); only active rows offer the end entry.
  lifecycle?: "active" | "ended";
}
export interface SessionHit {
  sessionId: string; snippet: string; role: string;
}
export interface SessionMessage { role: string; text: string; seq: number }
export interface SessionSnapshot {
  live: boolean;
  mode: "list" | "detail" | "search";
  sessions: SessionRow[];
  total: number;
  loading: boolean;
  busy: boolean;
  error: string;
  notice: string;
  detail: { id: string; title: string; messages: SessionMessage[] } | null;
  search: { query: string; hits: SessionHit[]; degraded: boolean; notice: string } | null;
}
export interface SessionBridge {
  onView(id: string): void;
  onBack(): void;
  onPin(id: string, pinned: boolean): void;
  onExport(id: string): void;
  onRename(id: string, title: string): void;
  onDelete(id: string): void;
  onCompact(id: string): void;
  onEnd(id: string): void;
  onUndoLast(id: string): void;
  onSearch(query: string): void;
  onRefresh(): void;
}
export interface SessionToolsBridge {
  onSessions(): void;
  onSearch(): void;
  onExportAll(): void;
  onShared(): void;
}

// Hermes session reconcile: server list is truth; pins for sessions the
// server no longer returns are dropped, pinned rows float first in
// their server order, the rest keep server order (stable, no resort
// churn on refresh).
export function reconcileSessions(
  rows: Array<{ id: string; title: string; owner: string; count?: number;
    lifecycle?: "active" | "ended" }>,
  pinnedIds: string[],
): SessionRow[] {
  const pins = new Set(pinnedIds);
  const mapped = rows.map((r) => ({ ...r, pinned: pins.has(r.id) }));
  return [
    ...mapped.filter((r) => r.pinned),
    ...mapped.filter((r) => !r.pinned),
  ];
}

export interface SessionToolsState { hasMessages: boolean; live: boolean }

// T5: session history lives only here (welcome entry removed);
// search/export are disabled with a reason before the first message
// instead of opening an empty dead end.
export function SessionToolsView({ bridge, state }:
  { bridge: SessionToolsBridge; state?: SessionToolsState }) {
  const st = state ?? { hasMessages: true, live: true };
  return (
    <>
      <button type="button" className="chip jc-tool-pill"
        title="会话记录（搜索与导出都在里面）"
        onClick={() => bridge.onSessions()}>会话</button>
      <button type="button" className="chip jc-tool-pill"
        disabled={!st.hasMessages}
        title={st.hasMessages ? "搜索消息" : "还没有消息，先发第一条再搜索"}
        onClick={() => bridge.onSearch()}>搜索消息</button>
      <button type="button" className="chip jc-tool-pill"
        disabled={!st.hasMessages}
        title={st.hasMessages ? "导出会话记录" : "还没有消息，先发第一条再导出"}
        onClick={() => bridge.onExportAll()}>导出</button>
      <button type="button" className="chip jc-tool-pill"
        title={st.live ? "共享话题" : "共享话题连接后端后可用，点开看说明"}
        onClick={() => bridge.onShared()}>共享话题</button>
    </>
  );
}

export function SessionIslandView({ snap, bridge }: { snap: SessionSnapshot; bridge: SessionBridge }) {
  const [query, setQuery] = useState("");
  const [renaming, setRenaming] = useState("");
  const [title, setTitle] = useState("");
  const [copyState, setCopyState] = useState("");
  const searchBox = (
    <div className="row2">
      <input value={query} placeholder="搜索消息（中文至少 2 字）" aria-label="搜索消息"
        onChange={(e) => setQuery(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.nativeEvent.isComposing && query.trim() && !snap.busy) bridge.onSearch(query.trim());
        }} />
      <button type="button" disabled={!query.trim() || snap.busy}
        onClick={() => bridge.onSearch(query.trim())}>搜索</button>
    </div>
  );
  if (snap.mode === "detail" && snap.detail) {
    const d = snap.detail;
    return (
      <div className="jc-sessions">
        <div className="row2">
          <button type="button" onClick={() => bridge.onBack()}>← 全部会话</button>
          <button type="button" disabled={snap.busy} onClick={() => bridge.onExport(d.id)}>导出此会话</button>
          <button type="button" disabled={d.messages.length === 0}
            title="把本会话记录复制到剪贴板"
            onClick={() => {
              const text = d.messages
                .map((m) => (m.role === "user" ? "你：" : "员工：") + m.text)
                .join("\n\n");
              loadAssist()
                .then((mod) => mod.copyText(text))
                .then((ok) => setCopyState(ok
                  ? "已复制 " + d.messages.length + " 条"
                  : "复制失败：浏览器拒绝剪贴板"))
                .catch(() =>
                  setCopyState("复制失败：剪贴板组件加载失败"));
            }}>{copyState || "复制记录"}</button>
          {snap.live && (
            <>
              <button type="button" disabled={snap.busy}
                title="把更早消息折进持久化摘要（历史不删，下轮上下文更省）"
                onClick={() => bridge.onCompact(d.id)}>压缩上下文</button>
              <button type="button" disabled={snap.busy || d.messages.length === 0}
                title="删除最后一轮问答（历史与上下文；工具副作用/审计/用量不撤回）"
                onClick={() => bridge.onUndoLast(d.id)}>撤回上一轮</button>
            </>
          )}
        </div>
        {snap.notice && <p className="st" role="status">{snap.notice}</p>}
        {snap.error && <div className="err" role="alert">{snap.error}</div>}
        {snap.loading && <LoadingSkeleton label="正在加载会话记录…" rows={2} className="st" />}
        {!snap.loading && d.messages.length === 0 && <EmptyState className="st" text="暂无消息。" />}
        {d.messages.map((m, i) => (
          <p key={m.seq || i}><b>{m.role === "user" ? "你" : "员工"}：</b>{m.text}</p>
        ))}
      </div>
    );
  }
  return (
    <div className="jc-sessions">
      {searchBox}
      {snap.mode === "search" && snap.search && (
        <div aria-label="搜索结果">
          <div className="row2">
            <button type="button" onClick={() => bridge.onBack()}>← 全部会话</button>
            <span className="st">「{snap.search.query}」命中 {snap.search.hits.length} 条</span>
          </div>
          {snap.search.degraded && <p className="st">搜索降级中，结果可能较慢/不完整。</p>}
          {snap.search.notice && <p className="st">{snap.search.notice}</p>}
          {snap.busy && <LoadingSkeleton label="正在搜索后端…" rows={2} className="st" />}
          {!snap.busy && snap.search.hits.length === 0 && <EmptyState className="st" text="没有命中。" />}
          {snap.search.hits.map((h, i) => (
            <div className="jc-session-row" key={h.sessionId + i}>
              <span><b>{h.sessionId}</b><small>{h.snippet}</small></span>
              <button type="button" onClick={() => bridge.onView(h.sessionId)}>查看</button>
            </div>
          ))}
        </div>
      )}
      {snap.mode === "list" && (
        <>
          <div className="row2">
            <button type="button" disabled={snap.busy} onClick={() => bridge.onRefresh()}>刷新</button>
            <button type="button" disabled={snap.busy} onClick={() => bridge.onExport("")}>导出全部会话</button>
            <span className="st">
              {snap.live ? "真实后端会话" : "本机会话"} · 共 {snap.total} 个
            </span>
          </div>
          {!snap.live && <p className="st">会话只存本机；连接后显示后端会话列表，置顶为本机偏好。</p>}
          {snap.loading && <LoadingSkeleton label="正在加载后端会话…" rows={2} className="st" />}
          {snap.error && <div className="err" role="alert">{snap.error}</div>}
          {snap.notice && <p className="st" role="status">{snap.notice}</p>}
          {!snap.loading && snap.sessions.length === 0 && <EmptyState className="st" text="暂无会话。" />}
          {snap.sessions.map((s) => (
            <div className="jc-session-row" key={s.id}>
              <span>
                <b>{s.pinned ? "📌 " : ""}{s.title}</b>
                <small>{s.id}{s.owner ? " · " + s.owner : ""}
                  {typeof s.count === "number" ? " · " + s.count + " 条" : ""}
                  {s.lifecycle === "ended"
                    ? " · 已结束（不能再发送）" : ""}</small>
              </span>
              {renaming === s.id ? (
                <span className="row2">
                  <input value={title} aria-label="新会话标题" maxLength={64}
                    onChange={(e) => setTitle(e.target.value)} />
                  <button type="button" disabled={!title.trim() || snap.busy}
                    onClick={() => { bridge.onRename(s.id, title.trim()); setRenaming(""); }}>保存</button>
                  <button type="button" onClick={() => setRenaming("")}>取消</button>
                </span>
              ) : (
                <span className="row2">
                  <button type="button" aria-pressed={s.pinned}
                    onClick={() => bridge.onPin(s.id, !s.pinned)}>
                    {s.pinned ? "取消置顶" : "置顶"}</button>
                  <button type="button" onClick={() => bridge.onView(s.id)}>查看</button>
                  <button type="button" disabled={snap.busy}
                    onClick={() => bridge.onExport(s.id)}>导出</button>
                  {snap.live && (
                    <>
                      <button type="button" disabled={snap.busy}
                        onClick={() => { setRenaming(s.id); setTitle(s.title); }}>改名</button>
                      {s.lifecycle !== "ended" && (
                        <button type="button" disabled={snap.busy}
                          title="结束这个会话（历史保留，之后不能再发送）"
                          onClick={() => bridge.onEnd(s.id)}>
                          结束会话</button>)}
                      <button type="button" className="jc-danger" disabled={snap.busy}
                        onClick={() => bridge.onDelete(s.id)}>删除</button>
                    </>
                  )}
                </span>
              )}
            </div>
          ))}
        </>
      )}
    </div>
  );
}

const roots = new Map<string, Root>();
function renderInto(id: string, node: React.ReactNode) {
  const el = document.getElementById(id);
  if (!el) return false;
  let root = roots.get(id);
  if (root && !el.firstChild) { try { root.unmount(); } catch { /* gone */ } roots.delete(id); root = undefined; }
  if (!root || (root as any)._jcEl !== el) {
    root = createRoot(el);
    (root as any)._jcEl = el;
    roots.set(id, root);
  }
  root.render(node);
  return true;
}

export function mountSessionIsland(bridge: SessionBridge, tools: SessionToolsBridge) {
  return {
    renderSessions(id: string, snap: SessionSnapshot) {
      return renderInto(id, <SessionIslandView snap={snap} bridge={bridge} />);
    },
    renderTools(id: string, state?: SessionToolsState) {
      return renderInto(id, <SessionToolsView bridge={tools} state={state} />);
    },
    reconcileSessions,
  };
}

export interface ChatPanelState {
  open: boolean;
  title: string;
  mode: "session" | "room";
}

function ChatPanelView({ state, onClose }:
  { state: ChatPanelState; onClose(): void }) {
  return (
    <div className="jc-chat-panel" id="jcChatPanel"
      style={{ display: state.open ? "flex" : "none" }}>
      <div className="jc-chat-panel-card">
        <div className="jc-chat-panel-head">
          <b id="jcChatPanelTitle">{state.title}</b>
          <button type="button" className="jc-chat-panel-close" aria-label="关闭" onClick={onClose}>×</button>
        </div>
        <div className="jc-chat-panel-body">
          <div id="jcSessionIsland"
            style={{ display: state.mode === "session" ? "" : "none" }} />
          <div id="jcRoomIsland"
            style={{ display: state.mode === "room" ? "" : "none" }} />
        </div>
      </div>
    </div>
  );
}

export function mountChatPanel(el: HTMLElement, onClose: () => void) {
  const root = createRoot(el);
  let state: ChatPanelState = { open: false, title: "聊天", mode: "session" };
  // flushSync: host renders session/room into the panel mount divs
  // right after open(); an async panel render would wipe that
  // nested root on first open (empty session panel).
  const render = () =>
    flushSync(() => root.render(
      <ChatPanelView state={state} onClose={onClose} />));
  render();
  return {
    open(title: string, mode: "session" | "room") {
      state = { open: true, title, mode };
      render();
    },
    close() { state = { ...state, open: false }; render(); },
  };
}
