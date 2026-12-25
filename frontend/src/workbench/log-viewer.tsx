// Log viewer lazy chunk: the sole log-line surface (audit log in
// settings, task execution log modal; terminal presentation stays
// with the xterm chunk -- one function, one authority).
//
// Mature open source, no hand-rolled core:
// - @tanstack/react-virtual (MIT) virtual scrolling, so hundreds of
//   audit/replay lines render only the visible window;
// - anser (MIT) ANSI SGR parsing into structured spans, rendered as
//   React text nodes only -- no HTML-string channel anywhere.
// Built as an independent ES module (own React) to
// ui2-clean/assets/log-viewer.js, synced to ui2-workbench/assets/
// by ui2-clean/sync-workbench.py and dynamic-imported same-origin
// from /ui2 only when a log face opens; the first-screen islands
// IIFE never imports this entry, so it adds zero first-screen
// weight. Data authority stays with the host adapter single
// channel; this chunk receives sanitized lines (time/action/
// category/counts -- never actor/target/detail raw strings) and
// emits no business intents beyond close.
import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { useVirtualizer } from "@tanstack/react-virtual";
import Anser from "anser";
import { COPY } from "./copy";

export interface LogLine {
  /** ANSI SGR coloured line text. */
  ansi: string;
  /** Plain text twin used for search/filter (no escape codes). */
  plain: string;
  /** Filter bucket label, e.g. 成员 / Bot / 失败. */
  level: string;
}

export interface LogViewerProps {
  lines: LogLine[];
  emptyText?: string;
  height?: number;
}

export interface LogViewerBridge {
  onClose?: () => void;
}

const ROW_H = 22;

function spanStyle(entry: {
  fg: string | null; bg: string | null;
  fg_truecolor: string | null; bg_truecolor: string | null;
  decorations: string[];
}): React.CSSProperties {
  const style: React.CSSProperties = {};
  const fg = entry.fg_truecolor || entry.fg;
  const bg = entry.bg_truecolor || entry.bg;
  if (fg) style.color = "rgb(" + fg + ")";
  if (bg) style.backgroundColor = "rgb(" + bg + ")";
  for (const d of entry.decorations || []) {
    if (d === "bold") style.fontWeight = 700;
    else if (d === "dim") style.opacity = 0.62;
    else if (d === "italic") style.fontStyle = "italic";
    else if (d === "underline") style.textDecoration = "underline";
    else if (d === "strikethrough") style.textDecoration = "line-through";
    else if (d === "hidden") style.visibility = "hidden";
  }
  return style;
}

function AnsiLine({ ansi }: { ansi: string }) {
  const parts = useMemo(
    () => Anser.ansiToJson(ansi, { json: true, remove_empty: true }),
    [ansi]);
  return (
    <>
      {parts.map((p, i) => (
        <span key={i} style={spanStyle(p)}>{p.content}</span>
      ))}
    </>
  );
}

export function LogViewer({ lines, emptyText, height }: LogViewerProps) {
  const [query, setQuery] = useState("");
  const [level, setLevel] = useState("");
  const [follow, setFollow] = useState(false);
  const scrollRef = useRef<HTMLDivElement | null>(null);

  const levels = useMemo(() => {
    const seen: string[] = [];
    for (const l of lines) if (l.level && !seen.includes(l.level)) {
      seen.push(l.level);
    }
    return seen;
  }, [lines]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return lines.filter((l) =>
      (!level || l.level === level) &&
      (!q || l.plain.toLowerCase().includes(q)));
  }, [lines, query, level]);

  const virtualizer = useVirtualizer({
    count: filtered.length,
    getScrollElement: () => scrollRef.current,
    estimateSize: () => ROW_H,
    overscan: 12,
  });

  // Follow-the-end: only when the reader opted in; never yank the
  // scroll position while they are reading back / filtering.
  useEffect(() => {
    if (follow && filtered.length) {
      virtualizer.scrollToIndex(filtered.length - 1, { align: "end" });
    }
  }, [follow, filtered.length, virtualizer]);

  const chip = (id: string, label: string) => (
    <button key={id || "all"} type="button" className="set-btn"
      aria-pressed={level === id}
      style={level === id
        ? { borderColor: "var(--amber)", color: "var(--amber)",
            fontWeight: 700 }
        : undefined}
      onClick={() => setLevel(id)}>{label}</button>
  );

  return (
    <div data-log-viewer="">
      <div style={{ display: "flex", flexWrap: "wrap", gap: 6,
        alignItems: "center", margin: "6px 0" }}>
        <input className="set-sel" type="search" value={query}
          aria-label="搜索日志" placeholder="搜索日志…"
          style={{ flex: "1 1 160px", minWidth: 120 }}
          onChange={(e) => setQuery(e.target.value)} />
        {levels.length > 1 && chip("", "全部")}
        {levels.length > 1 && levels.map((lv) => chip(lv, lv))}
        <button type="button" className="set-btn" aria-pressed={follow}
          style={follow
            ? { borderColor: "var(--amber)", color: "var(--amber)",
                fontWeight: 700 }
            : undefined}
          onClick={() => setFollow(!follow)}>跟随尾部</button>
        <span className="bc-note" style={{ margin: 0 }}>
          显示 {filtered.length} / 共 {lines.length} 条
        </span>
      </div>
      {filtered.length ? (
        <div ref={scrollRef} role="log" aria-label="日志列表"
          style={{ height: height || 320, overflow: "auto",
            border: "1px solid var(--line)", borderRadius: "var(--rd-12)",
            background: "#101418", color: "#d6deeb",
            fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
            fontSize: 12.5, lineHeight: ROW_H + "px" }}>
          <div style={{ height: virtualizer.getTotalSize(),
            position: "relative", minWidth: "max-content" }}>
            {virtualizer.getVirtualItems().map((row) => (
              <div key={row.key}
                style={{ position: "absolute", top: 0, left: 0,
                  transform: "translateY(" + row.start + "px)",
                  height: ROW_H, padding: "0 10px",
                  whiteSpace: "pre" }}>
                <AnsiLine ansi={filtered[row.index].ansi} />
              </div>
            ))}
          </div>
        </div>
      ) : (
        <div className="jc-log-empty" data-jc-state="empty">
          <b>{lines.length ? "没有匹配的审计日志" : "暂无审计日志"}</b>
          <p>{lines.length
            ? "换个关键词或分类看看。"
            : (emptyText || COPY.auditLogEmpty)}</p>
        </div>
      )}
    </div>
  );
}

export function mount(el: HTMLElement, props: LogViewerProps,
  bridge: LogViewerBridge = {}): () => void {
  void bridge;
  const root = createRoot(el);
  root.render(<LogViewer {...props} />);
  return () => root.unmount();
}
