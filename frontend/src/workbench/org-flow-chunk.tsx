// React Flow (@xyflow/react, MIT, Copyright (c) 2019-2025 webkid GmbH)
// lazy chunk: organization / workflow graph rendering + interaction
// layer only. Hierarchy judgement and layout stay in ./org-layout
// (sole authority); employee data comes from the existing org
// snapshot / adapter single channel via props, never fetched here.
// Built as a standalone ES chunk (own React copy) into
// ui2-clean/assets/org-flow.js and dynamic-imported by the islands
// shell only when the org surface opens, so the first-screen IIFE
// bundle carries none of this weight.
import React from "react";
import { createRoot, type Root } from "react-dom/client";
import {
  ReactFlow, Background, Controls, Handle, Position,
  type Edge, type Node, type NodeProps,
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
/** Generic graph props for workflow definitions (same mount, no new
 *  surface invented here; caller owns the backend data). */
export interface GraphFlowProps {
  nodes: Array<{ id: string; label: string; sub?: string; x: number; y: number }>;
  edges: Array<{ id: string; source: string; target: string; label?: string }>;
  availWidth: number;
}
export type FlowProps = OrgFlowProps | GraphFlowProps;
export interface FlowBridge { onPick(id: string): void }

const OVERRIDES = `
.jarvis-org-flow{position:relative;width:100%}
.jarvis-org-flow .react-flow{background:transparent}
.jarvis-org-flow .react-flow__edge-path{stroke:var(--border-strong);stroke-width:2}
.jarvis-org-flow .react-flow__node{font:inherit}
.jarvis-org-flow .react-flow__controls{box-shadow:var(--shadow-card)}
.jarvis-org-flow .react-flow__controls-button{background:var(--raised);color:var(--ink);border-bottom:1px solid var(--line);fill:var(--ink)}
.jarvis-org-flow .react-flow__attribution{background:transparent;color:var(--ink3);font-size:10px}
.jarvis-org-flow .react-flow__handle{opacity:0;pointer-events:none}
.jarvis-org-flow .node{cursor:pointer}
.jarvis-org-flow .flow-generic{width:220px;min-height:64px}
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
        <span className="face">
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

interface GenericNodeData extends Record<string, unknown> {
  label: string; sub?: string; onPick: (id: string) => void; nodeId: string;
}
function GenericNode({ data }: NodeProps<Node<GenericNodeData>>) {
  return (
    <div className="org-node" style={{ position: "relative" }}>
      <Handle type="target" position={Position.Top} />
      <button type="button" className="node flow-generic"
        onClick={() => data.onPick(data.nodeId)} aria-label={data.label}>
        <span><b>{data.label}</b>{data.sub ? <span>{data.sub}</span> : null}</span>
      </button>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

const nodeTypes = { org: OrgNode, generic: GenericNode };

function FlowView({ props, bridge }: { props: FlowProps; bridge: FlowBridge }) {
  let nodes: Node[] = [];
  let edges: Edge[] = [];
  let height = 420;
  if ("employees" in props) {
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
        data: {
          emp: n.emp, onPick: bridge.onPick,
          boss: chain.length ? chain.map((c) => c.name).join(" ← ")
            : "JARVIS 总负责人",
        } satisfies OrgNodeData,
      };
    });
    edges = flat.flatMap((n) => n.children.map((c) => ({
      id: `${n.id}->${c.id}`, source: n.id, target: c.id, type: "step",
    })));
    const scale = Math.min(1, props.availWidth / Math.max(1, layout.width));
    height = Math.round(Math.min(720, Math.max(300, layout.height * scale)));
  } else {
    nodes = props.nodes.map((n) => ({
      id: n.id, type: "generic", position: { x: n.x, y: n.y },
      data: { label: n.label, sub: n.sub, nodeId: n.id,
        onPick: bridge.onPick } satisfies GenericNodeData,
    }));
    edges = props.edges.map((e) => ({ ...e, type: "step" }));
    const maxY = Math.max(0, ...props.nodes.map((n) => n.y));
    height = Math.round(Math.min(720, Math.max(300, maxY + 140)));
  }
  return (
    <div className="jarvis-org-flow" data-org-flow="ready" style={{ height }}>
      <ReactFlow
        nodes={nodes} edges={edges} nodeTypes={nodeTypes}
        fitView fitViewOptions={{ padding: 0.08, maxZoom: 1 }}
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
