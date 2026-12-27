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
// the current turn ends. Eleventh batch B: queued messages can be
// steered for real — the chip opens the queue list; 先发 promotes an
// item to the head, 改向发送 promotes it and stops the current turn
// so the existing drain sends it next, 删除 drops one item, 清空
// drops all. This is queue steering, honestly labelled: provider
// mid-turn injection still does not exist and is not faked.
// Twelfth batch A: paste / drag-drop files onto the composer input go
// through the same bridge.onFiles channel as the attach button (host
// uploads via the single adapter; demo mode labels them unuploaded).
// Thirteenth batch A: retry-last, honestly non-destructive — provider
// has no in-place retry contract and undo+resend would destroy the
// previous turn, so the host keeps the original turn and sends the
// same text as a new turn through the same adapter chatStream (new
// request id, attachments not resent). The button title says so.
import React, { useEffect, useId, useRef, useState } from "react";
import { loadAssist, loadPinyin, type AssistModule,
  type PinyinKeys } from "./assist-loader";
import { createRoot } from "react-dom/client";
import { createPortal } from "react-dom";

export interface QueuedItem {
  text: string;
  attachments: number;
}

export interface ComposerBridge {
  names(): string[];
  onAttachClick(): void;
  onFiles(files: File[]): void;
  onDrop(index: number): void;
  onStop(): void;
  onQueueClear(): void;
  onQueuePromote(index: number): void;
  onQueueSteer(index: number): void;
  onQueueRemove(index: number): void;
  onRetry(): void;
}

interface MentionState {
  hits: string[];
  left: number;
  bottom: number;
}

function ComposerView({ bridge, input, chipsEl, attachNames, sending, queued, retryText }: {
  bridge: ComposerBridge;
  input: HTMLInputElement;
  chipsEl: HTMLElement;
  attachNames: string[];
  sending: boolean;
  queued: QueuedItem[];
  retryText: string;
}) {
  const fileRef = useRef<HTMLInputElement>(null);
  const [mention, setMention] = useState<MentionState | null>(null);
  const [mentionCur, setMentionCur] = useState(0);
  const assistRef = useRef<AssistModule | null>(null);
  const assistLoadingRef = useRef(false);
  const pinyinKeysRef = useRef<Record<string, PinyinKeys> | null>(null);
  const pinyinLoadingRef = useRef(false);
  const mentionRef = useRef<MentionState | null>(null);
  const mentionCurRef = useRef(0);
  const listId = "jc-mention-" + useId().replace(/[^a-zA-Z0-9]/g, "");
  const setMentionBoth = (m: MentionState | null) => {
    mentionRef.current = m; setMention(m);
    mentionCurRef.current = 0; setMentionCur(0);
  };
  const [queueOpen, setQueueOpen] = useState(false);
  const [queuePos, setQueuePos] = useState({ left: 0, bottom: 0 });

  useEffect(() => {
    if (!queued.length) setQueueOpen(false);
  }, [queued.length]);

  // Combobox semantics on the host-owned input while @mention is open.
  useEffect(() => {
    if (mention) {
      input.setAttribute("role", "combobox");
      input.setAttribute("aria-expanded", "true");
      input.setAttribute("aria-controls", listId);
      if (mention.hits.length) {
        input.setAttribute("aria-activedescendant",
          listId + "-" + mentionCur);
      } else {
        input.removeAttribute("aria-activedescendant");
      }
    } else {
      input.removeAttribute("role");
      input.removeAttribute("aria-expanded");
      input.removeAttribute("aria-controls");
      input.removeAttribute("aria-activedescendant");
    }
  }, [mention, mentionCur, input, listId]);

  useEffect(() => {
    if (!queueOpen) return;
    const onDocDown = (ev: MouseEvent) => {
      const t = ev.target as HTMLElement | null;
      if (t && !t.closest(".jc-queue-panel") && !t.closest(".jc-queue-btn")) {
        setQueueOpen(false);
      }
    };
    const onKey = (ev: KeyboardEvent) => {
      if (ev.isComposing || ev.repeat) return; // b56
      if (ev.key === "Escape") setQueueOpen(false);
    };
    document.addEventListener("mousedown", onDocDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDocDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [queueOpen]);

  const toggleQueue = () => {
    const r = input.getBoundingClientRect();
    setQueuePos({
      left: Math.max(8, Math.min(r.left, window.innerWidth - 368)),
      bottom: window.innerHeight - r.top + 6,
    });
    setQueueOpen((v) => !v);
  };

  useEffect(() => {
    const onInput = () => {
      const m = /(^|\s)@([^\s@]*)$/.exec(input.value);
      if (!m) { setMentionBoth(null); return; }
      const q = m[2];
      // fuse.js fuzzy ranking via the assist lazy chunk (sole fuzzy
      // matcher); until it loads, plain substring keeps the picker
      // working and the next keystroke switches to fuzzy order.
      if (!assistRef.current && !assistLoadingRef.current) {
        assistLoadingRef.current = true;
        loadAssist().then((mod) => { assistRef.current = mod; })
          .catch(() => { assistLoadingRef.current = false; });
      }
      const names = bridge.names();
      // pinyin-pro keys (full + initials) via its own lazy chunk,
      // loaded only when a Latin query meets Chinese names; until
      // it lands, name-only fuzzy ranking applies and the next
      // keystroke picks up pinyin order.
      if (!pinyinKeysRef.current && !pinyinLoadingRef.current
        && /^[a-zA-Z]+$/.test(q)
        && names.some((n) => /[一-鿿]/.test(n))) {
        pinyinLoadingRef.current = true;
        loadPinyin().then((mod) => {
          pinyinKeysRef.current = mod.pinyinKeysFor(bridge.names());
        }).catch(() => { pinyinLoadingRef.current = false; });
      }
      const hits = assistRef.current
        ? assistRef.current.fuzzyRank(names, q, 8,
          pinyinKeysRef.current || undefined)
        : names.filter((n) => !q || n.indexOf(q) >= 0).slice(0, 8);
      const r = input.getBoundingClientRect();
      if (!hits.length) {
        setMentionBoth({ hits: [], left: r.left,
          bottom: window.innerHeight - r.top + 6 });
        return;
      }
      setMentionBoth({ hits, left: r.left, bottom: window.innerHeight - r.top + 6 });
    };
    const onDocDown = (ev: MouseEvent) => {
      const t = ev.target as HTMLElement | null;
      if (t && !t.closest(".jc-mention") && t !== input) setMentionBoth(null);
    };
    const onKey = (ev: KeyboardEvent) => {
      const m = mentionRef.current;
      if (!m || ev.isComposing) return;
      if (ev.repeat && ev.key === "Escape") return; // b56
      if (ev.key === "Escape") { setMentionBoth(null); return; }
      if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
        ev.preventDefault();
        const next = (mentionCurRef.current
          + (ev.key === "ArrowDown" ? 1 : -1) + m.hits.length)
          % m.hits.length;
        mentionCurRef.current = next; setMentionCur(next);
      } else if ((ev.key === "Enter" || ev.key === "Tab")
        && m.hits.length) {
        // Pick the highlighted employee instead of sending/leaving.
        ev.preventDefault(); ev.stopPropagation();
        pick(m.hits[mentionCurRef.current]);
      }
    };
    const onPaste = (ev: ClipboardEvent) => {
      const files = Array.from(ev.clipboardData?.files ?? []);
      if (files.length) { ev.preventDefault(); bridge.onFiles(files); }
    };
    const onDragOver = (ev: DragEvent) => {
      if (ev.dataTransfer?.types.includes("Files")) ev.preventDefault();
    };
    const onDropFiles = (ev: DragEvent) => {
      const files = Array.from(ev.dataTransfer?.files ?? []);
      if (files.length) { ev.preventDefault(); bridge.onFiles(files); }
    };
    input.addEventListener("input", onInput);
    document.addEventListener("mousedown", onDocDown);
    input.addEventListener("keydown", onKey, true);
    input.addEventListener("paste", onPaste);
    input.addEventListener("dragover", onDragOver);
    input.addEventListener("drop", onDropFiles);
    return () => {
      input.removeEventListener("input", onInput);
      document.removeEventListener("mousedown", onDocDown);
      input.removeEventListener("keydown", onKey, true);
      input.removeEventListener("paste", onPaste);
      input.removeEventListener("dragover", onDragOver);
      input.removeEventListener("drop", onDropFiles);
    };
  }, [bridge, input]);

  const pick = (name: string) => {
    input.value = input.value.replace(/(^|\s)@[^\s@]*$/, "$1@" + name + " ");
    setMentionBoth(null);
    input.focus();
  };

  return (
    <>
      <button type="button" className="attach-btn" aria-label="添加附件"
        title="添加附件：选好后显示在输入框上方，随下一条消息发送"
        onClick={() => { bridge.onAttachClick(); fileRef.current?.click(); }}>+</button>
      {sending && (
        <button type="button" className="chip jc-stop-btn"
          aria-label="停止生成" title="停止生成（后端按用户中断收口）"
          onClick={() => bridge.onStop()}>■ 停止</button>
      )}
      {!sending && retryText && (
        <button type="button" className="chip jc-retry-btn"
          aria-label="重发上一条"
          title={"保留原轮，以同一文字新发一轮（附件不随重发）："
            + retryText.slice(0, 60)}
          onClick={() => bridge.onRetry()}>↻ 重发上一条</button>
      )}
      {queued.length > 0 && (
        <button type="button" className="chip jc-queue-btn"
          aria-label="查看排队消息" aria-expanded={queueOpen}
          title="排队中：当前回复结束后按顺序自动发送；点开可先发、改向或删除"
          onClick={toggleQueue}>
          排队 {queued.length} 条</button>
      )}
      {queueOpen && queued.length > 0 && createPortal(
        <div className="jc-queue-panel" role="dialog" aria-label="排队消息"
          style={{ left: queuePos.left, bottom: queuePos.bottom }}>
          <div className="jc-queue-head">
            <b>排队消息</b>
            <span>当前回复结束后按顺序发送</span>
          </div>
          {queued.map((item, i) => (
            <div className="jc-queue-row" key={i}>
              <span className="jc-queue-text" title={item.text}>
                {i + 1}. {item.text}
                {item.attachments > 0 ? `（附件 ${item.attachments}）` : ""}
              </span>
              <span className="jc-queue-acts">
                <button type="button" disabled={i === 0}
                  title={i === 0 ? "已是下一条" : "移到队首，当前回复结束后先发这条"}
                  onClick={() => bridge.onQueuePromote(i)}>先发</button>
                <button type="button"
                  title="停下当前回复，紧接着发送这条（改向）"
                  onClick={() => bridge.onQueueSteer(i)}>改向发送</button>
                <button type="button" aria-label="删除这条排队消息"
                  onClick={() => bridge.onQueueRemove(i)}>删除</button>
              </span>
            </div>
          ))}
          <div className="jc-queue-foot">
            <span>队列只存在本页，刷新即失</span>
            <button type="button"
              onClick={() => bridge.onQueueClear()}>清空排队</button>
          </div>
        </div>, document.body)}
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
        <div className="jc-mention" id={listId} role="listbox"
          aria-label="提及员工"
          style={{ left: mention.left, bottom: mention.bottom }}>
          {!mention.hits.length && (
            <button type="button" role="option" aria-selected="false"
              disabled>没有找到员工，先创建员工或换个名字</button>
          )}
          {mention.hits.map((n, i) => (
            <button key={n} type="button" role="option"
              id={listId + "-" + i} tabIndex={-1}
              aria-selected={i === mentionCur}
              className={i === mentionCur ? "on" : ""}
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
  let queued: QueuedItem[] = [];
  let retryText = "";
  const render = () => root.render(
    <ComposerView bridge={bridge} input={input} chipsEl={chipsEl}
      attachNames={names} sending={sending} queued={queued}
      retryText={retryText} />);
  render();
  return {
    renderAttach(next: string[]) { names = next; render(); },
    renderSending(next: boolean) {
      if (sending !== next) { sending = next; render(); }
    },
    renderQueue(next: QueuedItem[]) {
      const same = queued.length === next.length && queued.every(
        (q, i) => q.text === next[i].text
          && q.attachments === next[i].attachments);
      if (!same) { queued = next; render(); }
    },
    renderRetry(next: string) {
      if (retryText !== next) { retryText = next; render(); }
    },
    unmount() { root.unmount(); },
  };
}
