// xterm terminal chunk: lazy-loaded presentation layer for the
// right-zone terminal face (trigger candidate, Hughes 2026-12-19:
// mature code awaiting a trigger gets installed too).
//
// @xterm/xterm + @xterm/addon-fit (MIT, xterm.js authors) render the
// REAL backend history/output. The backend contract is still NOT a
// pty stream: argv-only request/response, every command needs its
// own approval_id, output is ANSI/control sanitized server-side
// (see terminal-island.tsx). This chunk therefore never fabricates
// a live shell: it re-renders the structured snapshot it is given,
// labels itself as a presentation layer, and routes typed input
// through the existing bridge intents only -- Enter submits for
// approval (onSubmit), Ctrl+Enter executes with the pending
// approval id (onExecute). Nothing executes without approval.
// State authority stays with the page store + JarvisAdapter terminal
// channels (single channel); this chunk holds no session state.
// Built as an independent ES chunk (own React) into
// ui2-clean/assets/, synced to ui2-workbench/assets/, and dynamic-
// imported same-origin from /ui2 only when the terminal face opens,
// so the first-screen islands IIFE carries zero xterm weight.
import React, { useEffect, useRef } from "react";
import { createRoot, type Root } from "react-dom/client";
import { Terminal } from "@xterm/xterm";
// @ts-expect-error -- addon-fit typings use ambient module decl.; runtime ESM exports FitAddon (verified lib/addon-fit.mjs)
import { FitAddon } from "@xterm/addon-fit";
// @ts-expect-error -- vite ?inline asset, no ambient type in this repo
import xtermCss from "@xterm/xterm/css/xterm.css?inline";
import type {
  TerminalBridge,
  TerminalEntry,
  TerminalSnapshot,
} from "./terminal-types";

export type { TerminalBridge, TerminalEntry, TerminalSnapshot };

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

// Defense in depth: backend already sanitizes, but history text must
// never drive the terminal (no ANSI/control spoofing from output).
function clean(text: string): string {
  return text
    .replace(/\x1b\[[0-9;?]*[ -/]*[@-~]/g, "")
    .replace(/\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)/g, "")
    .replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/g, "");
}
function lines(text: string): string {
  return clean(text).replace(/\r\n/g, "\n").replace(/\n/g, "\r\n");
}

function renderHistory(term: Terminal, snap: TerminalSnapshot): void {
  term.reset();
  const dim = "\x1b[2m";
  const bold = "\x1b[1m";
  const off = "\x1b[0m";
  if (!snap.entries.length) {
    term.write(dim + "（暂无终端历史；命令经审批执行后，真实输出显示在这里）" + off + "\r\n");
  }
  for (const entry of snap.entries) {
    const status = entry.status || "executed";
    if (entry.command) term.write(bold + "$ " + clean(entry.command) + off + "\r\n");
    const meta: string[] = [];
    if (STATUS_LABEL[status]) meta.push(STATUS_LABEL[status]);
    if (status === "executed") {
      meta.push("退出码 " + (entry.exit_code == null ? "—" : entry.exit_code));
      if (entry.timed_out) meta.push("超时");
      if (entry.duration_ms != null) meta.push(entry.duration_ms + "ms");
    }
    if (entry.approval_id) meta.push("批准号 " + entry.approval_id);
    if (entry.ts) meta.push(new Date(entry.ts * 1000).toLocaleTimeString());
    if (meta.length) term.write(dim + clean(meta.join(" · ")) + off + "\r\n");
    if (entry.note) term.write(lines(entry.note) + "\r\n");
    const stdout = textOf(entry.stdout);
    const stderr = textOf(entry.stderr);
    if (stdout) term.write(lines(stdout).replace(/\r\n$/, "") + "\r\n");
    if (stderr) term.write("[stderr]\r\n" + lines(stderr).replace(/\r\n$/, "") + "\r\n");
    if (truncatedOf(entry))
      term.write(dim + "输出过长，后端已截断（truncated）。" + off + "\r\n");
  }
}

function cssVar(name: string, fallback: string): string {
  try {
    const v = getComputedStyle(document.documentElement)
      .getPropertyValue(name).trim();
    return v || fallback;
  } catch {
    return fallback;
  }
}

export function XtermTerminalView({
  snap,
  bridge,
}: {
  snap: TerminalSnapshot;
  bridge: TerminalBridge;
}) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const termRef = useRef<Terminal | null>(null);
  const snapRef = useRef(snap);
  snapRef.current = snap;
  const bridgeRef = useRef(bridge);
  bridgeRef.current = bridge;
  const lineRef = useRef("");
  const recallRef = useRef(-1);
  const sigRef = useRef("");

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;
    if (!document.querySelector("style[data-jarvis-xterm]")) {
      const style = document.createElement("style");
      style.dataset.jarvisXterm = "1";
      style.textContent = xtermCss as string;
      document.head.appendChild(style);
    }
    const term = new Terminal({
      convertEol: false,
      cursorBlink: true,
      disableStdin: false,
      fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
      fontSize: 12,
      scrollback: 2000,
      theme: {
        background: cssVar("--comp-bg", "#111418"),
        foreground: cssVar("--comp-ink", "#e6e6e6"),
        cursor: cssVar("--comp-ink", "#e6e6e6"),
      },
    });
    const fit = new FitAddon();
    term.loadAddon(fit);
    term.open(host);
    termRef.current = term;
    const doFit = () => { try { fit.fit(); } catch { /* hidden */ } };
    doFit();
    const ro = typeof ResizeObserver !== "undefined"
      ? new ResizeObserver(doFit) : null;
    ro?.observe(host);

    const prompt = () => {
      if (snapRef.current.sessionActive) term.write("$ " + lineRef.current);
    };
    const redrawLine = () => {
      term.write("\r\x1b[K$ " + lineRef.current);
    };
    renderHistory(term, snapRef.current);
    sigRef.current = JSON.stringify(snapRef.current.entries);
    prompt();

    // Line editing only: typed text is a local input line, never a
    // shell. Enter = submit for approval; Ctrl+Enter = execute with
    // the pending approval id; both go through the existing bridge.
    const dataSub = term.onData((data) => {
      const s = snapRef.current;
      if (!s.sessionActive || s.busy) return;
      const history = s.entries.map((e) => e.command || "").filter(Boolean);
      for (const ch of data) {
        if (ch === "\r" || ch === "\n") {
          const cmd = lineRef.current;
          term.write("\r\n");
          lineRef.current = "";
          recallRef.current = -1;
          if (cmd.trim()) bridgeRef.current.onSubmit(cmd);
          prompt();
        } else if (ch === "\x7f" || ch === "\b") {
          if (lineRef.current) {
            lineRef.current = lineRef.current.slice(0, -1);
            redrawLine();
          }
        } else if (ch === "\x03") { // Ctrl+C clears the input line only
          lineRef.current = "";
          recallRef.current = -1;
          term.write("^C\r\n");
          prompt();
        } else if (ch >= " " && ch !== "\x1b") {
          lineRef.current += ch;
          term.write(ch);
        }
      }
    });
    const keySub = term.onKey(({ domEvent }) => {
      const s = snapRef.current;
      if (!s.sessionActive || s.busy) return;
      const history = s.entries.map((e) => e.command || "").filter(Boolean);
      if (domEvent.key === "ArrowUp" && history.length) {
        domEvent.preventDefault();
        recallRef.current = recallRef.current < 0
          ? history.length - 1 : Math.max(0, recallRef.current - 1);
        lineRef.current = history[recallRef.current];
        redrawLine();
      } else if (domEvent.key === "ArrowDown" && recallRef.current >= 0) {
        domEvent.preventDefault();
        recallRef.current += 1;
        lineRef.current = recallRef.current >= history.length
          ? "" : history[recallRef.current];
        if (recallRef.current >= history.length) recallRef.current = -1;
        redrawLine();
      } else if (domEvent.key === "Enter" && domEvent.ctrlKey) {
        domEvent.preventDefault();
        const cmd = lineRef.current;
        if (cmd.trim() && s.pendingApproval) {
          term.write("\r\n");
          lineRef.current = "";
          recallRef.current = -1;
          bridgeRef.current.onExecute(cmd, s.pendingApproval);
          prompt();
        }
      }
    });
    return () => {
      dataSub.dispose();
      keySub.dispose();
      ro?.disconnect();
      term.dispose();
      termRef.current = null;
    };
    // Mount once; snapshot updates flow through the effect below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const term = termRef.current;
    if (!term) return;
    const sig = JSON.stringify(snap.entries);
    if (sig === sigRef.current) return;
    sigRef.current = sig;
    renderHistory(term, snap);
    if (snap.sessionActive) term.write("$ " + lineRef.current);
    term.scrollToBottom();
  }, [snap]);

  return (
    <div>
      <div className="bc-note">
        xterm 呈现层（非实时 pty）：上方为后端真实历史与输出；
        在终端内输入后回车＝提交审批，不直接执行；
        批准后可用 Ctrl+Enter 凭待批号执行，或用上方批准号执行。
      </div>
      <div
        ref={hostRef}
        className="bc-term-xterm"
        aria-label="终端历史（xterm）"
        style={{ height: 220, borderRadius: 12, overflow: "hidden" }}
      />
    </div>
  );
}

export interface XtermTerminalHandle {
  update(props: TerminalSnapshot, bridge?: TerminalBridge): void;
  unmount(): void;
}

/** Lazy-chunk entry: mount(el, props, bridge) with its own React. */
export function mount(
  el: HTMLElement,
  props: TerminalSnapshot,
  bridge: TerminalBridge,
): XtermTerminalHandle {
  const root: Root = createRoot(el);
  let curBridge = bridge;
  root.render(<XtermTerminalView snap={props} bridge={curBridge} />);
  return {
    update(next: TerminalSnapshot, nextBridge?: TerminalBridge) {
      if (nextBridge) curBridge = nextBridge;
      root.render(<XtermTerminalView snap={next} bridge={curBridge} />);
    },
    unmount() {
      root.unmount();
    },
  };
}
export default mount;
