// Org / Living stage / navigation island (frontend five-fusion batch 4B).
// Org-chart layout, edge routing and hierarchy judgement live in
// ./org-layout (Paperclip layout.ts + agents.ts judgement ported as
// typed source, MIT, Copyright (c) 2025 Paperclip AI, upstream
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77); the host only passes a
// structured employee snapshot, never precomputed geometry. Living stage room shape follows
// OpenMausBot room / GroupView @ a6a2b8b4 (Apache-2.0, enterprise/
// not read): members grouped by zone, presence bubble + mascot body,
// click enters the member's own chat. Vault entry list keeps the
// existing adapter single channel (vaultStatus/listVaultEntries/...).
// State authority stays with the adapter/store bridge snapshot; the
// island holds only ephemeral input drafts, never business state, and
// opens no second event/transport channel (live-updates single layer).
import React, { useEffect, useRef, useState } from "react";
import { createRoot, type Root } from "react-dom/client";
import {
  DndContext,
  DragOverlay,
  useDraggable,
  useDroppable,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import {
  JARVIS_DND_INSTRUCTIONS,
  jarvisCollisionDetection,
  jarvisDndAnnouncements,
  useJarvisDndSensors,
} from "./dnd-shared";
import { lazyImport } from "./lazy-chunk";
import { FormSelect } from "./form-island";
// Ownership/state badges + ownership picker: cards-island is the
// single rendering authority (batch4 semantic merge).
import { OwnBadge, OwnPick, StateBadge,
  type OwnPickSnapshot } from "./cards-island";
import { NavIcon } from "./icons";
import {
  buildOrgTree, chainOfCommand, layoutOrganization, routeReportingEdges,
  ORG_GEOMETRY, type LayoutNode,
} from "./org-layout";
import { EmptyState, ErrorRetry } from "./state-island";
import { I_ORG_ACTIONS } from "./iface-i-actions";

/* ---------- navigation (menu four items) ---------- */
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
    {NAV.map((n) => (
      <button type="button" key={n.view} data-v={n.view}
        className={(n.view === snap.current || (n.view === "work-tasks" && snap.current === "work")) ? "on" : ""}
        onClick={() => bridge.onShow(n.view)}>
        <NavIcon view={n.view === "work-tasks" ? "work" : n.view} />
        {n.label}
      </button>
    ))}
  </>);
}

/* ---------- org chart ---------- */
export interface OrgEmployee {
  id: string; name: string; role: string; dept: string; paused: boolean;
  parentAgentId: string; companyId: string;
  avatarSrc: string; avatarAlt: string;
  status: string; statusLabel: string; statusColor: string; statusTitle: string;
}
export interface OrgSnapshot {
  employees: OrgEmployee[]; availWidth: number; jarvisId: string;
  spaces: { id: string; name: string }[];
  formationText?: string;
}
export interface OrgBridge {
  onPick(id: string): void; onCreate(): void;
  // Employee dragged onto a Space chip; the host saves through the
  // same updateEmployee face as the right-click 移至 menu.
  onMoveEmployee(id: string, companyId: string): void;
  onOrgAction?: OrgActionFn;
  // iface338 I: company office panel.
  onIAction?: OrgActionFn;
}

function SpaceDrop({ id, name }: { id: string; name: string }) {
  const { isOver, setNodeRef } = useDroppable({
    id: "space:" + id,
    data: { kind: "space", companyId: id },
  });
  return (
    <span
      ref={setNodeRef}
      className={"dnd-drop dnd-space" + (isOver ? " is-over" : "")}
      data-dnd-space={id}
    >
      {name}
    </span>
  );
}

function OrgNode({
  node,
  snap,
  bridge,
}: {
  node: LayoutNode<OrgEmployee>;
  snap: OrgSnapshot;
  bridge: OrgBridge;
}) {
  const e = node.emp;
  const chain = chainOfCommand(snap.employees, e.id, snap.jarvisId);
  const boss = chain.length
    ? chain.map((c) => c.name).join(" ← ") + " ← Hughes" : "Hughes";
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({
    id: "emp:" + e.id,
    data: { kind: "employee", employeeId: e.id },
    disabled: !snap.spaces.length,
  });
  return (
    <div
      ref={setNodeRef}
      className={"org-node" + (isDragging ? " is-dragging" : "")}
      style={{
        left: node.x, top: node.y, width: node.width, height: node.height,
      }}
    >
      <button type="button" className="node" onClick={() => bridge.onPick(e.id)}
        aria-label={`${e.name}，${e.role}，上级：${boss}，点开独立聊天`}>
        <span className={"face av-anim-" + e.status}>
          <img loading="lazy" decoding="async" src={e.avatarSrc} alt={e.avatarAlt} />
        </span>
        <span>
          <b>{e.name}{e.paused ? "（已暂停）" : ""}</b>
          <span>{e.role} · {e.dept}</span>
          <StateBadge snap={{ state: e.status, label: e.statusLabel,
            color: e.statusColor, title: e.statusTitle }} />
        </span>
      </button>
      {snap.spaces.length > 0 && (
        <button
          type="button"
          className="dnd-handle org-drag-handle"
          aria-label={"拖动" + e.name + "到空间改归属"}
          title="拖到上方空间改归属（也可右键员工选「移至」）"
          {...attributes}
          {...listeners}
        >
          ⠿
        </button>
      )}
    </div>
  );
}

/* Hughes 顶层卡（beauty-audit P0 组织架构）：与员工卡同宽同风格、
   居中置顶，暖色描边区分顶层；汇报链小字只在此卡下出现一处
   （空态由 guide 链条段说明，卡下不再重复）。chain=false 为空态。 */
function HughesCard({ chain }: { chain: boolean }) {
  return (
    <div className="org-owner-wrap">
      <div className="org-owner" role="img"
        aria-label="Hughes，所有者，最终决定">
        <span className="org-owner-face" aria-hidden="true">H</span>
        <span className="org-owner-main">
          <b>Hughes</b>
          <span>所有者 · 最终决定</span>
        </span>
      </div>
      {/* 批E(16):汇报链只出现一次——空态 guide 链条段;有员工时
          组织图本身就是链,不再在 Hughes 卡下重复一行。 */}
      {chain ? <div className="org-owner-link" aria-hidden="true" /> : null}
    </div>
  );
}

function OrgStaticView({ snap, bridge }: { snap: OrgSnapshot; bridge: OrgBridge }) {
  const sensors = useJarvisDndSensors();
  const [activeId, setActiveId] = useState("");
  const root = <HughesCard chain={snap.employees.length > 0} />;
  const formation = snap.formationText ? (
    <div className="next-steps" role="status">{snap.formationText}</div>
  ) : null;
  if (!snap.employees.length)
    return (<>{root}{formation}
      {/* Guide card instead of a blank canvas: the chain that will
          appear, one line, one action. No fake nodes. */}
      <div className="org-empty-guide" data-jc-state="empty">
        <div className="org-empty-chain" aria-label="汇报链">
          <span>Hughes</span><i aria-hidden="true">→</i>
          <span>CEO</span><i aria-hidden="true">→</i>
          <span>空间负责人</span><i aria-hidden="true">→</i>
          <span>成员</span>
        </div>
        <p>创建第一位员工（CEO）后，组织图按汇报链自动生成。</p>
        <button type="button" className="btn-p"
          onClick={() => bridge.onCreate()}>＋ 创建第一位员工</button>
      </div></>);
  const tree = buildOrgTree(snap.employees, snap.jarvisId);
  const layout = layoutOrganization(
    tree, { width: snap.availWidth, height: 720 }, ORG_GEOMETRY);
  const routes = routeReportingEdges(layout.roots, ORG_GEOMETRY.gap);
  const flat: Array<LayoutNode<OrgEmployee>> = [];
  (function walk(ns: Array<LayoutNode<OrgEmployee>>) {
    for (const n of ns) { flat.push(n); walk(n.children); }
  })(layout.roots);
  const scale = Math.max(0.45, Math.min(1, snap.availWidth / layout.width));
  const labelOf = (id: string) => {
    if (id.startsWith("emp:"))
      return "员工" + (snap.employees.find((e) => e.id === id.slice(4))?.name ?? "");
    if (id.startsWith("space:")) {
      const companyId = id.slice(6);
      return companyId
        ? "空间" + (snap.spaces.find((c) => c.id === companyId)?.name ?? "")
        : "暂不归属空间";
    }
    return id;
  };
  function onDragStart(event: DragStartEvent) {
    setActiveId(String(event.active.id));
  }
  function onDragEnd(event: DragEndEvent) {
    setActiveId("");
    const employeeId = String(event.active.data.current?.employeeId ?? "");
    const over = event.over;
    if (!employeeId || !over) return;
    const data = over.data.current || {};
    if (data.kind !== "space") return;
    const employee = snap.employees.find((e) => e.id === employeeId);
    const companyId = String(data.companyId ?? "");
    if (employee && employee.companyId !== companyId)
      bridge.onMoveEmployee(employeeId, companyId);
  }
  const activeEmployee = snap.employees.find(
    (e) => "emp:" + e.id === activeId);
  return (
    <DndContext
      sensors={sensors}
      collisionDetection={jarvisCollisionDetection}
      onDragStart={onDragStart}
      onDragEnd={onDragEnd}
      onDragCancel={() => setActiveId("")}
      accessibility={{
        announcements: jarvisDndAnnouncements(labelOf),
        screenReaderInstructions: { draggable: JARVIS_DND_INSTRUCTIONS },
      }}
    >
      {root}{formation}
      {snap.spaces.length > 0 && (
        <div className="dnd-emp-strip" aria-label="拖员工到空间改归属">
          <span className="sub">拖员工到空间改归属：</span>
          {snap.spaces.map((c) => (
            <SpaceDrop key={c.id} id={c.id} name={c.name} />
          ))}
          <SpaceDrop id="" name="暂不归属空间" />
        </div>
      )}
      <div className="org-scroll">
        <div className="org-sizer" style={{
          width: Math.round(layout.width * scale),
          height: Math.round(layout.height * scale) }}>
          <div className="org-canvas" style={{
            width: layout.width, height: layout.height,
            transform: `scale(${scale})` }}>
            <svg className="org-edges" width={layout.width} height={layout.height} aria-hidden="true">
              {routes.map((r, i) => <path key={i} d={r.path} />)}
            </svg>
            {flat.map((n) => (
              <OrgNode key={n.id} node={n} snap={snap} bridge={bridge} />
            ))}
          </div>
        </div>
      </div>
      <DragOverlay>
        {activeEmployee ? (
          <div className="dnd-card dnd-overlay"><b>{activeEmployee.name}</b></div>
        ) : null}
      </DragOverlay>
    </DndContext>
  );
}

/* ---------- org chart lazy React Flow shell ---------- */
// React Flow (@xyflow/react, MIT) ships as a standalone lazy ES chunk
// (ui2-clean/assets/org-flow.js, synced to ui2-workbench/assets/);
// it is dynamic-imported only when the org surface first renders
// with employees, so the first-screen islands bundle stays free of
// it. Data/hierarchy authority is unchanged: this shell passes the
// existing org snapshot to mount(el, props, bridge); org-layout.ts
// judgement runs inside the chunk. While loading or if the chunk
// cannot load (offline/file), the static chart renders the same
// snapshot and the failure is labelled, never hidden.
interface OrgFlowHandle {
  update(props: OrgSnapshot): void;
  unmount(): void;
}
interface OrgFlowModule {
  mount(el: HTMLElement, props: OrgSnapshot,
    bridge: { onPick(id: string): void }): OrgFlowHandle;
}
let orgFlowModule: Promise<OrgFlowModule> | null = null;
function loadOrgFlow(): Promise<OrgFlowModule> {
  if (!orgFlowModule) {
    orgFlowModule = lazyImport<OrgFlowModule>("org-flow.js");
    orgFlowModule.catch(() => { orgFlowModule = null; });
  }
  return orgFlowModule;
}

export function OrgView({ snap, bridge }: { snap: OrgSnapshot; bridge: OrgBridge }) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const handleRef = useRef<OrgFlowHandle | null>(null);
  const snapRef = useRef(snap);
  snapRef.current = snap;
  const bridgeRef = useRef(bridge);
  bridgeRef.current = bridge;
  const [flowState, setFlowState] = useState<"loading" | "ready" | "failed">("loading");
  const hasEmployees = snap.employees.length > 0;
  useEffect(() => {
    if (!hasEmployees) return;
    let cancelled = false;
    loadOrgFlow().then((mod) => {
      if (cancelled || !hostRef.current) return;
      if (!handleRef.current) {
        handleRef.current = mod.mount(hostRef.current, snapRef.current, {
          onPick: (id) => bridgeRef.current.onPick(id),
        });
      } else {
        handleRef.current.update(snapRef.current);
      }
      setFlowState("ready");
    }).catch(() => { if (!cancelled) setFlowState("failed"); });
    return () => { cancelled = true; };
  }, [hasEmployees, snap]);
  useEffect(() => () => {
    handleRef.current?.unmount();
    handleRef.current = null;
  }, []);
  const panel = (<>
    {bridge.onOrgAction ? (
      <ActionPanel title="空间、模板与群聊管理"
        className="jc-adv-org"
        actions={ORG_ACTIONS} spaces={snap.spaces}
        onAction={bridge.onOrgAction} />
    ) : null}
    {bridge.onIAction ? (
      <ActionPanel title="空间办公室管理"
        sub="先选一个具体空间（全部空间不能执行），移除与删除类动作执行前先确认。"
        actions={I_ORG_ACTIONS}
        className="jc-adv-org"
        spaces={snap.spaces} onAction={bridge.onIAction} />
    ) : null}
  </>);
  if (!hasEmployees) return (<>
    <OrgStaticView snap={snap} bridge={bridge} />{panel}</>);
  const root = <HughesCard chain />;
  return (<>{flowState === "ready" ? root : null}
    <div ref={hostRef} className="org-flow-host" data-org-flow={flowState}
      style={{ display: flowState === "ready" ? undefined : "none" }} />
    {flowState !== "ready" ? (<>
      {flowState === "failed" ? (
        <p className="sub" role="status">组织图交互层未加载，已显示静态组织图。</p>
      ) : null}
      <OrgStaticView snap={snap} bridge={bridge} />
    </>) : null}
    {panel}
  </>);
}

/* ---------- space list (left rail section) ---------- */
export interface SpaceListItem { id: string; name: string; sub: string }
export interface SpaceListBridge { onOpen(id: string): void }

export function SpaceListView({ items, bridge }:
  { items: SpaceListItem[]; bridge: SpaceListBridge }) {
  return (<>
    <div className="spaces-h"><span>空间</span></div>
    {items.map((c) => (
      <button type="button" className="space-item" key={c.id}
        onClick={() => bridge.onOpen(c.id)}>
        <span className="sic">▦</span>
        <span>{c.name}<small>{c.sub}</small></span>
      </button>
    ))}
  </>);
}

/* ---------- space page (card grid) ---------- */
export interface SpaceCard {
  id: string; name: string; meta: string[]; names: string;
}
export function SpacePageView({ cards, bridge }:
  { cards: SpaceCard[]; bridge: SpaceListBridge }) {
  return (
    <div className="page"><h2>空间</h2>
      <p className="sub">员工在空间里干活，成员、主管与任务状态一目了然。</p>
      {cards.length ? (
        <div className="jc-space-grid">
          {cards.map((c) => (
            <div className="jc-space-card" key={c.id} role="button" tabIndex={0}
              onClick={() => bridge.onOpen(c.id)}
              onKeyDown={(e) => { if (!e.repeat && e.target === e.currentTarget && e.key === "Enter") bridge.onOpen(c.id); }}>
              <h3>{c.name}</h3>
              <div className="jc-space-meta">
                {c.meta.map((m, i) => <span key={i}>{m}</span>)}
              </div>
              <div className="jc-space-members">{c.names}</div>
              <button type="button" className="btn-p"
                onClick={(e) => { e.stopPropagation(); bridge.onOpen(c.id); }}>
                打开空间</button>
            </div>
          ))}
        </div>
      ) : (
        <EmptyState variant="page" title="还没有空间"
          text="点左上角空间菜单里的「＋ 建空间」创建第一个。" />
      )}
    </div>
  );
}

/* ---------- Living stage + company (space) page ---------- */
export interface StageActor {
  id: string; name: string; state: string; anim: string; bubble: string;
  badgeLabel: string; badgeColor: string; title: string;
  avatarSrc: string; avatarAlt: string;
  collaborating: boolean; collabWith: string[];
}
export interface StageZone { dept: string; actors: StageActor[] }
export interface CompanySnapshot {
  id: string; name: string; live: boolean; stageNote: string;
  zones: StageZone[]; memberCount: number;
  groups: Array<{ dept: string; members: Array<{
    id: string; name: string; avatarSrc: string; avatarAlt: string;
    // Real employee status for mascot motion; host fills it from
    // the same statusOf authority as the badge (never guessed).
    status?: string;
    badgeLabel: string; badgeColor: string }> }>;
  tasks: Array<{ text: string; done: boolean; ownerName: string }>;
  acts: Array<{ t: string; text: string }>;
  outputs: string[];
  msgs: Array<{ fromName: string; me: boolean; t: string; text: string }>;
}
export interface CompanyBridge {
  onPick(id: string): void;
  onBack(): void;
  onAddTask(text: string): void;
  onToggleTask(index: number): void;
  onSendMsg(text: string): void;
}

// Collaborating actors lean toward each other (former host layoutCollab,
// same math; reduced-motion respected, transform only, no state).
// Reduced-motion is enforced here, not by a CSS priority override: the
// inline lean is stashed and cleared while reduced (including a live OS
// toggle mid-session) and restored verbatim when motion is allowed again.
// The judgement itself is sole-sourced in host window.JarvisPerf
// (system prefers-reduced-motion OR manual setting); this island only
// consumes it, falling back to the media query if the host module is
// absent. The host perf-change event catches the manual toggle live.
function useCollabLayout(ref: React.RefObject<HTMLDivElement | null>, key: string) {
  useEffect(() => {
    const stage = ref.current;
    if (!stage) return;
    const mq = matchMedia("(prefers-reduced-motion: reduce)");
    const reducedNow = () => {
      const perf = (window as unknown as {
        JarvisPerf?: { reducedMotion(): boolean };
      }).JarvisPerf;
      return perf ? perf.reducedMotion() : mq.matches;
    };
    const applyReduced = () => {
      stage.querySelectorAll<HTMLElement>(".ls-actor").forEach((el) => {
        if (reducedNow()) {
          if (el.style.transform) {
            el.dataset.lsLean = el.style.transform;
            el.style.transform = "";
          }
        } else if (el.dataset.lsLean) {
          el.style.transform = el.dataset.lsLean;
          delete el.dataset.lsLean;
        }
      });
    };
    mq.addEventListener("change", applyReduced);
    window.addEventListener("jarvis-perf-change", applyReduced);
    const cleanup = () => {
      mq.removeEventListener("change", applyReduced);
      window.removeEventListener("jarvis-perf-change", applyReduced);
    };
    if (reducedNow()) return cleanup;
    const actors = new Map<string, HTMLElement>();
    stage.querySelectorAll<HTMLElement>(".ls-actor").forEach((el) => {
      if (el.dataset.emp) actors.set(el.dataset.emp, el);
    });
    stage.querySelectorAll<HTMLElement>('.ls-actor[data-activity="collaborating"]')
      .forEach((el) => {
        const withIds = (el.dataset.collabWith || "").split(",").filter(Boolean);
        let partner: HTMLElement | undefined;
        for (const id of withIds)
          if (actors.get(id) && id !== el.dataset.emp) { partner = actors.get(id); break; }
        if (!partner) {
          const others = stage.querySelectorAll<HTMLElement>(
            '.ls-actor[data-activity="collaborating"]');
          others.forEach((o) => { if (!partner && o !== el) partner = o; });
        }
        if (!partner) return;
        const a = el.getBoundingClientRect(), p = partner.getBoundingClientRect();
        if (!a.width || !p.width) return;
        const rawDx = ((p.left + p.width / 2) - (a.left + a.width / 2)) * 0.32;
        let dx = Math.max(-64, Math.min(64, rawDx));
        if (Math.abs(dx) < 22)
          dx = (el.dataset.emp || "") < (partner.dataset.emp || "") ? 26 : -26;
        const dy = Math.max(-16, Math.min(16,
          ((p.top + p.height / 2) - (a.top + a.height / 2)) * 0.18));
        el.style.transform = `translate(${dx.toFixed(1)}px,${dy.toFixed(1)}px)`;
        const face = el.querySelector<HTMLElement>(".ls-face");
        if (face) face.style.transform = dx < -4 ? "scaleX(-1)" : "";
      });
    return cleanup;
  }, [ref, key]);
}

export function StageView({ snap, bridge }:
  { snap: CompanySnapshot; bridge: CompanyBridge }) {
  const ref = useRef<HTMLDivElement | null>(null);
  useCollabLayout(ref, JSON.stringify(snap.zones));
  return (
    <div className="ls-stage" data-company={snap.id} ref={ref}>
      <div className="ls-stage-h"><b>🏠 {snap.name}</b>{" "}
        <small>员工在工位活动，状态来自{snap.stageNote}；点员工进它的独立聊天</small></div>
      {!snap.memberCount ? (
        <EmptyState className="ls-empty" title="这个空间还没有员工"
          text="创建员工时选这个空间，吉祥物会自动出现在舞台上。" />
      ) : snap.zones.map((z) => (
        <div className="ls-zone" key={z.dept}>
          <span className="ls-zone-h">{z.dept}</span>
          <div className="ls-floor">
            {z.actors.map((a) => (
              <button type="button" className="ls-actor" key={a.id}
                data-emp={a.id} data-state={a.state}
                data-activity={a.collaborating ? "collaborating" : undefined}
                data-collab-with={a.collaborating ? a.collabWith.join(",") : undefined}
                aria-label={`${a.name}，${a.badgeLabel}，点开独立聊天`}
                title={a.title} onClick={() => bridge.onPick(a.id)}>
                {a.bubble ? <span className="ls-bubble">{a.bubble}</span> : null}
                <span className="ls-face"><span className={"ls-body " + a.anim}>
                  <img loading="lazy" decoding="async" src={a.avatarSrc} alt={a.avatarAlt} />
                </span></span>
                <span className="ls-shadow"></span><span className="ls-desk"></span>
                <span className="ls-name">{a.name}</span>
                <span className="ls-state">
                  <i style={{ background: a.badgeColor }}></i>{a.badgeLabel}</span>
              </button>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

export function CompanyView({ snap, bridge }:
  { snap: CompanySnapshot; bridge: CompanyBridge }) {
  const [msgDraft, setMsgDraft] = useState("");
  const addTask = () => { bridge.onAddTask(""); };
  const sendMsg = () => { bridge.onSendMsg(msgDraft); setMsgDraft(""); };
  return (
    <div className="sp-wrap">
      <button type="button" className="chip" onClick={() => bridge.onBack()}>‹ 返回</button>
      <h2 className="sp-title">{snap.name}</h2>
      <p className="sub">空间 · 员工在这里干活，部门分组、状态可见。
        {snap.live
          ? "成员归属与状态为真实后端数据；任务/动态/成果/空间聊天仍为本机数据。"
          : "本机数据。"}</p>
      <StageView snap={snap} bridge={bridge} />
      <div className="sp-grid">
        <div className="sp-card"><h3>部门与成员状态</h3>
          {!snap.groups.length && (
            <p className="sp-empty">这个空间还没有部门成员。创建员工并归到这个空间后，部门与状态会出现在这里。</p>
          )}
          {snap.groups.map((g) => (
            <React.Fragment key={g.dept}>
              <div className="sp-dept">{g.dept}</div>
              {g.members.map((m) => (
                <button type="button" className="sp-member" key={m.id}
                  aria-label={`${m.name}，点开独立聊天`}
                  onClick={() => bridge.onPick(m.id)}>
                  <span className={"face av-anim-" + (m.status || "idle")}>
                    <img loading="lazy" decoding="async" src={m.avatarSrc} alt={m.avatarAlt} />
                  </span>
                  <span className="sp-member-name">{m.name}</span>
                  <span className="sp-badge">
                    <i style={{ background: m.badgeColor }}></i>{m.badgeLabel}</span>
                </button>
              ))}
            </React.Fragment>
          ))}
        </div>
        <div className="sp-card"><h3>任务清单</h3>
          {snap.tasks.length ? snap.tasks.map((t, i) => (
            <label className={"sp-task" + (t.done ? " done" : "")} key={i}>
              <input type="checkbox" checked={t.done}
                onChange={() => bridge.onToggleTask(i)} />
              <span>{t.text}{t.ownerName
                ? <> <small style={{ color: "var(--ink3)" }}>· {t.ownerName}</small></>
                : null}</span>
            </label>
          )) : <p className="sp-empty">还没有任务，在下面派第一个活。</p>}
          <div className="sp-row">
            <button type="button" className="btn-p" onClick={addTask}>派活</button>
            <span className="sub">打开统一派活表单，空间已预填。</span>
          </div>
        </div>
        <div className="sp-card"><h3>协作动态</h3>
          {snap.acts.length ? snap.acts.map((a, i) => (
            <div className="sp-act" key={i}>{a.t} · {a.text}</div>
          )) : <p className="sp-empty">协作动态会出现在这里。</p>}
        </div>
        <div className="sp-card"><h3>成果区</h3>
          {snap.outputs.length ? snap.outputs.map((o, i) => (
            <div className="sp-act" key={i}>📄 {o}</div>
          )) : <p className="sp-empty">成果会沉淀在这里。</p>}
        </div>
      </div>
      <div className="sp-card sp-chat-card"><h3>空间聊天</h3>
        {snap.msgs.length ? snap.msgs.map((m, i) => (
          <div className={"sp-msg" + (m.me ? " me" : "")} key={i}>
            <b>{m.fromName}</b> <small className="sp-msg-t">{m.t}</small>
            <div className="bub">{m.text}</div>
          </div>
        )) : <p className="sp-empty">在空间里说话，成员员工都看得见。</p>}
        <div className="sp-row">
          <input className="spMsgIn" aria-label="空间聊天输入" placeholder="在空间里说点什么…"
            value={msgDraft} onChange={(e) => setMsgDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.nativeEvent.isComposing &&
                  e.nativeEvent.keyCode !== 229) sendMsg();
            }} />
          <button type="button" className="btn-p" onClick={sendMsg}>发送</button>
        </div>
      </div>
    </div>
  );
}

/* ---------- vault entry list ---------- */
export interface VaultEntry {
  id: string; label: string; typeLabel: string; sub: string;
  secretPresent: boolean;
  ownScope: string; ownSpaceId: string; ownLabel: string;
}
export interface VaultSnapshot {
  live: boolean; locked: boolean; total: number | null;
  cats: Array<[string, string]>; cat: string; q: string;
  err: string; corruptCount: number; corruptIds: string[];
  entries: VaultEntry[];
  importSpaces: Array<{ spaceId: string; name: string; current: boolean }>;
  importSel: string;
  /* W1 保险库整合：原设置分散面的独有能力迁入内页唯一面——
     钥匙串保管状态/姿态摘要/密码工具/连接服务；宿主 JarvisVault
     经 adapter 单通道供数，秘密只经 onAct vals 瞬态传入、用后即清。 */
  keyring: string; posture: string; msg: string;
  genShown: string; genStrength: string;
  connPick: OwnPickSnapshot;
}
export interface VaultBridge {
  onCat(cat: string): void;
  onSearch(q: string): void;
  onAct(act: string, id: string, vals?: Record<string, string>): void;
  onImport(file: File): void;
}

const rowFlex: React.CSSProperties = {
  display: "flex", gap: "var(--sp-2)", flexWrap: "wrap", alignItems: "center", marginBottom: "var(--sp-3)" };

export function VaultView({ snap, bridge }:
  { snap: VaultSnapshot; bridge: VaultBridge }) {
  const [q, setQ] = useState(snap.q);
  useEffect(() => { setQ(snap.q); }, [snap.q]);
  const [vals, setVals] = useState<Record<string, string>>({});
  const inpStyle: React.CSSProperties = { minHeight: 44, minWidth: 0,
    border: "1px solid var(--line)", borderRadius: "var(--rd-12)",
    padding: "0 var(--sp-3)" };
  const tool = (act: string, keys: string[]) => {
    const picked: Record<string, string> = {};
    for (const k of keys) picked[k] = vals[k] ?? "";
    bridge.onAct(act, "", picked);
    setVals((cur) => {
      const next = { ...cur };
      for (const k of keys) if (/Pw|Token|Secret/.test(k)) next[k] = "";
      return next;
    });
  };
  const tin = (k: string, ph: string, secret = false) => (
    <input type={secret ? "password" : "text"} aria-label={ph}
      placeholder={ph} autoComplete="off" style={inpStyle}
      value={vals[k] ?? ""}
      onChange={(e) => setVals({ ...vals, [k]: e.target.value })} />
  );
  return (<>
    <div style={rowFlex}>
      <span className="set-state-badge">{snap.live ? "已连接后端" : "未连接后端 · 不保存凭据"}</span>
      {snap.live ? (snap.locked ? (<>
        <span className="set-state-badge">已锁定</span>
        <button type="button" className="btn-p"
          onClick={() => bridge.onAct("unlock", "")}>解锁保险库</button></>
      ) : (<>
        <span className="set-state-badge on">已解锁{snap.total == null ? "" : ` · 共 ${snap.total} 条`}</span>
        <button type="button" className="chip"
          onClick={() => bridge.onAct("lock", "")}>锁定</button></>
      )) : null}
      <button type="button" className="btn-p"
        onClick={() => bridge.onAct("add", "")}>＋ 添加条目</button>
    </div>
    {(snap.posture || snap.keyring) ? (
      <p className="sub" role="status">
        {[snap.posture, snap.keyring].filter(Boolean).join("；")}</p>
    ) : null}
    <div style={rowFlex}>
      <span>导入归属空间</span>
      <OwnPick snap={{ cls: "vault-import-space", label: "导入归属空间",
        selected: snap.importSel,
        options: [{ value: "", label: "所有空间都能用" }].concat(
          snap.importSpaces.map((c) => ({ value: c.spaceId,
            label: "空间「" + c.name + "」" + (c.current ? "（当前）" : "") }))) }} />
      <label className="chip" style={{ cursor: "pointer" }}>导入 JSON
        <input type="file" accept=".json" style={{ display: "none" }}
          onChange={(e) => {
            const f = e.target.files && e.target.files[0];
            if (f) bridge.onImport(f);
            e.target.value = "";
          }} />
      </label>
      <button type="button" className="chip"
        onClick={() => bridge.onAct("export", "")}>导出掩码备份</button>
    </div>
    <div style={rowFlex}>
      {snap.cats.map(([id, label]) => (
        <button type="button" key={id}
          className={"chip" + (snap.cat === id ? " on" : "")}
          onClick={() => bridge.onCat(id)}>{label}</button>
      ))}
      <input className="jc-vault-q" type="search" placeholder="搜索名称/账号"
        value={q} aria-label="搜索保险库"
        style={{ minHeight: 44, flex: "1 1 220px", minWidth: 0,
          border: "1px solid var(--line)",
          borderRadius: "var(--rd-12)", padding: "0 var(--sp-3)" }}
        onChange={(e) => { setQ(e.target.value); bridge.onSearch(e.target.value); }} />
    </div>
    {snap.err ? (
      <ErrorRetry variant="card" title="保险库暂时不可用" text={snap.err}
        onRetry={() => bridge.onAct("retry", "")} />
    ) : null}
    {snap.corruptCount ? (
      <div className="card" role="alert"><b>{snap.corruptCount} 条记录损坏</b>
        <p>已隔离显示，不影响其他条目；原始数据未删除。
          {snap.corruptIds.length
            ? "编号：" + snap.corruptIds.join("、")
              + "，请截图发给 Hughes 处理。" : ""}</p></div>
    ) : null}
    {snap.live && snap.locked ? (
      <EmptyState variant="page" title="保险库已锁定" text="解锁后才能查看条目列表。" />
    ) : !snap.entries.length ? (
      <EmptyState variant="page" title="还没有条目"
        text="添加第一条登录信息、支付卡、联系信息或环境密钥。" />
    ) : (
      <div className="cards">
        {snap.entries.map((e) => (
          <div className="card" key={e.id} data-vault-entry={e.id}>
            <div style={{ display: "flex", gap: "var(--sp-3)",
              alignItems: "center", flexWrap: "wrap" }}>
              <b style={{ flex: "1 1 160px", minWidth: 0 }}>{e.label}</b>
              <span className="chip">{e.typeLabel}</span>
              <OwnBadge snap={{ scope: e.ownScope, spaceId: e.ownSpaceId,
                label: e.ownLabel }} />
            </div>
            {e.sub ? <p>{e.sub}</p> : null}
            <p>{e.secretPresent ? "凭据已保存（掩码显示）" : "无凭据字段"}</p>
            <div style={{ display: "flex", gap: "var(--sp-2)", flexWrap: "wrap" }}>
              <button type="button" className="chip"
                onClick={() => bridge.onAct("reveal", e.id)}>查看</button>
              <button type="button" className="chip"
                onClick={() => bridge.onAct("edit", e.id)}>编辑</button>
              <button type="button" className="chip"
                title="申请让员工使用这条凭据，批准后一次性放行"
                onClick={() => bridge.onAct("use", e.id)}>申请使用</button>
              <button type="button" className="chip"
                onClick={() => bridge.onAct("del", e.id)}>删除</button>
            </div>
          </div>
        ))}
      </div>
    )}
    <div className="card" style={{ marginTop: "var(--sp-3)" }}>
      <b>密码工具</b>
      <p>生成密码一次显示可清除；强度只评分不保存</p>
      <div style={rowFlex}>
        <button type="button" className="chip"
          onClick={() => tool("generate", [])}>生成强密码</button>
        {tin("vaultStrengthPw", "测强度的密码", true)}
        <button type="button" className="chip"
          onClick={() => tool("strength", ["vaultStrengthPw"])}>测强度</button>
      </div>
      {snap.genShown ? (
        <div style={rowFlex}>
          <span>刚生成的密码（一次显示）</span>
          <code>{snap.genShown}</code>
          {snap.genStrength ? <span>强度 {snap.genStrength}</span> : null}
          <span>用完立即清除；不存本机、不进日志</span>
          <button type="button" className="chip"
            onClick={() => bridge.onAct("gen-clear", "")}>清除显示</button>
        </div>
      ) : null}
    </div>
    <div className="card" style={{ marginTop: "var(--sp-3)" }}>
      <b>连接服务</b>
      <p>凭据只写不回显，只发后端校验保存进保险库；归属空间在此选择（不选=所有空间都能用），Slack / WordPress 同此归属</p>
      <div style={rowFlex}>
        <span>连接 Notion</span>
        <OwnPick snap={snap.connPick} />
        {tin("notionToken", "Notion 令牌（只写不回显）", true)}
        <button type="button" className="chip"
          onClick={() => tool("conn-notion", ["notionToken"])}>连Notion</button>
      </div>
      <div style={rowFlex}>
        <span>连接 Slack</span>
        <span>令牌与签名密钥只写不回显</span>
        {tin("slackToken", "Slack 机器人令牌", true)}
        {tin("slackSecret", "Slack 签名密钥", true)}
        <button type="button" className="chip"
          onClick={() => tool("conn-slack",
            ["slackToken", "slackSecret"])}>连 Slack</button>
      </div>
      <div style={rowFlex}>
        <span>连接 WordPress</span>
        <span>应用密码只写不回显</span>
        {tin("wpSite", "WordPress 站点地址")}
        {tin("wpUser", "WordPress 用户名")}
        {tin("wpAppPw", "WordPress 应用密码", true)}
        <button type="button" className="chip"
          onClick={() => tool("conn-wordpress",
            ["wpSite", "wpUser", "wpAppPw"])}>连 WordPress</button>
      </div>
    </div>
    {snap.msg ? <p className="sub" role="status">{snap.msg}</p> : null}
  </>);
}


/* ---------- 接口586 A组织簇：真管理面板（目录式动作） ----------
   每个动作对应 Adapter 一个真实方法，经宿主 bridge 显式分发；
   失败诚实显示后端错误，不造假成功。Space 可见性由后端裁定，
   面板不做前端过滤。定版三区/菜单不变，面板只在组织架构页与
   员工资料内出现。 */
export interface OrgActionField {
  k: string; label: string;
  type?: "text" | "textarea" | "number" | "checkbox" | "boolselect"
    | "json" | "list" | "nulltext" | "space" | "select" | "file" | "files";
  req?: boolean; def?: string; options?: string[];
}
export interface OrgAction {
  id: string; label: string; group: string;
  confirm?: string; fields?: OrgActionField[];
}
export type OrgActionFn = (
  action: string, payload: Record<string, unknown>) => Promise<unknown>;

export function ActionPanel({ title, sub, actions, defaults, spaces,
  onAction, className }: {
  title: string; sub?: string; actions: OrgAction[];
  defaults?: Record<string, string>;
  spaces?: { id: string; name: string }[];
  onAction: OrgActionFn;
  /* 面板专属形态类（如组织页 jc-adv-org 收窄宽度）；通用行式对齐
     在 CSS details.jc-adv 段，各引用面板共用同一对齐规则。 */
  className?: string;
}) {
  const [actionId, setActionId] = useState(actions[0]?.id ?? "");
  const [vals, setVals] = useState<Record<string, string>>({});
  const [fileVals, setFileVals] = useState<Record<string, File[]>>({});
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState("");
  const [resultSummary, setResultSummary] = useState("");
  const [err, setErr] = useState("");
  const action = actions.find((a) => a.id === actionId) ?? actions[0];
  const groups = [...new Set(actions.map((a) => a.group))];
  /* 空间单源（产品升级 P0）：凡 spaceId/companyId/body.space_id 字段
     一律空间选择器，不再手填原始 ID；选项与当前空间取宿主单源
     companyOptions()/_spaceFilter（跨页保留），面板显式传入优先。 */
  const isSpaceField = (f: OrgActionField) =>
    f.type === "space"
    || (!f.type && ["spaceId", "companyId", "body.space_id",
      "body.company_id", "body.source_company_id"].includes(f.k));
  const host = window as unknown as {
    companyOptions?: () => { id: string; name: string }[];
    _spaceFilter?: string;
  };
  const spaceOptions = spaces?.length ? spaces
    : (host.companyOptions ? host.companyOptions() : []);
  const currentSpace = defaults?.spaceId ?? defaults?.companyId
    ?? host._spaceFilter ?? "";
  const defOf = (f: OrgActionField) => {
    const d = f.def ?? "";
    if (d.startsWith("@")) return defaults?.[d.slice(1)] ?? "";
    if (!d && isSpaceField(f)) return currentSpace;
    return d;
  };
  const valOf = (f: OrgActionField) =>
    vals[action.id + ":" + f.k] ?? defOf(f);
  async function run() {
    if (!action || busy) return;
    const payload: Record<string, unknown> = {};
    const body: Record<string, unknown> = {};
    let hasBody = false;
    for (const f of action.fields ?? []) {
      if (f.type === "file" || f.type === "files") {
        const picked = fileVals[action.id + ":" + f.k] ?? [];
        if (!picked.length) {
          if (f.req) { setErr("请填写：" + f.label); return; }
          continue;
        }
        if (f.type === "files") payload[f.k] = picked;
        else payload[f.k] = picked[0];
        continue;
      }
      const raw = valOf(f).trim();
      let v: unknown;
      if (f.type === "checkbox") v = raw === "true";
      else if (f.type === "boolselect") {
        if (!raw) continue;
        v = raw === "true";
      } else if (!raw) {
        if (f.req) { setErr("请填写：" + f.label); return; }
        if (f.type === "nulltext") v = null;
        else continue;
      } else if (f.type === "number") {
        v = Number(raw);
        if (!Number.isFinite(v as number)) {
          setErr(f.label + " 必须是数字"); return;
        }
      } else if (f.type === "list") {
        v = raw.split(/[,，\n]/).map((x) => x.trim()).filter(Boolean);
      } else if (f.type === "json") {
        try { v = JSON.parse(raw); } catch {
          setErr(f.label + " 不是合法 JSON"); return;
        }
      } else v = raw;
      if (f.k === "body") { payload.body = v; hasBody = true; }
      else if (f.k.startsWith("body.")) {
        body[f.k.slice(5)] = v; hasBody = true;
      } else payload[f.k] = v;
    }
    if (hasBody && payload.body === undefined) payload.body = body;
    if (action.confirm) {
      const confirmFn = (window as unknown as {
        inlineConfirm?: (msg: string) => Promise<boolean>;
      }).inlineConfirm;
      if (!confirmFn || !(await confirmFn(action.confirm))) return;
    }
    setBusy(true); setErr(""); setResult(""); setResultSummary("");
    try {
      const d = await onAction(action.id, payload);
      const data = (d ?? {}) as Record<string, unknown>;
      const msg = typeof data.message === "string" ? data.message
        : typeof data.detail === "string" ? data.detail : "";
      const total = typeof data.total === "number" ? data.total
        : Array.isArray(data.items) ? data.items.length : null;
      setResultSummary(msg || (total !== null ? "共 " + total + " 条"
        : data.ok === true ? "已完成" : "后端已返回，详情见原始结果"));
      const rawJson = JSON.stringify(data, null, 2);
      setResult(rawJson.length > 8000
        ? rawJson.slice(0, 8000)
          + "\n…（原始结果已截断显示，共 " + rawJson.length + " 字）"
        : rawJson);
    } catch (e: any) {
      setErr(String(e?.message ?? e));
    } finally { setBusy(false); }
  }
  if (!action) return null;
  return (
    <details className={"jc-adv" + (className ? " " + className : "")}>
      <summary>{title}</summary>
      {sub ? <p className="jc-adv-sub">{sub}</p> : null}
      <div className="jc-adv-body">
        <label>操作
          <FormSelect value={action.id} aria-label={title + "操作"}
            onValueChange={(v) => { setActionId(v);
              setErr(""); setResult(""); }}>
            {groups.map((g) => (
              <optgroup key={g} label={g}>
                {actions.filter((a) => a.group === g).map((a) => (
                  <option key={a.id} value={a.id}>{a.label}</option>
                ))}
              </optgroup>
            ))}
          </FormSelect>
        </label>
        {(action.fields ?? []).map((f) => {
          const key = action.id + ":" + f.k;
          const set = (v: string) =>
            setVals((s) => ({ ...s, [key]: v }));
          if (f.type === "file" || f.type === "files") return (
            <label key={f.k}>{f.label}
              <input type="file" aria-label={f.label}
                multiple={f.type === "files"}
                onChange={(e) => setFileVals((s) => ({
                  ...s, [key]: [...(e.target.files ?? [])] }))} />
            </label>
          );
          if (f.type === "checkbox") return (
            <label key={f.k}>
              <input type="checkbox" checked={valOf(f) === "true"}
                onChange={(e) => set(e.target.checked ? "true" : "false")} />
              {" "}{f.label}
            </label>
          );
          if (isSpaceField(f)) return (
            <label key={f.k}><span>{f.label}{f.req ? <span className="jc-adv-req" aria-hidden="true"> *</span> : null}</span>
              <FormSelect value={valOf(f)} aria-label={f.label}
                onValueChange={(v) => set(v)}>
                <option value="">{f.req ? "请选择空间" : "不填（全部可见范围）"}</option>
                {spaceOptions.map((s) => (
                  <option key={s.id} value={s.id}>{s.name}</option>
                ))}
              </FormSelect>
              {f.req && !valOf(f) ? (
                <small className="jc-adv-hint">必须选一个具体空间，全部空间不能执行这一步。</small>
              ) : null}
            </label>
          );
          if (f.type === "select" || f.type === "boolselect") return (
            <label key={f.k}><span>{f.label}{f.req ? <span className="jc-adv-req" aria-hidden="true"> *</span> : null}</span>
              <FormSelect value={valOf(f)} aria-label={f.label}
                onValueChange={(v) => set(v)}>
                {f.type === "boolselect" ? (<>
                  <option value="">不改</option>
                  <option value="true">是</option>
                  <option value="false">否</option>
                </>) : (<>
                  {!f.req && <option value="">不填</option>}
                  {(f.options ?? []).map((o) => (
                    <option key={o} value={o}>{o}</option>
                  ))}
                </>)}
              </FormSelect>
            </label>
          );
          if (f.type === "textarea" || f.type === "json") return (
            <label key={f.k}><span>{f.label}{f.req ? <span className="jc-adv-req" aria-hidden="true"> *</span> : null}</span>
              <textarea value={valOf(f)} aria-label={f.label} rows={4}
                onChange={(e) => set(e.target.value)} />
            </label>
          );
          return (
            <label key={f.k}><span>{f.label}{f.req ? <span className="jc-adv-req" aria-hidden="true"> *</span> : null}</span>
              <input value={valOf(f)} aria-label={f.label}
                inputMode={f.type === "number" ? "decimal" : undefined}
                onChange={(e) => set(e.target.value)} />
            </label>
          );
        })}
        <div>
          {/* 执行键与控件列左对齐（jc-adv-run 定宽偏移），不再悬空；
              下拉触发器同为 button，绝不吃这条偏移（CSS 已分开）。 */}
          <button type="button" className="btn-p jc-adv-run" disabled={busy}
            onClick={() => void run()}>
            {busy ? "执行中…" : "执行：" + action.label}
          </button>
        </div>
        {err && <p className="sub" role="alert">{err}</p>}
        {result && (
          <div className="jc-adv-result-wrap" role="status">
            <p className="jc-adv-result-head">
              <b>执行结果</b>
              <span>{resultSummary}</span>
            </p>
            <details className="jc-adv-result-raw">
              <summary>原始结果</summary>
              <pre className="jc-adv-result">{result}</pre>
            </details>
          </div>
        )}
      </div>
    </details>
  );
}

export const ORG_ACTIONS: OrgAction[] = [
 {"id": "validateAllowedDomains", "label": "校验允许域名", "group": "空间", "fields": [{"k": "companyId", "label": "空间", "type": "space", "req": true}, {"k": "body.domains", "label": "域名（逗号分隔）", "type": "list", "req": true}]},
 {"id": "getCompanySpace", "label": "查看空间", "group": "空间", "fields": [{"k": "companyId", "label": "空间", "type": "space", "req": true}]},
 {"id": "listCompanySpaces", "label": "列出空间", "group": "空间"},
 {"id": "getCompanySpaceDetail", "label": "空间详情", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}]},
 {"id": "listCompanySpaceBots", "label": "空间员工", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}]},
 {"id": "listCompanySpaceMembers", "label": "空间成员", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}]},
 {"id": "addCompanySpaceMember", "label": "添加空间成员", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}, {"k": "body.principal_id", "label": "成员账号", "req": true}, {"k": "body.role", "label": "角色", "def": "member"}]},
 {"id": "patchCompanySpaceMember", "label": "改成员角色", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}, {"k": "principalId", "label": "成员账号", "req": true}, {"k": "body.role", "label": "新角色", "req": true}]},
 {"id": "removeCompanySpaceMember", "label": "移除空间成员", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}, {"k": "principalId", "label": "成员账号", "req": true}], "confirm": "确认移除该空间成员？"},
 {"id": "listCompanySpaceRecords", "label": "空间记录", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}, {"k": "kind", "label": "记录类型"}]},
 {"id": "createCompanySpaceRecord", "label": "新增空间记录", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}, {"k": "body.kind", "label": "记录类型", "req": true}, {"k": "body.payload", "label": "内容", "type": "textarea"}, {"k": "body.bot_id", "label": "关联员工 ID"}]},
 {"id": "listSpacesV1", "label": "列出空间（V1）", "group": "空间"},
 {"id": "createSpaceV1", "label": "新建空间（V1）", "group": "空间", "fields": [{"k": "body.name", "label": "空间名", "req": true}, {"k": "body.intro", "label": "一句话介绍"}]},
 {"id": "getSpaceV1", "label": "空间详情（V1）", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}]},
 {"id": "deleteSpaceV1", "label": "删除空间（V1）", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}], "confirm": "确认删除该空间？此操作不可撤销。"},
 {"id": "addSpaceMemberV1", "label": "添加成员（V1）", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}, {"k": "body.principal", "label": "成员账号", "req": true}, {"k": "body.role", "label": "角色", "type": "select", "def": "member", "options": ["member", "admin"]}]},
 {"id": "removeSpaceMemberV1", "label": "移除成员（V1）", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}, {"k": "principal", "label": "成员账号", "req": true}], "confirm": "确认移除该成员？"},
 {"id": "addSpaceTask", "label": "空间任务墙加任务", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}, {"k": "body.title", "label": "任务标题", "req": true}, {"k": "body.assignee", "label": "负责人账号"}]},
 {"id": "patchSpaceTask", "label": "改空间任务", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}, {"k": "itemId", "label": "任务 ID", "req": true}, {"k": "body.title", "label": "新标题"}, {"k": "body.status", "label": "状态", "type": "select", "options": ["todo", "doing", "done"]}, {"k": "body.assignee", "label": "负责人账号"}]},
 {"id": "deleteSpaceTask", "label": "删空间任务", "group": "空间", "fields": [{"k": "spaceId", "label": "空间", "type": "space", "req": true}, {"k": "itemId", "label": "任务 ID", "req": true}], "confirm": "确认删除该空间任务？"},
 {"id": "adoptEmployee", "label": "取用员工副本", "group": "员工管理", "fields": [{"k": "body.name", "label": "员工名", "req": true}, {"k": "body.owner", "label": "来源账号"}, {"k": "body.as_name", "label": "复制后的名字"}]},
 {"id": "batchHireEmployees", "label": "批量创建员工", "group": "员工管理", "fields": [{"k": "body.employees", "label": "员工条目 JSON 数组", "type": "json", "req": true}], "confirm": "确认批量创建这些员工？"},
 {"id": "listEmployeeCapabilities", "label": "可选默认能力清单", "group": "员工管理"},
 {"id": "listGlobalCorrectionRules", "label": "全局纠正规矩", "group": "员工管理", "fields": [{"k": "includeRevoked", "label": "含已撤销", "type": "checkbox"}]},
 {"id": "addGlobalCorrectionRule", "label": "新增全局纠正规矩", "group": "员工管理", "fields": [{"k": "body.content", "label": "规矩内容", "type": "textarea", "req": true}, {"k": "body.source", "label": "来源"}]},
 {"id": "revokeGlobalCorrectionRule", "label": "撤销全局纠正规矩", "group": "员工管理", "fields": [{"k": "ruleId", "label": "规矩 ID", "req": true}, {"k": "body.reason", "label": "撤销原因"}], "confirm": "确认撤销这条全局纠正规矩？"},
 {"id": "importEmployeePreview", "label": "导入员工预览", "group": "员工管理", "fields": [{"k": "body.config", "label": "导出的员工配置 JSON", "type": "json", "req": true}, {"k": "body.on_conflict", "label": "冲突处理", "type": "select", "def": "skip", "options": ["skip", "rename"]}, {"k": "body.as_name", "label": "导入后的名字"}]},
 {"id": "importEmployee", "label": "导入员工", "group": "员工管理", "fields": [{"k": "body.config", "label": "导出的员工配置 JSON", "type": "json", "req": true}, {"k": "body.on_conflict", "label": "冲突处理", "type": "select", "def": "skip", "options": ["skip", "rename"]}, {"k": "body.as_name", "label": "导入后的名字"}, {"k": "body.confirm", "label": "确认导入", "type": "checkbox"}], "confirm": "确认导入该员工配置？"},
 {"id": "reorderBots", "label": "员工排序", "group": "员工管理", "fields": [{"k": "body.ids", "label": "员工 ID 顺序（逗号分隔）", "type": "list", "req": true}]},
 {"id": "getOrgTree", "label": "组织树", "group": "组织节点", "fields": [{"k": "viewAccount", "label": "视角账号（可选）"}]},
 {"id": "createOrgNode", "label": "新建组织节点", "group": "组织节点", "fields": [{"k": "body.name", "label": "节点名", "req": true}, {"k": "body.kind", "label": "节点类型", "def": "department"}, {"k": "body.parent_id", "label": "上级节点 ID（空=根）"}, {"k": "body.description", "label": "说明"}]},
 {"id": "getOrgNode", "label": "节点详情", "group": "组织节点", "fields": [{"k": "nodeId", "label": "节点 ID", "req": true}]},
 {"id": "patchOrgNode", "label": "改组织节点", "group": "组织节点", "fields": [{"k": "nodeId", "label": "节点 ID", "req": true}, {"k": "body.name", "label": "新名"}, {"k": "body.kind", "label": "新类型"}, {"k": "body.description", "label": "新说明"}]},
 {"id": "moveOrgNode", "label": "移动组织节点", "group": "组织节点", "fields": [{"k": "nodeId", "label": "节点 ID", "req": true}, {"k": "body.parent_id", "label": "新上级 ID（空=移到根）", "type": "nulltext"}]},
 {"id": "deleteOrgNode", "label": "删除组织节点", "group": "组织节点", "fields": [{"k": "nodeId", "label": "节点 ID", "req": true}, {"k": "cascade", "label": "级联删子树", "type": "checkbox"}], "confirm": "确认删除该组织节点？"},
 {"id": "setOrgLead", "label": "设置节点负责人", "group": "组织节点", "fields": [{"k": "nodeId", "label": "节点 ID", "req": true}, {"k": "body.subject_type", "label": "负责人类型", "type": "select", "def": "employee", "options": ["employee", "human"]}, {"k": "body.subject_id", "label": "账号"}, {"k": "body.subject_agent_id", "label": "员工 ID"}, {"k": "body.title", "label": "称谓"}]},
 {"id": "clearOrgLead", "label": "取消节点负责人", "group": "组织节点", "fields": [{"k": "nodeId", "label": "节点 ID", "req": true}, {"k": "clearReports", "label": "自动解绑下级汇报", "type": "checkbox"}], "confirm": "确认取消该节点负责人？"},
 {"id": "addOrgMember", "label": "成员挂到节点", "group": "组织节点", "fields": [{"k": "nodeId", "label": "节点 ID", "req": true}, {"k": "body.subject_type", "label": "成员类型", "type": "select", "def": "employee", "options": ["employee", "human"]}, {"k": "body.subject_id", "label": "账号"}, {"k": "body.subject_agent_id", "label": "员工 ID"}, {"k": "body.subject_label", "label": "显示名"}, {"k": "body.title", "label": "岗位称谓"}, {"k": "body.is_primary", "label": "主岗", "type": "checkbox"}, {"k": "body.is_lead", "label": "负责人", "type": "checkbox"}, {"k": "body.reports_to_assignment_id", "label": "汇报对象任职 ID"}]},
 {"id": "patchOrgAssignment", "label": "调整任职", "group": "组织节点", "fields": [{"k": "assignmentId", "label": "任职 ID", "req": true}, {"k": "body.title", "label": "岗位称谓"}, {"k": "body.is_primary", "label": "主岗", "type": "boolselect"}, {"k": "body.is_lead", "label": "负责人", "type": "boolselect"}, {"k": "body.reports_to_assignment_id", "label": "汇报对象任职 ID"}, {"k": "body.clear_reports_to", "label": "清除汇报对象", "type": "checkbox"}]},
 {"id": "deleteOrgAssignment", "label": "卸载成员", "group": "组织节点", "fields": [{"k": "assignmentId", "label": "任职 ID", "req": true}, {"k": "clearReports", "label": "自动解绑下级汇报", "type": "checkbox"}], "confirm": "确认卸载该成员？"},
 {"id": "orgImpact", "label": "组织调整影响预演", "group": "组织节点", "fields": [{"k": "body.action", "label": "动作", "type": "select", "req": true, "def": "delete_node", "options": ["delete_node", "move_node", "clear_lead", "remove_assignment"]}, {"k": "body.node_id", "label": "节点 ID"}, {"k": "body.assignment_id", "label": "任职 ID"}, {"k": "body.target_parent_id", "label": "目标上级 ID"}, {"k": "body.cascade", "label": "级联", "type": "checkbox"}, {"k": "body.clear_reports", "label": "解绑汇报", "type": "checkbox"}]},
 {"id": "listOrgVersions", "label": "组织历史版本", "group": "组织节点", "fields": [{"k": "limit", "label": "条数", "type": "number", "def": "50"}, {"k": "viewAccount", "label": "视角账号（可选）"}]},
 {"id": "getOrgVersion", "label": "查看历史版本", "group": "组织节点", "fields": [{"k": "versionId", "label": "版本 ID", "req": true}]},
 {"id": "rollbackOrgVersion", "label": "回滚组织版本", "group": "组织节点", "fields": [{"k": "versionId", "label": "版本 ID", "req": true}], "confirm": "确认回滚到该组织版本？当前结构将被重建为该版。"},
 {"id": "listOrgTemplates", "label": "组织模板列表", "group": "组织模板", "fields": [{"k": "includeHidden", "label": "含已隐藏", "type": "checkbox"}]},
 {"id": "createOrgTemplate", "label": "新建组织模板", "group": "组织模板", "fields": [{"k": "body.name", "label": "模板名", "req": true}, {"k": "body.description", "label": "说明"}, {"k": "body.industry", "label": "行业"}]},
 {"id": "getOrgTemplate", "label": "模板详情", "group": "组织模板", "fields": [{"k": "templateId", "label": "模板 ID", "req": true}]},
 {"id": "patchOrgTemplate", "label": "改组织模板", "group": "组织模板", "fields": [{"k": "templateId", "label": "模板 ID", "req": true}, {"k": "body.name", "label": "新名"}, {"k": "body.description", "label": "新说明"}, {"k": "body.industry", "label": "行业"}, {"k": "body.root", "label": "结构 JSON", "type": "json"}, {"k": "body.revision", "label": "修订号", "type": "number"}]},
 {"id": "copyOrgTemplate", "label": "复制组织模板", "group": "组织模板", "fields": [{"k": "templateId", "label": "模板 ID", "req": true}, {"k": "body.name", "label": "副本名"}]},
 {"id": "exportOrgTemplate", "label": "导出组织模板", "group": "组织模板", "fields": [{"k": "templateId", "label": "模板 ID", "req": true}]},
 {"id": "importOrgTemplate", "label": "导入组织模板", "group": "组织模板", "fields": [{"k": "body", "label": "模板 JSON", "type": "json", "req": true}, {"k": "name", "label": "导入后的名字"}]},
 {"id": "hideOrgTemplate", "label": "隐藏组织模板", "group": "组织模板", "fields": [{"k": "templateId", "label": "模板 ID", "req": true}]},
 {"id": "unhideOrgTemplate", "label": "取消隐藏模板", "group": "组织模板", "fields": [{"k": "templateId", "label": "模板 ID", "req": true}]},
 {"id": "deleteOrgTemplate", "label": "删除组织模板", "group": "组织模板", "fields": [{"k": "templateId", "label": "模板 ID", "req": true}], "confirm": "确认删除该组织模板？"},
 {"id": "previewOrgTemplate", "label": "预览应用模板", "group": "组织模板", "fields": [{"k": "templateId", "label": "模板 ID", "req": true}, {"k": "body.mode", "label": "应用方式", "type": "select", "req": true, "def": "subtree", "options": ["subtree", "merge", "replace"]}, {"k": "body.target_parent_id", "label": "目标上级 ID"}, {"k": "body.target_node_id", "label": "目标节点 ID"}, {"k": "body.selected_keys", "label": "选中节点 key（逗号分隔）", "type": "list"}, {"k": "body.resolutions", "label": "冲突处理 JSON", "type": "json"}]},
 {"id": "applyOrgTemplate", "label": "应用组织模板", "group": "组织模板", "fields": [{"k": "templateId", "label": "模板 ID", "req": true}, {"k": "body.mode", "label": "应用方式", "type": "select", "req": true, "def": "subtree", "options": ["subtree", "merge", "replace"]}, {"k": "body.target_parent_id", "label": "目标上级 ID"}, {"k": "body.target_node_id", "label": "目标节点 ID"}, {"k": "body.selected_keys", "label": "选中节点 key（逗号分隔）", "type": "list"}, {"k": "body.resolutions", "label": "冲突处理 JSON", "type": "json"}, {"k": "body.preview_token", "label": "预览令牌（先预览获取）", "req": true}], "confirm": "确认把该模板应用到组织结构？"},
 {"id": "listGroupChats", "label": "群聊列表", "group": "群聊与分组"},
 {"id": "createGroupChat", "label": "新建群聊", "group": "群聊与分组", "fields": [{"k": "body.name", "label": "群聊名", "req": true}, {"k": "body.member_bot_ids", "label": "成员员工 ID（逗号分隔）", "type": "list"}]},
 {"id": "getGroupChat", "label": "群聊详情", "group": "群聊与分组", "fields": [{"k": "chatId", "label": "群聊 ID", "req": true}]},
 {"id": "patchGroupChat", "label": "改群聊名", "group": "群聊与分组", "fields": [{"k": "chatId", "label": "群聊 ID", "req": true}, {"k": "body.name", "label": "新名", "req": true}]},
 {"id": "archiveGroupChat", "label": "归档群聊", "group": "群聊与分组", "fields": [{"k": "chatId", "label": "群聊 ID", "req": true}]},
 {"id": "restoreGroupChat", "label": "恢复群聊", "group": "群聊与分组", "fields": [{"k": "chatId", "label": "群聊 ID", "req": true}]},
 {"id": "leaveGroupChat", "label": "离开群聊", "group": "群聊与分组", "fields": [{"k": "chatId", "label": "群聊 ID", "req": true}]},
 {"id": "rejoinGroupChat", "label": "重新加入群聊", "group": "群聊与分组", "fields": [{"k": "chatId", "label": "群聊 ID", "req": true}]},
 {"id": "addGroupChatMember", "label": "群聊加成员", "group": "群聊与分组", "fields": [{"k": "chatId", "label": "群聊 ID", "req": true}, {"k": "body.bot_id", "label": "员工 ID", "req": true}]},
 {"id": "removeGroupChatMember", "label": "群聊移成员", "group": "群聊与分组", "fields": [{"k": "chatId", "label": "群聊 ID", "req": true}, {"k": "botId", "label": "员工 ID", "req": true}], "confirm": "确认把该员工移出群聊？"},
 {"id": "deleteGroupChat", "label": "解散群聊", "group": "群聊与分组", "fields": [{"k": "chatId", "label": "群聊 ID", "req": true}], "confirm": "确认解散该群聊？"},
 {"id": "listWorkbenchGroups", "label": "员工分组列表", "group": "群聊与分组"},
 {"id": "createWorkbenchGroup", "label": "新建员工分组", "group": "群聊与分组", "fields": [{"k": "body.name", "label": "分组名", "req": true}]},
 {"id": "patchWorkbenchGroup", "label": "改员工分组", "group": "群聊与分组", "fields": [{"k": "groupId", "label": "分组 ID", "req": true}, {"k": "body.name", "label": "新名"}, {"k": "body.folded", "label": "折叠", "type": "boolselect"}]},
 {"id": "reorderWorkbenchGroups", "label": "分组排序", "group": "群聊与分组", "fields": [{"k": "body.ids", "label": "分组 ID 顺序（逗号分隔）", "type": "list", "req": true}]},
 {"id": "deleteWorkbenchGroup", "label": "删除员工分组", "group": "群聊与分组", "fields": [{"k": "groupId", "label": "分组 ID", "req": true}], "confirm": "确认删除该员工分组？"},
 {"id": "getJarvisRoutines", "label": "贾维斯例行", "group": "群聊与分组"},
 {"id": "saveJarvisRoutines", "label": "保存贾维斯例行", "group": "群聊与分组", "fields": [{"k": "body.routines", "label": "例行（逗号分隔）", "type": "list"}]},
 {"id": "migrateWorkbenchSnapshot", "label": "导入工作台快照", "group": "群聊与分组", "fields": [{"k": "body", "label": "快照 JSON（bots/groups/group_chats）", "type": "json", "req": true}], "confirm": "确认导入工作台快照？将按快照写入员工、分组与群聊。"},
];

/* ---------- mount ---------- */
const roots = new Map<string, Root>();
function renderInto(id: string, node: React.ReactNode) {
  const el = document.getElementById(id);
  if (!el) return false;
  let root = roots.get(id);
  if (root && !el.firstChild) {
    try { root.unmount(); } catch { /* gone */ }
    roots.delete(id); root = undefined;
  }
  if (!root || (root as any)._jcEl !== el) {
    root = createRoot(el);
    (root as any)._jcEl = el;
    roots.set(id, root);
  }
  root.render(node);
  return true;
}

export interface OrgStageBridge {
  nav: NavBridge; org: OrgBridge; spaces: SpaceListBridge;
  company: CompanyBridge; vault: VaultBridge;
}

export function mountOrgStageIsland(bridge: OrgStageBridge) {
  return {
    renderNav(id: string, snap: NavSnapshot) {
      return renderInto(id, <NavView snap={snap} bridge={bridge.nav} />);
    },
    renderOrg(id: string, snap: OrgSnapshot) {
      return renderInto(id, <OrgView snap={snap} bridge={bridge.org} />);
    },
    renderSpaces(id: string, items: SpaceListItem[]) {
      return renderInto(id, <SpaceListView items={items} bridge={bridge.spaces} />);
    },
    renderSpacePage(id: string, cards: SpaceCard[] | null) {
      return renderInto(id, cards
        ? <SpacePageView cards={cards} bridge={bridge.spaces} /> : null);
    },
    renderCompany(id: string, snap: CompanySnapshot | null) {
      return renderInto(id, snap
        ? <CompanyView snap={snap} bridge={bridge.company} /> : null);
    },
    renderVault(id: string, snap: VaultSnapshot | null) {
      return renderInto(id, snap
        ? <VaultView snap={snap} bridge={bridge.vault} /> : null);
    },
  };
}
