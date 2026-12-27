// React Flow (@xyflow/react, MIT, Copyright (c) 2019-2025 webkid GmbH)
// lazy chunk: organization / workflow graph rendering + interaction
// layer only. Hierarchy judgement and layout stay in ./org-layout
// (sole authority); employee data comes from the existing org
// snapshot / adapter single channel via props, never fetched here.
// Built as a standalone ES chunk (own React copy) into
// ui2-clean/assets/org-flow.js and dynamic-imported by the islands
// shell only when the org surface opens, so the first-screen IIFE
// bundle carries none of this weight.
import React, { useCallback, useRef, useState } from "react";
import { createRoot, type Root } from "react-dom/client";
import {
  ReactFlow, Background, Controls, Handle, Position,
  addEdge, applyEdgeChanges, applyNodeChanges,
  type Connection, type Edge, type EdgeChange, type Node,
  type NodeChange, type NodeProps,
} from "@xyflow/react";
import flowCss from "@xyflow/react/dist/style.css?inline";
import {
  buildOrgTree, chainOfCommand, layoutOrganization, ORG_GEOMETRY,
  type LayoutNode,
} from "./org-layout";

export interface FlowEmployee {
  id: string; name: string; role: string; dept: string; paused: boolean;
  parentAgentId: string;
  avatarSrc: string; avatarAlt: string;
  status: string; statusLabel: string; statusColor: string; statusTitle: string;
}
export interface OrgFlowProps {
  employees: FlowEmployee[]; availWidth: number; jarvisId: string;
}
export type FlowProps = OrgFlowProps;
export interface FlowBridge { onPick(id: string): void }

/* ---------- workflow graph editor (global29 shard C) ---------- */
// Backend workflow definition is the sole truth: nodes/edges arrive
// from GET /v1/workflow/definitions via the island bridge, edits
// here are presentation drafts only, and saving goes back through
// the island -> adapter -> PUT with expected_version (409 on a
// stale draft, surfaced honestly by the island, never fake-saved).
export interface WorkflowGraphNode {
  id: string; type: string; name: string;
  config?: Record<string, unknown>;
  position?: { x: number; y: number };
}
export interface WorkflowGraphEdge {
  id?: string; from: string; to: string;
  condition?: Record<string, unknown> | null;
}
export interface WorkflowGraph {
  nodes: WorkflowGraphNode[]; edges: WorkflowGraphEdge[];
}
export interface WorkflowEditorProps {
  graphKey: string;
  graph: WorkflowGraph;
  nodeTypes: Array<{ type: string; label: string }>;
  availWidth: number;
}
export interface WorkflowEditorBridge {
  onChange(graph: WorkflowGraph): void;
}

/* Licence 登记：@xyflow/react 为 MIT；其免费版要求 attribution
   署名保留可见（proOptions.hideAttribution:false，两处渲染点
   均如此）。此处只弱化样式（小字/ink3/透明底/无边框），绝不
   display:none 或删除署名。缩放键暖色圆角+阴影与定版一致。 */
const OVERRIDES = `
.jarvis-org-flow{position:relative;width:100%}
.jarvis-org-flow .react-flow{background:transparent}
.jarvis-org-flow .react-flow__edge-path{stroke:var(--border-strong);stroke-width:2}
.jarvis-org-flow .react-flow__node{font:inherit}
.jarvis-org-flow .react-flow__controls{box-shadow:var(--shadow-card);border:1px solid var(--line);border-radius:var(--rd-12);overflow:hidden;background:var(--panel)}
.jarvis-org-flow .react-flow__controls-button{background:var(--panel);color:var(--ink2);border-bottom:1px solid var(--line);fill:var(--ink2);width:44px;height:44px}
.jarvis-org-flow .react-flow__controls-button:hover{background:var(--surface-hover);color:var(--ink);fill:var(--ink)}
.jarvis-org-flow .react-flow__controls-button:last-child{border-bottom:none}
.jarvis-org-flow .react-flow__attribution{background:transparent;color:var(--ink3);font-size:10px;padding:2px 6px;border:none}
.jarvis-org-flow .react-flow__attribution a{color:var(--ink3)}
.jarvis-org-flow .react-flow__handle{opacity:0;pointer-events:none}
.jarvis-org-flow .node{cursor:pointer}
.jarvis-org-flow .wf-node{width:200px;min-height:56px;text-align:left}
.jarvis-org-flow .wf-editor .react-flow__handle{opacity:1;pointer-events:all;width:10px;height:10px;background:var(--raised);border:2px solid var(--border-strong)}
.jarvis-org-flow .react-flow__node.selected .wf-node{outline:2px solid var(--amber,var(--border-strong));outline-offset:2px}
.jarvis-org-flow .react-flow__edge.selected .react-flow__edge-path{stroke:var(--amber,var(--ink));stroke-width:3}
`;

function ensureCss() {
  if (document.getElementById("jarvis-org-flow-css")) return;
  const style = document.createElement("style");
  style.id = "jarvis-org-flow-css";
  style.textContent = flowCss + OVERRIDES;
  document.head.appendChild(style);
}

interface OrgNodeData extends Record<string, unknown> {
  emp: FlowEmployee; boss: string; onPick: (id: string) => void;
}
function OrgNode({ data }: NodeProps<Node<OrgNodeData>>) {
  const e = data.emp;
  return (
    <div className="org-node" style={{ position: "relative", width: 250, height: 88 }}>
      <Handle type="target" position={Position.Top} />
      <button type="button" className="node" onClick={() => data.onPick(e.id)}
        aria-label={`${e.name}，${e.role}，上级：${data.boss}，点开独立聊天`}>
        <span className={"face av-anim-" + e.status}>
          <img loading="lazy" decoding="async" src={e.avatarSrc} alt={e.avatarAlt} />
        </span>
        <span>
          <b>{e.name}{e.paused ? "（已暂停）" : ""}</b>
          <span>{e.role} · {e.dept}</span>
          <span className={"state-badge state-badge-" + e.status}
            data-state={e.status} style={{ color: e.statusColor }}
            title={e.statusTitle}>{e.statusLabel}</span>
        </span>
      </button>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

interface WorkflowNodeData extends Record<string, unknown> {
  label: string; sub: string;
}
function WorkflowNode({ data }: NodeProps<Node<WorkflowNodeData>>) {
  return (
    <div className="org-node" style={{ position: "relative" }}>
      <Handle type="target" position={Position.Top} />
      <div className="node wf-node" aria-label={data.label}>
        <span><b>{data.label}</b><span>{data.sub}</span></span>
      </div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

const nodeTypes = { org: OrgNode, workflow: WorkflowNode };

function FlowView({ props, bridge }: { props: FlowProps; bridge: FlowBridge }) {
  let nodes: Node[] = [];
  let edges: Edge[] = [];
  let height = 420;
  {
    const tree = buildOrgTree(props.employees, props.jarvisId);
    const layout = layoutOrganization(
      tree, { width: props.availWidth, height: 720 }, ORG_GEOMETRY);
    const flat: Array<LayoutNode<FlowEmployee>> = [];
    (function walk(ns: Array<LayoutNode<FlowEmployee>>) {
      for (const n of ns) { flat.push(n); walk(n.children); }
    })(layout.roots);
    nodes = flat.map((n) => {
      const chain = chainOfCommand(props.employees, n.id, props.jarvisId);
      return {
        id: n.id, type: "org", position: { x: n.x, y: n.y },
        // 预告卡尺寸，fitView 首帧即按真边界居中（CEO 不偏右）。
        initialWidth: 250, initialHeight: 88,
        data: {
          emp: n.emp, onPick: bridge.onPick,
          boss: chain.length
            ? chain.map((c) => c.name).join(" ← ") + " ← Hughes"
            : "Hughes",
        } satisfies OrgNodeData,
      };
    });
    edges = flat.flatMap((n) => n.children.map((c) => ({
      id: `${n.id}->${c.id}`, source: n.id, target: c.id, type: "step",
    })));
    const scale = Math.min(1, props.availWidth / Math.max(1, layout.width));
    // 画布高度按内容收拢：去掉 300px 下限撑出的大空白（单 CEO
    // 内容高 184px），只留 16px 呼吸边；上限 720 防多层级过高。
    height = Math.round(Math.min(720, layout.height * scale + 16));
  }
  return (
    <div className="jarvis-org-flow" data-org-flow="ready" style={{ height }}>
      <ReactFlow
        nodes={nodes} edges={edges} nodeTypes={nodeTypes}
        fitView fitViewOptions={{ padding: 0.04, maxZoom: 1 }}
        minZoom={0.2} maxZoom={1.5}
        nodesDraggable={false} nodesConnectable={false}
        elementsSelectable={false}
        panOnDrag zoomOnScroll={false} zoomOnPinch
        panOnScroll={false} preventScrolling={false}
        onNodeClick={(_, node) => bridge.onPick(node.id)}
        proOptions={{ hideAttribution: false }}
      >
        <Background gap={24} color="var(--line)" />
        <Controls showZoom showFitView showInteractive={false} />
      </ReactFlow>
    </div>
  );
}

/* Workflow editor view: drag nodes, drag handle-to-handle to
 * connect, select + delete button (or Delete key) removes the
 * selected node/edge, toolbar adds a node of a backend node type
 * and renames the selected node. The start node cannot be deleted
 * here (backend requires exactly one); every other judgement
 * (DAG, branch rules) stays with the backend TS core on save. */
function WorkflowEditorView({ props, bridge }: {
  props: WorkflowEditorProps; bridge: WorkflowEditorBridge;
}) {
  const labelOf = useCallback((type: string) =>
    props.nodeTypes.find((t) => t.type === type)?.label || type,
  [props.nodeTypes]);
  const toFlowNodes = useCallback((graph: WorkflowGraph): Node[] =>
    graph.nodes.map((n, i) => ({
      id: n.id, type: "workflow",
      position: n.position || { x: 80 + (i % 4) * 220, y: 60 + Math.floor(i / 4) * 140 },
      data: {
        label: n.name || labelOf(n.type), sub: labelOf(n.type),
        wfType: n.type, wfName: n.name || labelOf(n.type),
        wfConfig: n.config || {},
      } satisfies WorkflowNodeData & Record<string, unknown>,
    })), [labelOf]);
  const toFlowEdges = useCallback((graph: WorkflowGraph): Edge[] =>
    graph.edges.map((e, i) => ({
      id: e.id || `e${i + 1}`, source: e.from, target: e.to, type: "step",
      data: { condition: e.condition ?? null },
    })), []);
  const [nodes, setNodes] = useState<Node[]>(() => toFlowNodes(props.graph));
  const [edges, setEdges] = useState<Edge[]>(() => toFlowEdges(props.graph));
  const [addType, setAddType] = useState("task");
  const counter = useRef(0);
  const report = useCallback((ns: Node[], es: Edge[]) => {
    bridge.onChange({
      nodes: ns.map((n) => ({
        id: n.id,
        type: String(n.data.wfType || "task"),
        name: String(n.data.wfName || n.data.label || ""),
        config: (n.data.wfConfig as Record<string, unknown>) || {},
        position: { x: Math.round(n.position.x), y: Math.round(n.position.y) },
      })),
      edges: es.map((e) => ({
        id: e.id, from: e.source, to: e.target,
        condition: (e.data?.condition as Record<string, unknown> | null) ?? null,
      })),
    });
  }, [bridge]);
  const selected = nodes.find((n) => n.selected);
  const selectedEdge = edges.find((e) => e.selected);
  function onNodesChange(changes: NodeChange[]) {
    setNodes((prev) => {
      const next = applyNodeChanges(changes, prev);
      if (changes.some((c) => c.type === "position" && !c.dragging
          || c.type === "remove")) {
        const kept = new Set(next.map((n) => n.id));
        setEdges((prevEdges) => {
          const nextEdges = prevEdges.filter(
            (e) => kept.has(e.source) && kept.has(e.target));
          report(next, nextEdges);
          return nextEdges;
        });
      }
      return next;
    });
  }
  function onEdgesChange(changes: EdgeChange[]) {
    setEdges((prev) => {
      const next = applyEdgeChanges(changes, prev);
      if (changes.some((c) => c.type === "remove")) report(nodes, next);
      return next;
    });
  }
  function onConnect(connection: Connection) {
    if (!connection.source || !connection.target
        || connection.source === connection.target) return;
    if (edges.some((e) => e.source === connection.source
        && e.target === connection.target)) return;
    counter.current += 1;
    const next = addEdge({
      ...connection, type: "step",
      id: `e-${connection.source}-${connection.target}-${counter.current}`,
      data: { condition: null },
    }, edges);
    setEdges(next);
    report(nodes, next);
  }
  function addNode() {
    counter.current += 1;
    const id = `${addType}-${Date.now().toString(36)}-${counter.current}`;
    const next = [...nodes, {
      id, type: "workflow",
      position: { x: 120 + (nodes.length % 4) * 60, y: 120 + nodes.length * 24 },
      data: {
        label: labelOf(addType), sub: labelOf(addType),
        wfType: addType, wfName: labelOf(addType), wfConfig: {},
      },
    } as Node];
    setNodes(next);
    report(next, edges);
  }
  function deleteSelected() {
    if (selected && selected.data.wfType !== "start") {
      const next = nodes.filter((n) => n.id !== selected.id);
      const nextEdges = edges.filter(
        (e) => e.source !== selected.id && e.target !== selected.id);
      setNodes(next); setEdges(nextEdges); report(next, nextEdges);
    } else if (selectedEdge) {
      const nextEdges = edges.filter((e) => e.id !== selectedEdge.id);
      setEdges(nextEdges); report(nodes, nextEdges);
    }
  }
  function renameSelected(name: string) {
    if (!selected) return;
    const next = nodes.map((n) => n.id === selected.id ? {
      ...n, data: { ...n.data, label: name, wfName: name },
    } : n);
    setNodes(next);
    report(next, edges);
  }
  const height = Math.round(Math.min(560, Math.max(320, props.availWidth * 0.62)));
  return (
    <div>
      <div className="work-form" role="group" aria-label="流程图编辑工具"
        style={{ flexWrap: "wrap" }}>
        <select aria-label="要添加的节点类型" value={addType}
          onChange={(e) => setAddType(e.target.value)}>
          {props.nodeTypes.filter((t) => t.type !== "start").map((t) => (
            <option key={t.type} value={t.type}>{t.label}</option>
          ))}
        </select>
        <button type="button" className="chip" onClick={addNode}>＋ 添加节点</button>
        <input aria-label="选中节点名称" placeholder="选中节点后改名"
          value={selected ? String(selected.data.wfName || "") : ""}
          disabled={!selected}
          onChange={(e) => renameSelected(e.target.value)} />
        <button type="button" className="chip" onClick={deleteSelected}
          disabled={!selectedEdge
            && (!selected || selected.data.wfType === "start")}>
          删除选中
        </button>
        <span className="sub">拖节点排版 · 从节点下方圆点拖到另一节点连线 · 点选后可删除</span>
      </div>
      <div className="jarvis-org-flow wf-editor" data-workflow-editor="ready"
        style={{ height }}>
        <ReactFlow
          nodes={nodes} edges={edges} nodeTypes={nodeTypes}
          fitView fitViewOptions={{ padding: 0.08, maxZoom: 1, minZoom: 0.55 }}
          minZoom={0.2} maxZoom={1.5}
          nodesDraggable nodesConnectable elementsSelectable
          deleteKeyCode={["Backspace", "Delete"]}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onBeforeDelete={async ({ nodes: deleting }) =>
            !deleting.some((n) => n.data.wfType === "start")}
          panOnDrag zoomOnScroll={false} zoomOnPinch
          panOnScroll={false} preventScrolling={false}
          proOptions={{ hideAttribution: false }}
        >
          <Background gap={24} color="var(--line)" />
          <Controls showZoom showFitView showInteractive={false} />
        </ReactFlow>
      </div>
    </div>
  );
}

export interface WorkflowEditorHandle {
  update(props: WorkflowEditorProps): void;
  unmount(): void;
}

/** mountWorkflow(el, props, bridge): same lazy chunk as the org
 *  chart; graphKey change (definition/version switch) remounts the
 *  editor from backend truth, discarding the local draft. */
export function mountWorkflow(
  el: HTMLElement, props: WorkflowEditorProps,
  bridge: WorkflowEditorBridge): WorkflowEditorHandle {
  ensureCss();
  const root: Root = createRoot(el);
  const render = (p: WorkflowEditorProps) => root.render(
    <WorkflowEditorView key={p.graphKey} props={p} bridge={bridge} />);
  render(props);
  return { update: render, unmount() { root.unmount(); } };
}

export interface FlowHandle {
  update(props: FlowProps): void;
  unmount(): void;
}

/** mount(el, props, bridge): the lazy-chunk contract shared by the
 *  trigger-frontend slices. Returns update/unmount; the host shell
 *  owns data and navigation, this chunk owns only graph rendering. */
export function mount(
  el: HTMLElement, props: FlowProps, bridge: FlowBridge): FlowHandle {
  ensureCss();
  const root: Root = createRoot(el);
  const render = (p: FlowProps) =>
    root.render(<FlowView props={p} bridge={bridge} />);
  render(props);
  return {
    update: render,
    unmount() { root.unmount(); },
  };
}
export default mount;
