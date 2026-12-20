// Log line composition + lazy chunk loader (islands side).
//
// The viewer itself (@tanstack/react-virtual + anser) lives in the
// independent log-viewer.tsx chunk; this module only composes
// sanitized ANSI lines from structured snapshots and dynamic-
// imports the chunk same-origin when a log face opens (same
// pattern as the xterm terminal chunk). No actor/target/detail
// raw strings ever enter a line: audit lines carry time, action
// enum, category and detail key count only.
import type { LogLine, LogViewerProps } from "./log-viewer";

export type { LogLine };

const ESC = "\u001b[";
const RESET = ESC + "0m";
const DIM = ESC + "2m";
const BOLD = ESC + "1m";
const COLOR: Record<string, string> = {
  member: ESC + "36m",     // cyan
  bot: ESC + "35m",        // magenta
  absorb: ESC + "32m",     // green
  other: ESC + "33m",      // yellow
  ok: ESC + "32m",
  warn: ESC + "33m",
  error: ESC + "31m",      // red
  info: ESC + "36m",
};

export interface AuditLineSnap {
  ts: string; action: string; cat: string; detailCount: number;
}

const AUDIT_CAT_LABEL: Record<string, string> = {
  member: "成员", bot: "Bot", absorb: "记忆吸收", other: "其他",
};

export function auditLogLines(rows: AuditLineSnap[]): LogLine[] {
  return rows.map((r) => {
    const label = AUDIT_CAT_LABEL[r.cat] || AUDIT_CAT_LABEL.other;
    const color = COLOR[r.cat] || COLOR.other;
    const tail = r.detailCount > 0 ? " · 详情 " + r.detailCount + " 项" : "";
    return {
      ansi: DIM + r.ts + RESET + " " + color + BOLD + label + RESET +
        " " + r.action + DIM + tail + RESET,
      plain: r.ts + " " + label + " " + r.action + tail,
      level: label,
    };
  });
}

export interface StepLineSnap { title: string; sub: string }

export function stepLogLines(steps: StepLineSnap[]): LogLine[] {
  return steps.map((s) => {
    const text = (s.title + " " + s.sub).toLowerCase();
    const level = /fail|error|失败|异常|denied|拒绝/.test(text)
      ? "失败"
      : /warn|警告|超时|timeout|pending|待/.test(text) ? "提醒" : "正常";
    const color = level === "失败" ? COLOR.error
      : level === "提醒" ? COLOR.warn : COLOR.ok;
    const sub = s.sub ? " · " + s.sub : "";
    return {
      ansi: color + BOLD + level + RESET + " " + s.title + DIM + sub + RESET,
      plain: level + " " + s.title + sub,
      level,
    };
  });
}

type LogViewerModule = {
  mount: (el: HTMLElement, props: LogViewerProps) => () => void;
};

let logViewerModule: Promise<LogViewerModule> | null = null;

export function loadLogViewer(): Promise<LogViewerModule> {
  if (!logViewerModule) {
    const url = new URL("assets/log-viewer.js", document.baseURI).href;
    logViewerModule = import(/* @vite-ignore */ url) as
      Promise<LogViewerModule>;
  }
  return logViewerModule;
}
