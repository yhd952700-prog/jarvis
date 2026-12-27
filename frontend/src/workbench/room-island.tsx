// Multi-employee collaboration room island (shared threads).
// Rendering logic adapted from OpenMausBot room feed / GroupView and
// src/lib/room-speaker.ts + room-members.ts @ a6a2b8b4 (Apache-2.0,
// enterprise/ not read): speaker header only when the speaker changes,
// handoff events as system lines, member picking keeps existing order
// then appends new picks. Handoff / needs-you shape follows Paperclip
// coordinator handoffs @ 76e93e69 (MIT). State authority stays with the
// JARVIS adapter/store bridge: the island renders a structured snapshot
// and emits intents; it never invents threads, members or messages.
// Backend contract: GET/POST /v1/threads/shared, GET /v1/threads/shared/{id},
// POST /v1/threads/{id}/message, POST /v1/threads/{id}/handoff.
// Visibility/permission is decided server-side (E11 owner subtree);
// the bridge only offers same-Space employees as participants.
import React, { useState } from "react";
import { createRoot, type Root } from "react-dom/client";
import { EmptyState, LoadingSkeleton } from "./state-island";

export interface RoomThread {
  id: string; title: string; participants: string[];
  activeBot: string; count: number;
}
export interface RoomMessage {
  botName: string; content: string; kind: string; createdAt: string;
}
export interface RoomCurrent {
  id: string; title: string; participants: string[];
  activeBot: string; messages: RoomMessage[];
}
export interface RoomSnapshot {
  live: boolean;
  spaceLabel: string;
  employees: string[];
  threads: RoomThread[];
  current: RoomCurrent | null;
  loading: boolean;
  busy: boolean;
  error: string;
  notice: string;
}
export interface RoomBridge {
  onOpen(id: string): void;
  onBack(): void;
  onCreate(title: string, participants: string[]): void;
  onSend(text: string): void;
  onHandoff(toBot: string): void;
  onRefresh(): void;
}

// OpenMausBot room-members nextMemberIds: keep current order for members
// still picked, then append newly picked in roster order.
function nextParticipants(current: string[], picked: Set<string>, order: string[]): string[] {
  return [
    ...current.filter((n) => picked.has(n)),
    ...order.filter((n) => picked.has(n) && !current.includes(n)),
  ];
}

// OpenMausBot room-speaker botTextShowsSpeaker, name-keyed: a speaker
// header shows for the first message and whenever the speaker changes
// (system/handoff lines break the run).
function showsSpeaker(messages: RoomMessage[], index: number): boolean {
  const m = messages[index];
  if (!m || m.kind === "event") return false;
  for (let i = index - 1; i >= 0; i--) {
    const prev = messages[i];
    if (prev.kind === "event") return true;
    return prev.botName !== m.botName;
  }
  return true;
}

export function RoomIslandView({ snap, bridge }: { snap: RoomSnapshot; bridge: RoomBridge }) {
  const [title, setTitle] = useState("");
  const [picked, setPicked] = useState<string[]>([]);
  const [draft, setDraft] = useState("");
  if (!snap.live)
    return (
      <div className="jc-room">
        <EmptyState variant="page" title="还没有共享话题"
          text="共享话题还没有连接后端。连接后多位员工在同一话题协作，这里不显示假话题。" />
      </div>
    );
  const cur = snap.current;
  if (cur) {
    const others = cur.participants.filter((n) => n !== cur.activeBot);
    return (
      <div className="jc-room">
        <div className="row2">
          <button type="button" onClick={() => bridge.onBack()}>← 全部话题</button>
          <button type="button" disabled={snap.busy} onClick={() => bridge.onRefresh()}>刷新</button>
        </div>
        <p className="st">
          参与：{cur.participants.join("、") || "—"} · 当前负责：{cur.activeBot || "—"}
          {snap.spaceLabel ? " · " + snap.spaceLabel : ""}
        </p>
        {snap.error && <div className="err" role="alert">{snap.error}</div>}
        {snap.notice && <p className="st" role="status">{snap.notice}</p>}
        <div className="jc-room-msgs">
          {cur.messages.length === 0 && <EmptyState className="st" text="暂无消息。" />}
          {cur.messages.map((m, i) =>
            m.kind === "event" ? (
              <p className="jc-room-event" key={i}>{m.content}</p>
            ) : (
              <div className="jc-room-msg" key={i}>
                {showsSpeaker(cur.messages, i) && (
                  <div className="who"><b>{m.botName || "系统"}</b>
                    {m.botName === cur.activeBot ? " · 当前负责" : ""}</div>
                )}
                <div className="bub">{m.content}</div>
                {m.createdAt && <time>{m.createdAt}</time>}
              </div>
            ),
          )}
        </div>
        <div className="row2">
          <input value={draft} placeholder={"以" + (cur.activeBot || "当前员工") + "名义发言"}
            aria-label="话题发言"
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.nativeEvent.isComposing && draft.trim() && !snap.busy) {
                bridge.onSend(draft.trim()); setDraft("");
              }
            }} />
          <button type="button" className="primary" disabled={!draft.trim() || snap.busy}
            onClick={() => { bridge.onSend(draft.trim()); setDraft(""); }}>
            {snap.busy ? "发送中…" : "发言"}
          </button>
        </div>
        {others.length > 0 && (
          <div className="row2" aria-label="交接给">
            <span className="st">交接给：</span>
            {others.map((n) => (
              <button type="button" key={n} disabled={snap.busy}
                onClick={() => bridge.onHandoff(n)}>{n}</button>
            ))}
          </div>
        )}
      </div>
    );
  }
  const pickedSet = new Set(picked);
  return (
    <div className="jc-room">
      <div className="row2">
        <button type="button" disabled={snap.busy} onClick={() => bridge.onRefresh()}>刷新</button>
        {snap.spaceLabel && <span className="st">{snap.spaceLabel} · 只同空间员工可参加</span>}
      </div>
      {snap.loading && <LoadingSkeleton label="正在加载共享话题…" rows={2} className="st" />}
      {snap.error && <div className="err" role="alert">{snap.error}</div>}
      {snap.notice && <p className="st" role="status">{snap.notice}</p>}
      {!snap.loading && snap.threads.length === 0 && <EmptyState className="st" text="暂无共享话题。" />}
      {snap.threads.map((t) => (
        <button type="button" className="team-row" key={t.id} onClick={() => bridge.onOpen(t.id)}>
          <span>
            <b>{t.title}</b>
            <small>{t.participants.join("、")} · 当前 {t.activeBot || "—"}</small>
          </span>
          <span className="st">{t.count} 条</span>
        </button>
      ))}
      <h4 className="jc-modal-h4">新建共享话题</h4>
      <div className="row2">
        <input value={title} placeholder="话题标题（可空）" aria-label="话题标题"
          onChange={(e) => setTitle(e.target.value)} />
      </div>
      <div className="row2" role="group" aria-label="参与员工">
        {snap.employees.map((n) => (
          <button type="button" key={n} aria-pressed={pickedSet.has(n)}
            className={pickedSet.has(n) ? "primary" : ""}
            onClick={() => {
              const next = new Set(pickedSet);
              if (next.has(n)) next.delete(n); else next.add(n);
              setPicked(nextParticipants(picked, next, snap.employees));
            }}>{n}</button>
        ))}
        {snap.employees.length === 0 && <span className="st">当前空间还没有可参加的员工。</span>}
      </div>
      <div className="row2">
        <button type="button" className="primary" disabled={!picked.length || snap.busy}
          onClick={() => bridge.onCreate(title.trim(), picked)}>
          {snap.busy ? "创建中…" : "＋ 创建话题"}
        </button>
      </div>
    </div>
  );
}

const roots = new Map<string, Root>();
export function mountRoomIsland(bridge: RoomBridge) {
  return {
    renderRoom(id: string, snap: RoomSnapshot) {
      const el = document.getElementById(id);
      if (!el) return false;
      let root = roots.get(id);
      if (root && !el.firstChild) { try { root.unmount(); } catch { /* gone */ } roots.delete(id); root = undefined; }
      if (!root || (root as any)._jcEl !== el) {
        root = createRoot(el);
        (root as any)._jcEl = el;
        roots.set(id, root);
      }
      root.render(<RoomIslandView snap={snap} bridge={bridge} />);
      return true;
    },
  };
}
