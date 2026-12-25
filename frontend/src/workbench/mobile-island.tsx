// Mobile Companion island: phone chrome only (top bar, bottom bar,
// bottom-sheet menu, chat detail header). Information architecture
// follows Rakazo mobile (Apache-2.0, upstream 1cf4ae33; RN not ported,
// shape only): settings top-left, single orange create "+" top-right,
// apps/tools/skills bottom-left. Sheet drag + edge-swipe gestures run
// on @use-gesture/react (MIT 10.3.1, mature gesture core). vaul 1.1.2
// was measured and rejected: its Radix base bundles MutationObserver,
// which the ui2 sync validator forbids (build-candidate assertion),
// and adds ~80 KB minified over the gesture core alone.
// The roster, chat stream and computer panel are the SAME islands as
// desktop (responsive, one component set); this island never forks
// business rendering. State authority stays with the bridge snapshot.
import React from "react";
import { createRoot, type Root } from "react-dom/client";
import { useDrag } from "@use-gesture/react";
import { BellIcon, GearIcon, GridIcon, NavIcon, SearchIcon } from "./icons";
import { menuKeyDown } from "./a11y";

export interface MobileSnapshot {
  spaceLabel: string;
  unread: number;
  menuOpen: boolean;
  currentView: string;
  eggSrc: string;
  employee: {
    name: string; stateLabel: string; status: string;
    avatarSrc: string; avatarAlt: string;
  } | null;
}
export interface MobileBridge {
  onSettings(): void;
  onSpaceMenu(el: HTMLElement): void;
  onSearch(): void;
  onCreate(): void;
  onApps(el: HTMLElement): void;
  onMenuToggle(): void;
  onMenuGo(view: string): void;
  onBell(): void;
  onBack(): void;
  onComputer(): void;
  onProfile(): void;
}

const MENU: Array<[string, string]> = [
  ["work", "工作"],
  ["org", "组织架构"],
  ["models", "连接模型"],
  ["settings", "设置"],
];


export function MobileHeadView({ snap, bridge }: { snap: MobileSnapshot; bridge: MobileBridge }) {
  return (
    <>
      <button type="button" className="iconbtn ph-settings-btn" aria-label="设置" title="设置"
        onClick={() => bridge.onSettings()}><GearIcon /></button>
      <button type="button" className="space-sel" aria-label="选择空间" aria-haspopup="menu"
        onClick={(e) => bridge.onSpaceMenu(e.currentTarget)}>{snap.spaceLabel} ▾</button>
      <button type="button" className="jc-search-btn" aria-label="全局搜索" title="搜索"
        onClick={() => bridge.onSearch()}><SearchIcon /></button>
      <button type="button" className="create-plus" aria-label="创建员工" title="创建员工"
        onClick={() => bridge.onCreate()}>＋</button>
    </>
  );
}

export function MobileFootView({ snap, bridge }: { snap: MobileSnapshot; bridge: MobileBridge }) {
  return (
    <>
      {/* Same order as the desktop side foot: 菜单 / 通知 / 应用. */}
      <button type="button" className="side-brand ph-brand" aria-label="打开工作台菜单"
        aria-haspopup="true" aria-expanded={snap.menuOpen}
        onClick={() => bridge.onMenuToggle()}>
        <img src={snap.eggSrc} alt="贾维斯" /><span className="foot-lb">菜单</span>
      </button>
      <button type="button" className="jc-bell" aria-label="通知" title="通知"
        onClick={(e) => { e.stopPropagation(); bridge.onBell(); }}>
        <BellIcon />
        <span className={"bdg" + (snap.unread > 0 ? " on" : "")}>
          {snap.unread > 99 ? "99+" : String(snap.unread)}</span>
      </button>
      <button type="button" className="apps-grid" aria-label="连接应用、聊天工具与技能" title="连接应用"
        onClick={(e) => bridge.onApps(e.currentTarget)}><GridIcon /></button>
    </>
  );
}

export function MobileMenuView({ snap, bridge }: { snap: MobileSnapshot; bridge: MobileBridge }) {
  const [dy, setDy] = React.useState(0);
  const bind = useDrag(
    ({ movement: [, my], velocity: [, vy], last }) => {
      const y = Math.max(0, my);
      if (!last) { setDy(y); return; }
      setDy(0);
      if (y > 72 || vy > 0.45) bridge.onMenuToggle();
    },
    { axis: "y", filterTaps: true, pointer: { touch: true } },
  );
  React.useEffect(() => {
    if (!snap.menuOpen) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") bridge.onMenuToggle();
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = prevOverflow;
      document.removeEventListener("keydown", onKey);
    };
  }, [snap.menuOpen, bridge]);
  if (!snap.menuOpen) return null;
  return (
    <>
      <button type="button" className="ph-sheet-scrim" aria-label="关闭菜单"
        onClick={() => bridge.onMenuToggle()} />
      <div className="ph-sheet" role="menu" aria-label="工作台菜单"
        onKeyDown={(e) => menuKeyDown(e, bridge.onMenuToggle)}
        style={{ transform: dy ? `translateY(${dy}px)` : undefined }}>
        <div className="ph-sheet-handle" aria-hidden="true" {...bind()} />
        <div className="mp-h">
          <img src={snap.eggSrc} alt="贾维斯" />
          <div><b>JARVIS</b><span>AI 员工工作台</span></div>
        </div>
        <nav className="nav">
          {MENU.map(([view, label]) => (
            <button type="button" key={view} role="menuitem"
              aria-current={snap.currentView === view ? "page" : undefined}
              className={snap.currentView === view ? "on" : ""}
              onClick={() => bridge.onMenuGo(view)}>
              <NavIcon view={view} />{label}</button>
          ))}
        </nav>
      </div>
    </>
  );
}

export function MobileDetailHeadView({ snap, bridge }: { snap: MobileSnapshot; bridge: MobileBridge }) {
  const e = snap.employee;
  const bindEdge = useDrag(
    ({ movement: [mx], velocity: [vx], last }) => {
      if (last && (mx > 72 || vx > 0.45)) bridge.onBack();
    },
    { axis: "x", filterTaps: true, pointer: { touch: true } },
  );
  return (
    <>
      <div className="ph-edge-swipe" aria-hidden="true" {...bindEdge()} />
      <button type="button" className="ph-back" aria-label="返回"
        onClick={() => bridge.onBack()}>‹</button>
      <span className={"face av-anim-" + (e ? e.status : "idle")}>
        <img loading="lazy" decoding="async"
          src={e ? e.avatarSrc : snap.eggSrc} alt={e ? e.avatarAlt : ""} />
      </span>
      <div className="ph-chat-who">
        <b>{e ? e.name : "AI 员工"}</b>
        <div className="ph-chat-state" title={e ? e.stateLabel : ""}>{e ? e.stateLabel : ""}</div>
      </div>
      <button type="button" className="chip" onClick={() => bridge.onComputer()}>电脑</button>
      <button type="button" className="chip" onClick={() => bridge.onProfile()}>员工资料</button>
    </>
  );
}

const roots = new Map<string, Root>();
function renderInto(id: string, node: React.ReactNode) {
  const el = document.getElementById(id);
  if (!el) return false;
  let root = roots.get(id);
  if (root && !el.firstChild) { try { root.unmount(); } catch { /* gone */ } roots.delete(id); root = undefined; }
  if (!root || (root as any)._jcEl !== el) {
    root = createRoot(el);
    (root as any)._jcEl = el;
    roots.set(id, root);
  }
  root.render(node);
  return true;
}

export function mountMobileIsland(bridge: MobileBridge) {
  return {
    renderHead(id: string, snap: MobileSnapshot) {
      return renderInto(id, <MobileHeadView snap={snap} bridge={bridge} />);
    },
    renderFoot(id: string, snap: MobileSnapshot) {
      return renderInto(id, <MobileFootView snap={snap} bridge={bridge} />);
    },
    renderMenu(id: string, snap: MobileSnapshot) {
      return renderInto(id, <MobileMenuView snap={snap} bridge={bridge} />);
    },
    renderDetailHead(id: string, snap: MobileSnapshot) {
      return renderInto(id, <MobileDetailHeadView snap={snap} bridge={bridge} />);
    },
  };
}
