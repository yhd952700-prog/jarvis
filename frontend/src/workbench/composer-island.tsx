// Composer island (attach button / attachment chips / @mention picker).
// Sixth frontend-fusion batch B: replaces the walkfix-js attach enhancer
// and the chat-completion module's mention/attach HTML-string surfaces
// (innerHTML + data-act + document-level change/input interceptors).
// Mention candidate list shape follows OpenMausBot's mention picker
// (a6a2b8b4, Apache-2.0, enterprise/ not read): filter by typed query,
// click inserts "@name ". Attachment state authority stays with the host
// store (pendingAttach); the island renders a structured snapshot of
// attachment names and emits intents (files chosen / drop one). Upload
// itself goes through the existing single adapter channel in the host
// bridge — no second transport, no business state in the island.
// The text input stays host-owned (send/IME handlers live there); the
// island only listens on its own composer's input element and cleans up
// on unmount. Styling lives in the single ui2 stylesheet.
// Ninth batch C (seven-object button gap, A-class P0 stop/interrupt):
// while a reply streams the island also renders the stop button; the
// host aborts the chatStream fetch, and the backend treats client
// disconnect as user interrupt (cancel_token in gateway/chat.py).
// Tenth batch B: queue is real host-side sequencing — while a reply
// streams, further sends enqueue per employee in the host store and
// drain one-by-one through the same adapter chatStream channel after
// the current turn ends (chip shows the queued count, clear drops
// them). Steer (inject into the running turn) has no provider
// mid-turn injection API and stays unwired, not faked.
import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { createPortal } from "react-dom";

export interface ComposerBridge {
  names(): string[];
  onFiles(files: File[]): void;
  onDrop(index: number): void;
  onStop(): void;
  onQueueClear(): void;
}

interface MentionState {
  hits: string[];
  left: number;
  bottom: number;
}

function ComposerView({ bridge, input, chipsEl, attachNames, sending, queued }: {
  bridge: ComposerBridge;
  input: HTMLInputElement;
  chipsEl: HTMLElement;
  attachNames: string[];
  sending: boolean;
  queued: number;
}) {
  const fileRef = useRef<HTMLInputElement>(null);
  const [mention, setMention] = useState<MentionState | null>(null);

  useEffect(() => {
    const onInput = () => {
      const m = /(^|\s)@([^\s@]*)$/.exec(input.value);
      if (!m) { setMention(null); return; }
      const q = m[2];
      const hits = bridge.names()
        .filter((n) => !q || n.indexOf(q) >= 0).slice(0, 8);
      if (!hits.length) { setMention(null); return; }
      const r = input.getBoundingClientRect();
      setMention({ hits, left: r.left, bottom: window.innerHeight - r.top + 6 });
    };
    const onDocDown = (ev: MouseEvent) => {
      const t = ev.target as HTMLElement | null;
      if (t && !t.closest(".jc-mention") && t !== input) setMention(null);
    };
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") setMention(null);
    };
    input.addEventListener("input", onInput);
    document.addEventListener("mousedown", onDocDown);
    input.addEventListener("keydown", onKey);
    return () => {
      input.removeEventListener("input", onInput);
      document.removeEventListener("mousedown", onDocDown);
      input.removeEventListener("keydown", onKey);
    };
  }, [bridge, input]);

  const pick = (name: string) => {
    input.value = input.value.replace(/(^|\s)@[^\s@]*$/, "$1@" + name + " ");
    setMention(null);
    input.focus();
  };

  return (
    <>
      <button type="button" className="attach-btn" aria-label="添加附件"
        onClick={() => fileRef.current?.click()}>+</button>
      {sending && (
        <button type="button" className="chip jc-stop-btn"
          aria-label="停止生成" title="停止生成（后端按用户中断收口）"
          onClick={() => bridge.onStop()}>■ 停止</button>
      )}
      {queued > 0 && (
        <button type="button" className="chip jc-queue-btn"
          aria-label="清空排队消息"
          title="排队中：当前回复结束后按顺序自动发送；点此清空排队"
          onClick={() => bridge.onQueueClear()}>
          排队 {queued} 条 ×</button>
      )}
      <input ref={fileRef} type="file" multiple hidden
        onChange={(e) => {
          const files = Array.from(e.target.files ?? []);
          e.target.value = "";
          if (files.length) bridge.onFiles(files);
        }} />
      {createPortal(
        attachNames.map((name, i) => (
          <span key={i}>📎 {name}{" "}
            <button type="button" aria-label="移除附件"
              onClick={() => bridge.onDrop(i)}>×</button>
          </span>
        )), chipsEl)}
      {mention && createPortal(
        <div className="jc-mention" role="listbox" aria-label="提及员工"
          style={{ left: mention.left, bottom: mention.bottom }}>
          {mention.hits.map((n) => (
            <button key={n} type="button" role="option" aria-selected="false"
              onMouseDown={(e) => { e.preventDefault(); pick(n); }}>
              @{n}
            </button>
          ))}
        </div>, document.body)}
    </>
  );
}

export function mountComposerIsland(
  el: HTMLElement, input: HTMLInputElement, chipsEl: HTMLElement,
  bridge: ComposerBridge,
) {
  const root = createRoot(el);
  let names: string[] = [];
  let sending = false;
  let queued = 0;
  const render = () => root.render(
    <ComposerView bridge={bridge} input={input} chipsEl={chipsEl}
      attachNames={names} sending={sending} queued={queued} />);
  render();
  return {
    renderAttach(next: string[]) { names = next; render(); },
    renderSending(next: boolean) {
      if (sending !== next) { sending = next; render(); }
    },
    renderQueue(next: number) {
      if (queued !== next) { queued = next; render(); }
    },
    unmount() { root.unmount(); },
  };
}
