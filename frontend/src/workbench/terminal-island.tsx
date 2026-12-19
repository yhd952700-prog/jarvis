// Terminal island: per-bot approval-gated terminal face.
//
// Session/scrollback logic extracted from Hermes terminal
// (MIT, Copyright (c) 2025 Nous Research; upstream f475d8c5,
// apps/desktop terminal surface): a persistent session that is
// restored on return (not recreated), a structured scrollback of
// past commands with their outcomes, follow-the-end scrolling that
// releases when the reader scrolls up, and command-history recall
// with ArrowUp/ArrowDown. Electron IPC is not carried over.
//
// xterm is deliberately NOT introduced: the JARVIS backend contract
// is not a pty stream. It is argv-only request/response
// (POST /v1/desktop-control/bots/{id}/terminal/sessions[/{sid}/commands|close],
// GET  /v1/desktop-control/bots/{id}/terminal for state + history),
// every command needs its own approval_id, and output is already
// ANSI/control sanitized server-side. An xterm surface would imply
// a live pty that does not exist; if a pty stream contract lands,
// xterm enters as a direct dependency with SBOM/licence entries.
//
// State authority stays with the page store (compCache) +
// JarvisAdapter terminal channels (single channel, no duplicate);
// this island renders a structured snapshot and emits intents.
// No session / flag off is shown honestly; nothing is fabricated.
// No HTML-string channel, no component-local style.
import React, { useEffect, useRef, useState } from "react";

/** Raw entry as the backend/host store holds it: executed history
 * entries are the backend shape verbatim; pending/note/error are
 * host notes. Normalization for display lives here, not in the page. */
export interface TerminalEntry {
  command?: string;
  status?: string;
  approval_id?: string;
  exit_code?: number | null;
  timed_out?: boolean;
  stdout?: { text?: string; truncated?: boolean } | string;
  stderr?: { text?: string; truncated?: boolean } | string;
  duration_ms?: number | null;
  ts?: number;
  note?: string;
}

export interface TerminalSnapshot {
  enabled: boolean;
  connected: boolean;
  reason: string;
  sessionActive: boolean;
  restored: boolean;
  pendingApproval: string;
  busy: boolean;
  entries: TerminalEntry[];
}

export interface TerminalBridge {
  onStart(): void;
  onClose(): void;
  onSubmit(command: string): void;
  onExecute(command: string, approvalId: string): void;
}

const STATUS_LABEL: Record<string, string> = {
  pending: "待批单已建，未执行",
  executed: "已执行",
  note: "",
  error: "失败",
};

function textOf(v: TerminalEntry["stdout"]): string {
  return typeof v === "string" ? v : v?.text || "";
}
function truncatedOf(entry: TerminalEntry): boolean {
  const a = typeof entry.stdout === "object" ? entry.stdout?.truncated : false;
  const b = typeof entry.stderr === "object" ? entry.stderr?.truncated : false;
  return !!(a || b);
}

function EntryView({ entry }: { entry: TerminalEntry }) {
  const status = entry.status || "executed";
  const meta: string[] = [];
  if (STATUS_LABEL[status]) meta.push(STATUS_LABEL[status]);
  if (status === "executed") {
    meta.push("退出码 " + (entry.exit_code == null ? "—" : entry.exit_code));
    if (entry.timed_out) meta.push("超时");
    if (entry.duration_ms != null) meta.push(entry.duration_ms + "ms");
  }
  if (entry.approval_id) meta.push("批准号 " + entry.approval_id);
  if (entry.ts) meta.push(new Date(entry.ts * 1000).toLocaleTimeString());
  const stdout = textOf(entry.stdout);
  const stderr = textOf(entry.stderr);
  return (
    <div>
      {entry.command && <div>{"$ " + entry.command}</div>}
      {meta.length > 0 && <div className="bc-note">{meta.join(" · ")}</div>}
      {entry.note && <div>{entry.note}</div>}
      {stdout && <div>{stdout}</div>}
      {stderr && <div>{"[stderr]\n" + stderr}</div>}
      {truncatedOf(entry) && (
        <div className="bc-note">输出过长，后端已截断（truncated）。</div>
      )}
    </div>
  );
}

export function TerminalView({
  snap,
  bridge,
}: {
  snap: TerminalSnapshot;
  bridge: TerminalBridge;
}) {
  const [cmd, setCmd] = useState("");
  const [appr, setAppr] = useState("");
  const [recall, setRecall] = useState(-1);
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const followingRef = useRef(true);

  // Follow-the-end (Hermes/transcript-follow logic): stay pinned to
  // the newest entry unless the reader has scrolled up to read back.
  useEffect(() => {
    const el = scrollRef.current;
    if (el && followingRef.current) el.scrollTop = el.scrollHeight;
  }, [snap.entries.length]);

  function onScroll() {
    const el = scrollRef.current;
    if (!el) return;
    followingRef.current =
      el.scrollHeight - el.scrollTop - el.clientHeight < 40;
  }

  const history = snap.entries
    .map((e) => e.command || "")
    .filter((c) => c !== "");

  function onCmdKeyDown(ev: React.KeyboardEvent<HTMLInputElement>) {
    if (ev.key === "ArrowUp" && history.length) {
      ev.preventDefault();
      const next = recall < 0 ? history.length - 1 : Math.max(0, recall - 1);
      setRecall(next);
      setCmd(history[next]);
    } else if (ev.key === "ArrowDown" && recall >= 0) {
      ev.preventDefault();
      const next = recall + 1;
      if (next >= history.length) {
        setRecall(-1);
        setCmd("");
      } else {
        setRecall(next);
        setCmd(history[next]);
      }
    } else if (ev.key === "Enter") {
      ev.preventDefault();
      if (cmd.trim() && !snap.busy) bridge.onSubmit(cmd);
    }
  }

  return (
    <>
      <h4>终端</h4>
      {snap.enabled || snap.connected ? (
        <>
          <div className="st">
            每命令须逐条审批：先提交生成待批单，批准后凭批准号执行一次，未批准不执行。
            {snap.sessionActive && snap.restored
              ? "已恢复后端既有会话与历史。"
              : ""}
          </div>
          <div className="row2">
            {snap.sessionActive ? (
              <button
                type="button"
                disabled={snap.busy}
                onClick={() => bridge.onClose()}
              >
                关闭终端会话
              </button>
            ) : (
              <button
                type="button"
                disabled={snap.busy}
                onClick={() => bridge.onStart()}
              >
                开启终端会话
              </button>
            )}
          </div>
          {snap.sessionActive && (
            <>
              <div className="row2">
                <input
                  value={cmd}
                  placeholder="输入命令（先建待批单，↑ 回溯历史）"
                  aria-label="终端命令"
                  onChange={(ev) => {
                    setCmd(ev.target.value);
                    setRecall(-1);
                  }}
                  onKeyDown={onCmdKeyDown}
                />
                <button
                  type="button"
                  disabled={snap.busy}
                  onClick={() => bridge.onSubmit(cmd)}
                >
                  提交审批
                </button>
              </div>
              <div className="row2">
                <input
                  value={appr}
                  placeholder={snap.pendingApproval || "批准号"}
                  aria-label="批准号"
                  onChange={(ev) => setAppr(ev.target.value)}
                />
                <button
                  type="button"
                  disabled={snap.busy}
                  onClick={() =>
                    bridge.onExecute(cmd, appr || snap.pendingApproval)
                  }
                >
                  批准后执行
                </button>
              </div>
            </>
          )}
        </>
      ) : (
        <div className="st">
          终端未启用：后端开关默认关，开启后这里才能建会话；现在不假装已接通。
          {snap.reason ? "（" + snap.reason + "）" : ""}
        </div>
      )}
      {snap.entries.length > 0 && (
        <div
          className="bc-term-out"
          ref={scrollRef}
          onScroll={onScroll}
          aria-label="终端历史"
        >
          {snap.entries.map((entry, i) => (
            <EntryView entry={entry} key={i} />
          ))}
        </div>
      )}
    </>
  );
}
