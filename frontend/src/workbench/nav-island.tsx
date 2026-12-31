// Navigation menu (four entries + calendar) — first-screen main
// bundle, sole authority (beauty6-b76). It used to live in the lazy
// secondary-islands chunk: file:// dynamic import is CORS-blocked,
// the proxy queued renderNav and swallowed the failure, so #nav
// stayed empty and the four entries were unreachable (click audit
// b75). Menu entries must never depend on a lazy chunk.
import React from "react";
import { createRoot, type Root } from "react-dom/client";
import { NavIcon } from "./icons";

export interface NavSnapshot { current: string }
export interface NavBridge { onShow(view: string): void }

const NAV: Array<{ view: string; label: string }> = [
  { view: "work-tasks", label: "工作" },
  { view: "calendar", label: "日历" },
  { view: "org", label: "组织架构" },
  { view: "models", label: "连接模型" },
  { view: "settings", label: "设置" },
];

export function NavView({ snap, bridge }: { snap: NavSnapshot; bridge: NavBridge }) {
  return (<>
    {NAV.map((n) => {
      const on = n.view === snap.current
        || (n.view === "work-tasks" && snap.current === "work");
      return (
        <button type="button" key={n.view} data-v={n.view}
          className={on ? "on" : ""}
          aria-current={on ? "page" : undefined}
          onClick={() => bridge.onShow(n.view)}>
          <NavIcon view={n.view === "work-tasks" ? "work" : n.view} />
          {n.label}
          {on ? <span className="nav-cur" aria-hidden="true">✓</span> : null}
        </button>
      );
    })}
  </>);
}

const roots = new Map<string, Root>();

export function mountNavIsland(bridge: NavBridge) {
  return {
    renderNav(id: string, snap: NavSnapshot) {
      const el = document.getElementById(id);
      if (!el) return false;
      let root = roots.get(id);
      if (!root || (root as any)._jcEl !== el) {
        root = createRoot(el);
        (root as any)._jcEl = el;
        roots.set(id, root);
      }
      root.render(<NavView snap={snap} bridge={bridge} />);
      return true;
    },
  };
}
