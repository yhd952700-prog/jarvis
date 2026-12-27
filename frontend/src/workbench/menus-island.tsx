// Bot context menu + bottom apps popover island. Structured
// rendering follows the modal-island pattern (batch 5): the host
// (adapter/store) stays the single business-state authority, this
// island renders a structured snapshot and emits intents back
// through bridge callbacks into the existing single adapter
// channel. Keyboard typeahead logic stays in the single
// JarvisClean.ui utility (OpenMausBot port, Apache-2.0) and is
// passed in through the bridge — not reimplemented here.
// Styling lives in the single ui2 stylesheet (jc-menu/apps-pop
// classes) — no component-local style block, no HTML-string
// channel, no second state authority: showMove/typeahead are
// transient view state only.
import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { flushSync } from "react-dom";
import { menuKeyDown, focusFirstMenuItem, menuFocusRestore } from "./a11y";
import { GridIcon, ReplyIcon, SkillIcon, ToolIcon } from "./icons";

export interface BotMenuSnap {
  employeeCount: number;
  pinned: boolean;
  unread: boolean;
  companyId: string;
  paused: boolean;
  model: string;
  modelGroups: { label: string; options: string[] }[];
  spaces: { id: string; name: string }[];
}

export interface TypeaheadState { text: string; at: number }

export interface BotMenuBridge {
  onAction(action: string): void;
  onMove(companyId: string): void;
  onModel(model: string): void;
  onClose(): void;
  onLayout(): void;
  typeaheadText(prev: TypeaheadState | null, key: string,
    at: number): TypeaheadState;
  typeaheadMatch(labels: string[], focused: number,
    text: string): number | null;
  isTypeaheadKey(e: { key: string; ctrlKey: boolean;
    metaKey: boolean; altKey: boolean }): boolean;
}

function BotMenuView({ snap, bridge }:
  { snap: BotMenuSnap; bridge: BotMenuBridge }) {
  const [showMove, setShowMove] = useState(false);
  const [showModel, setShowModel] = useState(false);
  const typeahead = useRef<TypeaheadState | null>(null);
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => { focusFirstMenuItem(rootRef.current); }, []);
  useEffect(() => { bridge.onLayout(); }, [showMove, showModel]);

  function items(): HTMLButtonElement[] {
    return Array.from(rootRef.current
      ?.querySelectorAll<HTMLButtonElement>("button:not([disabled])")
      ?? []);
  }
  function onKeyDown(e: React.KeyboardEvent) {
    if (menuKeyDown(e, bridge.onClose)) return;
    const list = items();
    if (!list.length) return;
    const cur = list.indexOf(document.activeElement as HTMLButtonElement);
    if (bridge.isTypeaheadKey(e)) {
      typeahead.current = bridge.typeaheadText(
        typeahead.current, e.key, Date.now());
      const hit = bridge.typeaheadMatch(
        list.map((b) => b.textContent ?? ""), cur,
        typeahead.current.text);
      if (hit != null) list[hit].focus();
    }
  }

  return (
    <div ref={rootRef} onKeyDown={onKeyDown}>
      <button type="button" role="menuitem"
        onClick={() => bridge.onAction("pin")}>
        {snap.pinned ? "取消置顶" : "置顶"}
      </button>
      <button type="button" role="menuitem" aria-expanded={showMove}
        onClick={() => setShowMove(!showMove)}>
        移至<span className="chev">›</span>
      </button>
      {showMove && (<>
        <button type="button" role="menuitem" className="sub"
          onClick={() => bridge.onMove("")}>
          暂不归属空间
        </button>
        {snap.spaces.map((c) => (
          <button key={c.id} type="button" role="menuitem"
            className="sub" onClick={() => bridge.onMove(c.id)}>
            {c.name}{snap.companyId === c.id ? " ✓" : ""}
          </button>
        ))}
        {!snap.spaces.length && (
          <button type="button" role="menuitem" className="sub" disabled>
            还没有空间，先建空间
          </button>
        )}
      </>)}
      <button type="button" role="menuitem" aria-expanded={showModel}
        onClick={() => setShowModel(!showModel)}>
        换模型<span className="chev">›</span>
      </button>
      {showModel && snap.modelGroups.flatMap((g) => g.options).map((o) => (
        <button key={o} type="button" role="menuitem" className="sub"
          onClick={() => bridge.onModel(o)}>
          {o}{snap.model === o ? " ✓" : ""}
        </button>
      ))}
      <button type="button" role="menuitem"
        onClick={() => bridge.onAction("pause")}>
        {snap.paused ? "恢复员工" : "暂停员工"}
      </button>
      <button type="button" role="menuitem"
        onClick={() => bridge.onAction("archive")}>
        归档员工
      </button>
      <button type="button" role="menuitem"
        onClick={() => bridge.onAction("unread")}>
        {snap.unread ? "标为已读" : "标为未读"}
      </button>
      <button type="button" role="menuitem"
        onClick={() => bridge.onAction("window")}>
        新窗口打开
      </button>
      <button type="button" role="menuitem"
        disabled={snap.employeeCount < 2}
        title={snap.employeeCount < 2
          ? "至少要有两位员工才能分屏对比，先创建第二位员工" : undefined}
        onClick={() => bridge.onAction("compare")}>
        {snap.employeeCount < 2 ? "分屏对比（先创建第二位员工）" : "分屏对比"}
      </button>
      <button type="button" role="menuitem"
        onClick={() => bridge.onAction("print")}>
        打印 / 导出 PDF
      </button>
      <button type="button" role="menuitem"
        onClick={() => bridge.onAction("copy")}>
        复制对话 ID
      </button>
      <div className="sep"></div>
      <button type="button" role="menuitem"
        onClick={() => bridge.onAction("hide")}>
        从侧边栏隐藏
      </button>
      <button type="button" role="menuitem" className="danger"
        onClick={() => bridge.onAction("delete")}>
        删除员工
      </button>
    </div>
  );
}

export function mountBotMenu(el: HTMLElement, snap: BotMenuSnap,
  bridge: BotMenuBridge) {
  const restore = menuFocusRestore(el);
  const root = createRoot(el);
  flushSync(() => root.render(<BotMenuView snap={snap} bridge={bridge} />));
  return () => { root.unmount(); restore(); };
}

// Bottom 连接应用/技能/工具/聊天渠道 popover (same order as the
// capability page tabs): host owns placement and
// outside-click dismissal via the single JarvisClean.onClick
// channel; the island renders the three entries and emits the pick.
export function mountAppsPop(el: HTMLElement,
  bridge: { onPick(key: string): void; onClose?: () => void;
    current?: string }) {
  const entries: [string, string, React.ReactNode][] = [
    ["apps", "连接应用", <GridIcon key="i" />],
    ["skills", "技能", <SkillIcon key="i" />],
    ["tools", "工具", <ToolIcon key="i" />],
    ["channels", "聊天渠道", <ReplyIcon key="i" />]];
  function View() {
    const ref = useRef<HTMLDivElement>(null);
    useEffect(() => { focusFirstMenuItem(ref.current); }, []);
    return (
      <div ref={ref} role="menu" aria-label="连接应用、技能、工具与聊天渠道"
        onKeyDown={(e) => menuKeyDown(e, bridge.onClose)}>
        {entries.map(([key, label, icon]) => (
          <button key={key} type="button" role="menuitem"
            data-apps-key={key}
            className={bridge.current === key ? "on" : undefined}
            aria-current={bridge.current === key ? "page" : undefined}
            onClick={() => bridge.onPick(key)}>
            <span className="apps-pop-ico" aria-hidden="true">{icon}</span>
            <span className="apps-pop-lb">{label}</span>
            {bridge.current === key
              ? <span className="apps-pop-cur" aria-hidden="true">✓</span>
              : null}
          </button>
        ))}
      </div>
    );
  }
  const restore = menuFocusRestore(el);
  const root = createRoot(el);
  flushSync(() => root.render(<View />));
  return () => { root.unmount(); restore(); };
}

// Global search entry button: first-screen shell control (the
// palette dialog itself lazy-loads with the secondary chunk so
// downshift stays off the first screen; ci18 perf budget).
// One onOpen intent back to the host (no action dispatch, no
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
