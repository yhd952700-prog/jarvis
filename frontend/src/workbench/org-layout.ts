// Organization layout + hierarchy judgement: sole authority for the
// org chart (mcporg B, 2026-12-19). Layout and edge routing are the
// Paperclip org-chart algorithm ported as typed source (MIT,
// Copyright (c) 2025 Paperclip AI, upstream
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// ui/src/pages/org-chart/layout.ts: layoutOrganization /
// routeReportingEdges, logic line-for-line; the only adaptation is a
// generic `emp` back-reference so the island can render its snapshot
// fields, and equal card tiers chosen by the caller to keep the
// workbench morphology). Hierarchy judgement follows Paperclip
// server/src/services/agents.ts (orgForCompany grouping by reportsTo
// with missing managers promoted to root; getChainOfCommand visited
// set + 50-step cap), adapted to the flat employee table: unlike
// upstream, cycle members are promoted to roots instead of vanishing,
// so every employee appears exactly once. This module replaces the
// hand-transpiled copy that used to live in the ui2-clean host page;
// the host now only passes a structured employee snapshot.
// React Flow (@xyflow/react, MIT) renders this surface as a lazy
// chunk (org-flow-chunk.tsx, Hughes 2026-12-19 trigger-frontend
// slice A): layout and hierarchy judgement stay here as the sole
// authority, the chunk only renders/interacts, and the static
// div/SVG chart remains the loading/offline fallback. The chunk is
// dynamic-imported on org-surface open so first-screen weight is
// unchanged (measured in JOURNAL-trigger-fe-flow).

export interface ChartGeometry {
  leaderWidth: number; leaderHeight: number;
  managerWidth: number; managerHeight: number;
  memberWidth: number; memberHeight: number;
  gap: number; levelGap: number; padding: number; taskHeight: number;
  sparsePadding: number; fitZoomMax: number; sparseFitZoomMax: number;
}

export interface OrgEmployeeRef {
  id: string; name: string; role: string; status: string;
  parentAgentId: string;
}

export interface OrgTreeNode<T extends OrgEmployeeRef> {
  id: string; name: string; role: string; status: string;
  emp: T; reports: Array<OrgTreeNode<T>>;
}

export interface LayoutNode<T extends OrgEmployeeRef> {
  id: string; name: string; role: string; status: string; emp: T;
  x: number; y: number; width: number; height: number;
  depth: number; tier: 1 | 2 | 3; leader: boolean;
  children: Array<LayoutNode<T>>;
  offsetX?: number; offsetY?: number;
}

interface Block<T extends OrgEmployeeRef> {
  roots: Array<LayoutNode<T>>; width: number; height: number;
}

function shift<T extends OrgEmployeeRef>(node: LayoutNode<T>, x: number, y: number) {
  node.offsetX = (node.offsetX ?? 0) + x;
  node.offsetY = (node.offsetY ?? 0) + y;
}
function resolvePositions<T extends OrgEmployeeRef>(node: LayoutNode<T>, x = 0, y = 0) {
  x += node.offsetX ?? 0; y += node.offsetY ?? 0;
  node.x += x; node.y += y;
  node.children.forEach(child => resolvePositions(child, x, y));
  delete node.offsetX; delete node.offsetY;
}
function pack<T extends OrgEmployeeRef>(
  blocks: Array<Block<T>>, columns: number, gap: number): Block<T> {
  const rows: Array<Array<Block<T>>> = [];
  for (let i = 0; i < blocks.length; i += columns) rows.push(blocks.slice(i, i + columns));
  const width = Math.max(0, ...rows.map(row =>
    row.reduce((sum, b) => sum + b.width, 0) + (row.length - 1) * gap));
  let y = 0;
  const roots: Array<LayoutNode<T>> = [];
  for (const row of rows) {
    // Keep partial rows aligned so connector lanes stay between columns.
    let x = 0;
    for (const block of row) {
      block.roots.forEach(node => { shift(node, x, y); roots.push(node); });
      x += block.width + gap;
    }
    y += Math.max(...row.map(b => b.height)) + gap;
  }
  return { roots, width, height: Math.max(0, y - gap) };
}

/** Pack three fixed card tiers; keep source traversal and packing passes bounded. */
export function layoutOrganization<T extends OrgEmployeeRef>(
  roots: Array<OrgTreeNode<T>>,
  viewport: { width: number; height: number },
  g: ChartGeometry): Block<T> & { maxFitZoom: number } {
  let count = 0;
  const snapshot = (node: OrgTreeNode<T>): OrgTreeNode<T> => {
    count++;
    const { reports, ...fields } = node;
    return { ...fields, reports: reports.map(snapshot) };
  };
  const source = roots.map(snapshot);
  // Small organizations should feel centered and roomy, not like oversized posters.
  const density = Math.min(1, Math.max(0, (count - 4) / 8));
  const padding = g.sparsePadding + (g.padding - g.sparsePadding) * density;
  const maxFitZoom = g.sparseFitZoomMax + (g.fitZoomMax - g.sparseFitZoomMax) * density;
  if (!source.length) return { roots: [], width: 0, height: 0, maxFitZoom };
  const availableWidth = Math.max(1, viewport.width - g.padding);
  const availableHeight = Math.max(1, viewport.height - g.padding);
  const fitScale = (block: Block<T>) =>
    Math.min(availableWidth / block.width, availableHeight / block.height, maxFitZoom);
  const arrange = (columns: number): Block<T> => {
    const build = (node: OrgTreeNode<T>, depth: number): Block<T> => {
      const reports = node.reports;
      const leader = reports.length > 0;
      const tier = !leader ? 3 : depth === 0 ? 1 : 2;
      const width = tier === 1 ? g.leaderWidth : tier === 2 ? g.managerWidth : g.memberWidth;
      const height = tier === 1 ? g.leaderHeight : tier === 2 ? g.managerHeight : g.memberHeight;
      const childBlocks = reports.map(child => build(child, depth + 1));
      const teams = childBlocks.filter(block => block.roots[0].leader);
      const members = childBlocks.filter(block => !block.roots[0].leader);
      // A mixed leadership team keeps its individual contributors in a compact
      // side column, instead of placing them below the deepest reporting branch.
      const branches = teams.length && members.length
        ? [...teams, pack(members, 1, g.gap)]
        : childBlocks;
      const children = pack(branches, columns, g.gap);
      const blockWidth = Math.max(width, children.width);
      children.roots.forEach(child =>
        shift(child, (blockWidth - children.width) / 2, height + g.levelGap));
      return {
        roots: [{
          id: node.id, name: node.name, role: node.role, status: node.status,
          emp: node.emp, x: (blockWidth - width) / 2, y: 0, width, height,
          depth, tier, leader, children: children.roots,
        }],
        width: blockWidth,
        height: height + (children.roots.length ? g.levelGap + children.height : 0),
      };
    };
    const candidate = pack(source.map(root => build(root, 0)), columns, g.levelGap);
    return { ...candidate, width: candidate.width + padding * 2, height: candidate.height + padding * 2 };
  };
  let best = arrange(1);
  let bestScore = -Infinity;
  for (let columns = 1; columns <= 6; columns++) {
    const candidate = columns === 1 ? best : arrange(columns);
    const scale = fitScale(candidate);
    const coverage = candidate.width * candidate.height * scale * scale /
      Math.max(1, viewport.width * viewport.height);
    const score = scale * (0.8 + coverage * 0.2);
    if (score > bestScore) {
      best = candidate; bestScore = score;
    }
  }
  best.roots.forEach(root => { shift(root, padding, padding); resolvePositions(root); });
  return { ...best, maxFitZoom };
}

export interface ReportingRoute<T extends OrgEmployeeRef> {
  parent: LayoutNode<T>;
  child: LayoutNode<T>;
  points: Array<{ x: number; y: number }>;
  path: string;
}

/** Give every relationship a separate port, horizontal track, and column lane. */
export function routeReportingEdges<T extends OrgEmployeeRef>(
  roots: Array<LayoutNode<T>>, gap: number): Array<ReportingRoute<T>> {
  const routes: Array<ReportingRoute<T>> = [];
  const visit = (parent: LayoutNode<T>) => {
    if (!parent.children.length) return;
    const columns = new Map<number, Array<LayoutNode<T>>>();
    for (const child of parent.children) {
      const column = columns.get(child.x) ?? [];
      column.push(child);
      columns.set(child.x, column);
    }
    const lanes: Array<{ child: LayoutNode<T>; x: number; port: number }> = [];
    for (const column of columns.values()) {
      column.sort((a, b) => a.y - b.y);
      column.forEach((child, row) => lanes.push({
        child, x: child.x - gap * (row + 1) / (column.length + 1), port: 0,
      }));
    }
    lanes.sort((a, b) => a.x - b.x);
    lanes.forEach((lane, index) => {
      lane.port = parent.x + gap / 2 + (parent.width - gap) * (index + 1) / (lanes.length + 1);
    });
    const left = lanes.filter(lane => lane.x < lane.port);
    const right = lanes.filter(lane => lane.x >= lane.port).reverse();
    const tracks = [...left, ...right];
    const bottom = parent.y + parent.height;
    const firstRow = Math.min(...parent.children.map(child => child.y));
    tracks.forEach((lane, index) => {
      const trackY = bottom + (firstRow - bottom) * (index + 1) / (tracks.length + 1);
      const endY = lane.child.y + lane.child.height / 2;
      const points = [
        { x: lane.port, y: bottom }, { x: lane.port, y: trackY },
        { x: lane.x, y: trackY }, { x: lane.x, y: endY }, { x: lane.child.x, y: endY },
      ];
      routes.push({
        parent, child: lane.child, points,
        path: points.map((point, i) => `${i ? "L" : "M"} ${point.x} ${point.y}`).join(" "),
      });
    });
    parent.children.forEach(visit);
  };
  roots.forEach(visit);
  return routes;
}

/* ---------- hierarchy judgement (Paperclip agents.ts semantics) ---------- */

/** Structural root: reports to JARVIS, to nobody, or to a missing/self
 *  parent (Paperclip orgForCompany promotes missing managers to root). */
export function isOrgRoot<T extends OrgEmployeeRef>(
  employee: T, byId: Map<string, T>, jarvisId: string): boolean {
  const parentId = employee.parentAgentId;
  return !parentId || parentId === jarvisId || parentId === employee.id ||
    !byId.has(parentId);
}

/** Flat employee table -> reporting tree. Every employee appears
 *  exactly once: orphans and cycle members are promoted to roots and
 *  the back edge is cut (upstream drops cycle members; the backend
 *  already rejects cycles on write, this guards legacy/imported rows). */
export function buildOrgTree<T extends OrgEmployeeRef>(
  employees: T[], jarvisId: string): Array<OrgTreeNode<T>> {
  const byId = new Map(employees.map(e => [e.id, e]));
  const nodes = new Map(employees.map(e => [e.id, {
    id: e.id, name: e.name, role: e.role, status: e.status, emp: e,
    reports: [] as Array<OrgTreeNode<T>>,
  }]));
  const roots: Array<OrgTreeNode<T>> = [];
  for (const e of employees) {
    const node = nodes.get(e.id)!;
    if (isOrgRoot(e, byId, jarvisId)) roots.push(node);
    else nodes.get(e.parentAgentId)!.reports.push(node);
  }
  const seen = new Set<string>();
  const materialize = (node: OrgTreeNode<T>): OrgTreeNode<T> | null => {
    if (seen.has(node.id)) return null;
    seen.add(node.id);
    return { ...node, reports: node.reports.map(materialize).filter(
      (n): n is OrgTreeNode<T> => n !== null) };
  };
  const tree = roots.map(materialize).filter(
    (n): n is OrgTreeNode<T> => n !== null);
  for (const e of employees) {
    if (!seen.has(e.id)) {
      const n = materialize(nodes.get(e.id)!);
      if (n) tree.push(n);
    }
  }
  return tree;
}

/** Ancestors nearest-first (Paperclip getChainOfCommand: visited set
 *  plus a 50-step cap; stops at JARVIS, a missing row, or a cycle). */
export function chainOfCommand<T extends OrgEmployeeRef>(
  employees: T[], employeeId: string, jarvisId: string): T[] {
  const byId = new Map(employees.map(e => [e.id, e]));
  const chain: T[] = [];
  const visited = new Set<string>([employeeId]);
  let currentId = byId.get(employeeId)?.parentAgentId ?? "";
  while (currentId && currentId !== jarvisId &&
         !visited.has(currentId) && chain.length < 50) {
    visited.add(currentId);
    const mgr = byId.get(currentId);
    if (!mgr) break;
    chain.push(mgr);
    currentId = mgr.parentAgentId;
  }
  return chain;
}

/** The JARVIS chief header is hidden only when a structural root
 *  already carries the chief role; a member whose role merely
 *  mentions the title no longer suppresses the header. */
export function showJarvisRoot<T extends OrgEmployeeRef>(
  employees: T[], jarvisId: string): boolean {
  const byId = new Map(employees.map(e => [e.id, e]));
  return !employees.some(e =>
    isOrgRoot(e, byId, jarvisId) && /总负责人/.test(e.role || ""));
}

/** Workbench card geometry: equal tiers keep the protected morphology
 *  (same values the host used before this module became the authority). */
export const ORG_GEOMETRY: ChartGeometry = {
  leaderWidth: 250, leaderHeight: 88, managerWidth: 250, managerHeight: 88,
  memberWidth: 250, memberHeight: 88, gap: 32, levelGap: 44, padding: 40,
  taskHeight: 0, sparsePadding: 48, fitZoomMax: 1, sparseFitZoomMax: 1,
};
