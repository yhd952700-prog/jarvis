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
// Ownership/state badges + ownership picker: cards-island is the
// single rendering authority (batch4 semantic merge).
import { OwnBadge, OwnPick, StateBadge } from "./cards-island";
import { NavIcon } from "./icons";
import {
  buildOrgTree, chainOfCommand, layoutOrganization, routeReportingEdges,
  showJarvisRoot, ORG_GEOMETRY, type LayoutNode,
} from "./org-layout";

/* ---------- navigation (menu four items) ---------- */
export interface NavSnapshot { current: string }
export interface NavBridge { onShow(view: string): void }

const NAV: Array<{ view: string; label: string }> = [
  { view: "work", label: "工作" },
  { view: "org", label: "组织架构" },
  { view: "models", label: "连接模型" },
  { view: "settings", label: "设置" },
];

export function NavView({ snap, bridge }: { snap: NavSnapshot; bridge: NavBridge }) {
  return (<>
    {NAV.map((n) => (
      <button type="button" key={n.view} data-v={n.view}
        className={n.view === snap.current ? "on" : ""}
        onClick={() => bridge.onShow(n.view)}>
        <NavIcon view={n.view} />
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
    ? chain.map((c) => c.name).join(" ← ") : "JARVIS 总负责人";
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
        <span className="face">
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

function OrgStaticView({ snap, bridge }: { snap: OrgSnapshot; bridge: OrgBridge }) {
  const sensors = useJarvisDndSensors();
  const [activeId, setActiveId] = useState("");
  const root = showJarvisRoot(snap.employees, snap.jarvisId) ? (
    <div className="org-root" style={{ textAlign: "center", margin: "var(--sp-2) 0 var(--sp-4)" }}>
      <b>JARVIS 总负责人</b>
      <div style={{ color: "var(--ink3)", fontSize: "var(--fs-13)" }}>管理所有空间与员工</div>
    </div>
  ) : null;
  const formation = snap.formationText ? (
    <div className="next-steps" role="status">{snap.formationText}</div>
  ) : null;
  if (!snap.employees.length)
    return (<>{root}
      <div className="empty-state">
        <p>创建第一位员工后，组织图自动生成。</p>
        <button type="button" className="btn-p" onClick={() => bridge.onCreate()}>＋ 创建 Bot</button>
        <div className="next-steps">下一步：<b>1</b> 创建第一位员工 → <b>2</b> 在高级设置里定汇报对象 → <b>3</b> 组织图自动生成。</div>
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
    let base = window.location.pathname.replace(/\/index\.html$/, "/");
    if (!base.endsWith("/")) base += "/";
    const url = base + "assets/org-flow.js";
    orgFlowModule = import(/* @vite-ignore */ url) as Promise<OrgFlowModule>;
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
  if (!hasEmployees) return <OrgStaticView snap={snap} bridge={bridge} />;
  const root = showJarvisRoot(snap.employees, snap.jarvisId) ? (
    <div className="org-root" style={{ textAlign: "center", margin: "8px 0 16px" }}>
      <b>JARVIS 总负责人</b>
      <div style={{ color: "var(--ink3)", fontSize: 13 }}>管理所有空间与员工</div>
    </div>
  ) : null;
  return (<>{flowState === "ready" ? root : null}
    <div ref={hostRef} className="org-flow-host" data-org-flow={flowState}
      style={{ display: flowState === "ready" ? undefined : "none" }} />
    {flowState !== "ready" ? (<>
      {flowState === "failed" ? (
        <p className="sub" role="status">组织图交互层未加载，已显示静态组织图。</p>
      ) : null}
      <OrgStaticView snap={snap} bridge={bridge} />
    </>) : null}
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
              onKeyDown={(e) => { if (e.key === "Enter") bridge.onOpen(c.id); }}>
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
        <div className="empty-state"><h3>还没有空间</h3>
          <p>点左上角空间菜单里的「＋ 建空间」创建第一个。</p></div>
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
        <small>Bot 在工位活动，状态来自{snap.stageNote}；点 Bot 进它的独立聊天</small></div>
      {!snap.memberCount ? (
        <div className="ls-empty">这个空间还没有 Bot。创建员工时选这个空间，吉祥物会自动出现在舞台上。</div>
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

const muted: React.CSSProperties = { color: "var(--ink3)", fontSize: "var(--fs-13)" };

export function CompanyView({ snap, bridge }:
  { snap: CompanySnapshot; bridge: CompanyBridge }) {
  const [taskDraft, setTaskDraft] = useState("");
  const [msgDraft, setMsgDraft] = useState("");
  const addTask = () => { bridge.onAddTask(taskDraft); setTaskDraft(""); };
  const sendMsg = () => { bridge.onSendMsg(msgDraft); setMsgDraft(""); };
  return (
    <div className="sp-wrap">
      <button type="button" className="chip" onClick={() => bridge.onBack()}>‹ 返回</button>
      <h2 style={{ margin: "var(--sp-3) 0 var(--spx-2)" }}>▦ {snap.name}</h2>
      <p className="sub">空间 · Bot 在这里干活，部门分组、状态可见。
        {snap.live
          ? "成员归属与状态为真实后端数据；任务/动态/成果/空间聊天仍为本机数据。"
          : "本机数据。"}</p>
      <StageView snap={snap} bridge={bridge} />
      <div className="sp-grid">
        <div className="sp-card"><h3>部门与成员状态</h3>
          {snap.groups.map((g) => (
            <React.Fragment key={g.dept}>
              <div className="sp-dept">{g.dept}</div>
              {g.members.map((m) => (
                <button type="button" className="sp-member" key={m.id}
                  style={{ width: "100%", background: "none", border: 0,
                    cursor: "pointer", textAlign: "left", font: "inherit",
                    color: "inherit" }}
                  aria-label={`${m.name}，点开独立聊天`}
                  onClick={() => bridge.onPick(m.id)}>
                  <span className="face">
                    <img loading="lazy" decoding="async" src={m.avatarSrc} alt={m.avatarAlt} />
                  </span>
                  <span style={{ flex: 1 }}>{m.name}</span>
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
          )) : <p style={muted}>还没有任务，在下面派第一个活。</p>}
          <div className="sp-row">
            <input className="spTaskIn" placeholder="派个活，例如：调研竞品价格"
              value={taskDraft} onChange={(e) => setTaskDraft(e.target.value)} />
            <button type="button" className="btn-p" onClick={addTask}>派活</button>
          </div>
        </div>
        <div className="sp-card"><h3>协作动态</h3>
          {snap.acts.length ? snap.acts.map((a, i) => (
            <div className="sp-act" key={i}>{a.t} · {a.text}</div>
          )) : <p style={muted}>协作动态会出现在这里。</p>}
        </div>
        <div className="sp-card"><h3>成果区</h3>
          {snap.outputs.length ? snap.outputs.map((o, i) => (
            <div className="sp-act" key={i}>📄 {o}</div>
          )) : <p style={muted}>成果会沉淀在这里。</p>}
        </div>
      </div>
      <div className="sp-card" style={{ marginTop: "var(--sp-3)" }}><h3>空间聊天</h3>
        {snap.msgs.length ? snap.msgs.map((m, i) => (
          <div className={"sp-msg" + (m.me ? " me" : "")} key={i}>
            <b>{m.fromName}</b> <small style={{ color: "var(--ink3)" }}>{m.t}</small>
            <div className="bub">{m.text}</div>
          </div>
        )) : <p style={muted}>在空间里说话，成员 Bot 都看得见。</p>}
        <div className="sp-row">
          <input className="spMsgIn" placeholder="在空间里说点什么…"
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
  err: string; corruptCount: number; entries: VaultEntry[];
  importSpaces: Array<{ spaceId: string; name: string; current: boolean }>;
  importSel: string;
}
export interface VaultBridge {
  onCat(cat: string): void;
  onSearch(q: string): void;
  onAct(act: string, id: string): void;
  onImport(file: File): void;
}

const rowFlex: React.CSSProperties = {
  display: "flex", gap: "var(--sp-2)", flexWrap: "wrap", alignItems: "center", marginBottom: "var(--sp-3)" };

export function VaultView({ snap, bridge }:
  { snap: VaultSnapshot; bridge: VaultBridge }) {
  const [q, setQ] = useState(snap.q);
  useEffect(() => { setQ(snap.q); }, [snap.q]);
  return (<>
    <div style={rowFlex}>
      <span className="chip">{snap.live ? "真接后端" : "演示 · 不保存凭据"}</span>
      {snap.live ? (snap.locked ? (<>
        <span className="chip">已锁定</span>
        <button type="button" className="btn-p"
          onClick={() => bridge.onAct("unlock", "")}>解锁保险库</button></>
      ) : (<>
        <span className="chip">已解锁{snap.total == null ? "" : ` · 共 ${snap.total} 条`}</span>
        <button type="button" className="chip"
          onClick={() => bridge.onAct("lock", "")}>锁定</button></>
      )) : null}
      <button type="button" className="btn-p"
        onClick={() => bridge.onAct("add", "")}>＋ 添加条目</button>
    </div>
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
        style={{ minHeight: 44, border: "1px solid var(--line)",
          borderRadius: "var(--rd-12)", padding: "0 var(--sp-3)" }}
        onChange={(e) => { setQ(e.target.value); bridge.onSearch(e.target.value); }} />
    </div>
    {snap.err ? (
      <div className="card" role="alert"><b>保险库暂时不可用</b><p>{snap.err}</p>
        <button type="button" className="chip"
          onClick={() => bridge.onAct("retry", "")}>重试</button></div>
    ) : null}
    {snap.corruptCount ? (
      <div className="card" role="alert"><b>{snap.corruptCount} 条记录损坏</b>
        <p>已隔离显示，不影响其他条目；原始数据未删除。</p></div>
    ) : null}
    {snap.live && snap.locked ? (
      <div className="empty-state"><h3>保险库已锁定</h3><p>解锁后才能查看条目列表。</p></div>
    ) : !snap.entries.length ? (
      <div className="empty-state"><h3>还没有条目</h3>
        <p>添加第一条登录信息、支付卡、联系信息或环境密钥。</p></div>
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
                onClick={() => bridge.onAct("use", e.id)}>让员工使用</button>
              <button type="button" className="chip"
                onClick={() => bridge.onAct("del", e.id)}>删除</button>
            </div>
          </div>
        ))}
      </div>
    )}
  </>);
}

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
