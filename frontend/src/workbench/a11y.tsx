// Shared accessibility core (fe-suggest-a/a11y). Focus trapping is
// NOT hand-rolled: focus-trap 8.2.6 (MIT, focus-trap org; sole
// dependency tabbable, MIT) is the single focus-trap authority for
// every dialog island — initial focus, Tab cycling, nested-trap
// pause/resume and focus restore to the opener on unmount. Islands
// keep owning Escape/close intents through their existing bridge;
// the trap never closes anything by itself (escapeDeactivates and
// clickOutsideDeactivates stay off so host dismissal semantics are
// unchanged). Menu arrow-key handling is the one shared
// implementation for every role=menu surface (Bot menu keeps its
// OpenMausBot typeahead on top of it).
import React, { useEffect } from "react";
import { createRoot } from "react-dom/client";
import { flushSync } from "react-dom";
import { createFocusTrap } from "focus-trap";

export function useFocusTrap(
  ref: React.RefObject<HTMLElement>,
  opts?: { initialFocus?: string },
) {
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const trap = createFocusTrap(el, {
      initialFocus: opts?.initialFocus
        ? () => el.querySelector<HTMLElement>(opts.initialFocus!) ?? el
        : undefined,
      fallbackFocus: el,
      escapeDeactivates: false,
      clickOutsideDeactivates: false,
      allowOutsideClick: true,
      returnFocusOnDeactivate: true,
      delayInitialFocus: false,
    });
    trap.activate();
    return () => { trap.deactivate(); };
    // Trap binds once per mount; islands remount per open.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
}

// Shared role=menu keyboard pattern (WAI-ARIA APG): ArrowUp/Down
// cycle, Home/End jump, Escape/Tab close. Returns true when the
// key was handled so callers can layer typeahead after it.
export function menuKeyDown(
  e: React.KeyboardEvent, onClose?: () => void,
): boolean {
  const root = e.currentTarget as HTMLElement;
  // b56: IME-composing Escape cancels the candidate only;
  // auto-repeat must not re-fire close.
  if ((e.nativeEvent.isComposing || e.repeat) &&
      (e.key === "Escape" || e.key === "Tab")) return false;
  if (e.key === "Escape" || e.key === "Tab") {
    if (onClose) { onClose(); return true; }
    return false;
  }
  if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(e.key)) {
    return false;
  }
  const items = Array.from(root.querySelectorAll<HTMLButtonElement>(
    "button:not([disabled])"));
  if (!items.length) return false;
  e.preventDefault();
  const cur = items.indexOf(document.activeElement as HTMLButtonElement);
  const next = e.key === "Home" ? 0
    : e.key === "End" ? items.length - 1
    : (cur + (e.key === "ArrowDown" ? 1 : -1) + items.length)
      % items.length;
  items[next].focus();
  return true;
}

// Menu mount wrapper: remember the opener, restore focus to it on
// unmount when focus would otherwise drop to <body> (Escape/Tab/
// pick all unmount the menu island).
export function menuFocusRestore(el: HTMLElement): () => void {
  const opener = document.activeElement as HTMLElement | null;
  return () => {
    const cur = document.activeElement;
    if (opener && opener.isConnected
      && (!cur || cur === document.body || el.contains(cur))) {
      opener.focus();
    }
  };
}

export function focusFirstMenuItem(root: HTMLElement | null) {
  root?.querySelector<HTMLButtonElement>("button:not([disabled])")
    ?.focus();
}

// Keyboard-shortcut overview dialog (opened with "?" outside text
// fields, wired by the host). Lists only shortcuts that really
// exist in the workbench; same modal classes, no new visual form.
const SHORTCUTS: [string, string][] = [
  ["Ctrl/⌘ + K", "全局搜索（↑↓ 选择，Enter 打开，Esc 关闭）"],
  ["?", "打开本快捷键总览"],
  ["Esc", "关闭菜单、弹窗、聊天面板、通知中心或搜索"],
  ["Tab / Shift + Tab", "在控件间移动；弹窗打开时焦点锁定在弹窗内，关闭后回到打开处"],
  ["↑ ↓ / Home / End", "菜单与搜索结果中移动"],
  ["Enter", "发送消息 / 确认当前项（输入法组字时不触发）"],
  ["Shift + Enter", "输入框内换行"],
  ["@ 提及", "输入 @ 选择员工（↑↓ 选择，Enter 确认）"],
];

function ShortcutsView({ onClose }: { onClose: () => void }) {
  const ref = React.useRef<HTMLDivElement>(null);
  useFocusTrap(ref);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.isComposing || e.repeat) return; // b56
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey, true);
    return () => document.removeEventListener("keydown", onKey, true);
  }, [onClose]);
  return (
    <div ref={ref} role="dialog" aria-modal="true"
      aria-label="键盘快捷键总览" tabIndex={-1}>
      <button type="button" className="modal-close" aria-label="关闭"
        title="关闭（Esc）" aria-keyshortcuts="Escape"
        onClick={onClose}>×</button>
      <h3>键盘快捷键</h3>
      <dl className="jc-shortcuts">
        {SHORTCUTS.map(([key, desc]) => (
          <div key={key}>
            <dt><kbd>{key}</kbd></dt>
            <dd>{desc}</dd>
          </div>
        ))}
      </dl>
      <p className="sub">动画遵循系统「减少动态效果」设置：开启后界面动画与过渡自动停用。</p>
      <div className="modal-foot">
        <button type="button" className="btn-g" onClick={onClose}>
          关闭
        </button>
      </div>
    </div>
  );
}

export function mountShortcuts(el: HTMLElement,
  bridge: { onClose(): void }) {
  const root = createRoot(el);
  flushSync(() => root.render(
    <ShortcutsView onClose={bridge.onClose} />));
  return () => root.unmount();
}
