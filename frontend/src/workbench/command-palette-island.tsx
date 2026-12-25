// Command palette island. Core is downshift 9.6.0 useCombobox
// (MIT, Copyright (c) 2017 PayPal; LICENSE verified inside the npm
// package) — the mature combobox primitive: keyboard navigation
// (ArrowUp/ArrowDown/Enter/Home/End/PageUp/PageDown), highlighted
// index, ARIA combobox/listbox/option wiring and scroll-into-view
// are downshift's, not hand-rolled. cmdk was evaluated first and
// rejected on evidence: its Command.Dialog attachment pulls Radix
// focus-scope (MutationObserver) into the bundle, which the ui2
// foundation invariant forbids, and added ~62KB. Filtering/ranking
// stays with the host: collect() merges local employees/settings/
// pages with backend hits from the single adapter channel
// (JarvisAdapter.globalSearch) and returns structured items; this
// island owns only query/loading view state and emits pick intents
// by item id. Styling reuses the single ui2 stylesheet jc-gs
// classes (workbench morphology unchanged) — no component-local
// style block, no HTML-string channel, no second search channel.
import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { flushSync } from "react-dom";
import { useCombobox } from "downshift";
import { useFocusTrap } from "./a11y";

export interface GlobalSearchItem {
  id: string; g: string; t: string; s: string;
}
export interface GlobalSearchBridge {
  onQuery(q: string): Promise<GlobalSearchItem[]>;
  onPick(id: string): void;
  onClose(): void;
}

export function mountGlobalSearch(el: HTMLElement,
  bridge: GlobalSearchBridge) {
  function View() {
    const [q, setQ] = useState("");
    const [items, setItems] = useState<GlobalSearchItem[]>([]);
    const [loading, setLoading] = useState(true);
    const seq = useRef(0);
    const boxRef = useRef<HTMLDivElement>(null);
    useFocusTrap(boxRef, { initialFocus: "#jcGsInput" });
    useEffect(() => {
      const mine = ++seq.current;
      setLoading(true);
      const timer = setTimeout(() => {
        bridge.onQuery(q).then((rows) => {
          if (seq.current !== mine) return;
          setItems(rows);
          setLoading(false);
        }, () => {
          if (seq.current !== mine) return;
          setItems([]);
          setLoading(false);
        });
      }, q ? 180 : 0);
      return () => clearTimeout(timer);
    }, [q]);
    const {
      highlightedIndex, getInputProps, getMenuProps, getItemProps,
    } = useCombobox<GlobalSearchItem>({
      items,
      isOpen: true,
      inputValue: q,
      selectedItem: null,
      defaultHighlightedIndex: 0,
      itemToString: (it) => (it ? it.t : ""),
      onInputValueChange: ({ inputValue }) => setQ(inputValue ?? ""),
      onSelectedItemChange: ({ selectedItem }) => {
        if (selectedItem) bridge.onPick(selectedItem.id);
      },
    });
    let index = -1;
    let last = "";
    return (<>
      <div className="jc-gs-scrim" aria-hidden="true"
        onClick={() => bridge.onClose()} />
      <div ref={boxRef} className="jc-gs-box" role="dialog" aria-modal="true" aria-label="全局搜索"
        onKeyDownCapture={(e) => {
          // IME composition: Enter/arrows confirm the candidate,
          // they must not pick or move the palette selection.
          if (e.nativeEvent.isComposing &&
              (e.key === "Enter" || e.key === "ArrowDown" ||
               e.key === "ArrowUp")) {
            e.stopPropagation();
            return;
          }
          if (e.key === "Escape") {
            e.preventDefault();
            bridge.onClose();
          }
        }}>
        <button type="button" className="jc-gs-close" aria-label="关闭搜索"
          onClick={() => bridge.onClose()}>×</button>
        <input {...getInputProps({
          id: "jcGsInput",
          placeholder: "搜索员工、对话、任务、设置、终端、日志",
          "aria-label": "搜索员工、对话、任务、设置、终端、日志",
        })} />
        <div {...getMenuProps({ id: "jcGsList" })}>
          {loading
            ? <div className="jc-gs-empty" role="status">正在搜索…</div>
            : null}
          {!loading && !items.length
            ? <div className="jc-gs-empty">没有找到</div>
            : null}
          {items.map((it) => {
            index += 1;
            const i = index;
            const head = it.g !== last ? it.g : "";
            last = it.g;
            return (
              <React.Fragment key={it.id}>
                {head ? <div className="jc-gs-h">{head}</div> : null}
                <div {...getItemProps({ item: it, index: i })}
                  className="jc-gs-item"
                  data-selected={i === highlightedIndex
                    ? "true" : undefined}>
                  <span className="jc-grow">{it.t}</span>
                  {it.s ? <small>{it.s}</small> : null}
                </div>
              </React.Fragment>
            );
          })}
        </div>
      </div>
    </>);
  }
  const root = createRoot(el);
  flushSync(() => root.render(<View />));
  return () => root.unmount();
}

// Global search entry button: same island authority as the palette,
// one onOpen intent back to the host (no action dispatch, no
// second search channel; Ctrl/Cmd+K stays the host shortcut).
export function mountGlobalSearchButton(el: HTMLElement,
  bridge: { onOpen(): void }) {
  const root = createRoot(el);
  flushSync(() => root.render(
    <button className="jc-search-btn" type="button"
      aria-label="全局搜索" title="搜索"
      onClick={() => bridge.onOpen()}>
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
        strokeWidth="2">
        <circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" />
      </svg>
    </button>));
  return () => root.unmount();
}
