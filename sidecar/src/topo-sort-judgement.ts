// Topo sort judgement core: the deterministic
// verdicts behind src/common/topo_sort.py --
// node shape gate (non-empty str), duplicate-node
// dependency-conflict gate, external-predecessor
// filtering with dedupe, topological order,
// cycle detection with the reported cycle, and
// the best-effort order (acyclic prefix first,
// cycle members and their transitive dependents
// last in input order). The former Python
// judgement (graphlib delegation plus the shape
// shell) is deleted; this core is the ONE
// authority. It stores nothing and reads
// nothing -- Python keeps the probes staged in
// the legacy order (nodes, per-occurrence deps,
// order) and extracts typed facts only: probe
// outcomes and node indices. Node names (task /
// pipeline ids) never cross IPC; error text is
// rendered locally. A core outage fails closed:
// no verdict is fabricated either way. Cold path
// only: goal task-graph planning and pipeline
// construction, never a request loop.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no enterprise/
// ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own topo
// contract, moved here verbatim, including the
// exact ordering semantics of CPython graphlib
// TopologicalSorter.static_order (node-info
// insertion order via add(node, *predecessors),
// ready batches in insertion order, successors
// released in batch order) and its cycle report
// (DFS over successors, first node repeated at
// the end). Quirks preserved: duplicate nodes
// with consistent dependencies converge,
// conflicting duplicates refuse; predecessors
// outside the node set are ignored; a self-loop
// is a cycle; best-effort repeatedly blocks the
// reported cycle plus transitive dependents and
// appends them in input order; probe errors
// captured by the adapter raise only where
// legacy raised them, in legacy order.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: the public Python API carries no
// Space, so calls travel under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class TopoSortCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "TopoSortCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new TopoSortCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(params: Record<string, unknown>): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail("bad_facts", "topo sort error_source is not a string");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function intList(value: unknown, key: string): number[] {
  if (!Array.isArray(value)) {
    return fail("bad_facts", `topo sort fact ${key} is not a list`);
  }
  const out: number[] = [];
  for (const item of value) {
    if (typeof item !== "number" || !Number.isInteger(item)) {
      return fail("bad_facts", `topo sort fact ${key} holds a non-integer`);
    }
    out.push(item);
  }
  return out;
}

// Graph facts: [[nodeIndex, [predecessorIndex...]], ...]
// in first-occurrence (graph insertion) order.
function graphFacts(value: unknown): Array<[number, number[]]> {
  if (!Array.isArray(value)) {
    return fail("bad_facts", "topo sort graph fact is not a list");
  }
  const graph: Array<[number, number[]]> = [];
  for (const entry of value) {
    if (!Array.isArray(entry) || entry.length !== 2) {
      return fail("bad_facts", "topo sort graph entry is not a pair");
    }
    const node = entry[0];
    if (typeof node !== "number" || !Number.isInteger(node) || node < 0) {
      return fail("bad_facts", "topo sort graph node is not an index");
    }
    graph.push([node, intList(entry[1], "graph_deps")]);
  }
  return graph;
}

function nodesPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const nodes = params.nodes;
  if (!Array.isArray(nodes)) {
    return fail("bad_facts", "topo sort nodes fact is not a list");
  }
  for (let index = 0; index < nodes.length; index += 1) {
    const fact = asObj(nodes[index]);
    if (fact.error === true) {
      return raiseVerdict(`node_probe:${index}`);
    }
    if (fact.is_str !== true || fact.nonempty !== true) {
      return { action: "shape_error", index };
    }
  }
  return { action: "proceed" };
}

function indexPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  return { action: "proceed" };
}

function depsPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const occurrence = params.occurrence;
  if (
    typeof occurrence !== "number" ||
    !Number.isInteger(occurrence) ||
    occurrence < 0
  ) {
    return fail("bad_facts", "topo sort occurrence is not an index");
  }
  const depIndices = intList(params.dep_indices, "dep_indices");
  const deps: number[] = [];
  for (const dep of depIndices) {
    // External predecessors (index -1) are ignored;
    // in-set duplicates dedupe in first-seen order.
    if (dep >= 0 && !deps.includes(dep)) deps.push(dep);
  }
  const prior = graphFacts(params.prior_graph);
  for (const [node, priorDeps] of prior) {
    if (node !== occurrence) continue;
    const same =
      priorDeps.length === deps.length &&
      priorDeps.every((dep, i) => dep === deps[i]);
    if (!same) return { action: "conflict", index: occurrence };
    break;
  }
  return { action: "proceed", deps };
}

interface NodeInfo {
  node: number;
  npredecessors: number;
  successors: number[];
}

// CPython graphlib TopologicalSorter semantics,
// verbatim: add() inserts the node before its
// predecessors, prepare() seeds ready nodes in
// node-info insertion order and reports the DFS
// cycle, static_order() drains ready batches.
class Sorter {
  private node2info = new Map<number, NodeInfo>();
  private ready: number[] | null = null;
  private npassedout = 0;
  private nfinished = 0;

  constructor(graph: Array<[number, number[]]>) {
    for (const [node, predecessors] of graph) {
      this.add(node, predecessors);
    }
  }

  private info(node: number): NodeInfo {
    let result = this.node2info.get(node);
    if (result === undefined) {
      result = { node, npredecessors: 0, successors: [] };
      this.node2info.set(node, result);
    }
    return result;
  }

  private add(node: number, predecessors: number[]): void {
    const nodeinfo = this.info(node);
    nodeinfo.npredecessors += predecessors.length;
    for (const pred of predecessors) {
      this.info(pred).successors.push(node);
    }
  }

  private findCycle(): number[] | null {
    const stack: number[] = [];
    const itstack: Array<Iterator<number>> = [];
    const seen = new Set<number>();
    const node2stacki = new Map<number, number>();

    for (const start of this.node2info.keys()) {
      let node = start;
      if (seen.has(node)) continue;
      for (;;) {
        if (seen.has(node)) {
          const at = node2stacki.get(node);
          if (at !== undefined) {
            return [...stack.slice(at), node];
          }
        } else {
          seen.add(node);
          itstack.push(
            (this.node2info.get(node) as NodeInfo).successors[
              Symbol.iterator
            ](),
          );
          node2stacki.set(node, stack.length);
          stack.push(node);
        }
        let advanced = false;
        while (stack.length > 0) {
          const next = (itstack[itstack.length - 1] as Iterator<number>).next();
          if (!next.done) {
            node = next.value;
            advanced = true;
            break;
          }
          node2stacki.delete(stack.pop() as number);
          itstack.pop();
        }
        if (!advanced) break;
      }
    }
    return null;
  }

  // Returns the cycle, or null after preparing.
  prepare(): number[] | null {
    this.ready = [...this.node2info.values()]
      .filter((info) => info.npredecessors === 0)
      .map((info) => info.node);
    return this.findCycle();
  }

  private isActive(): boolean {
    return (
      this.nfinished < this.npassedout ||
      (this.ready !== null && this.ready.length > 0)
    );
  }

  private getReady(): number[] {
    const result = [...(this.ready as number[])];
    for (const node of result) {
      (this.node2info.get(node) as NodeInfo).npredecessors = -1;
    }
    (this.ready as number[]).length = 0;
    this.npassedout += result.length;
    return result;
  }

  private done(nodes: number[]): void {
    for (const node of nodes) {
      const nodeinfo = this.node2info.get(node) as NodeInfo;
      nodeinfo.npredecessors = -2;
      for (const successor of nodeinfo.successors) {
        const successorInfo = this.node2info.get(successor) as NodeInfo;
        successorInfo.npredecessors -= 1;
        if (successorInfo.npredecessors === 0) {
          (this.ready as number[]).push(successor);
        }
      }
      this.nfinished += 1;
    }
  }

  // static_order: { order } or { cycle }.
  staticOrder(): { order: number[] } | { cycle: number[] } {
    const cycle = this.prepare();
    if (cycle !== null) return { cycle };
    const order: number[] = [];
    while (this.isActive()) {
      const group = this.getReady();
      order.push(...group);
      this.done(group);
    }
    return { order };
  }
}

function orderPhase(params: Record<string, unknown>): Verdict {
  const graph = graphFacts(params.graph);
  const input = intList(params.input_indices, "input_indices");
  const mode = params.mode;
  if (mode === "order" || mode === "has_cycle") {
    const result = new Sorter(graph).staticOrder();
    if ("cycle" in result) {
      if (mode === "has_cycle") {
        return { action: "has_cycle", value: true };
      }
      return { action: "cycle", cycle: result.cycle };
    }
    if (mode === "has_cycle") {
      return { action: "has_cycle", value: false };
    }
    return { action: "order", order: result.order };
  }
  if (mode === "best_effort") {
    const blocked = new Set<number>();
    let order: number[] = [];
    for (;;) {
      const subset: Array<[number, number[]]> = graph
        .filter(([node]) => !blocked.has(node))
        .map(([node, deps]) => [
          node,
          deps.filter((dep) => !blocked.has(dep)),
        ]);
      const result = new Sorter(subset).staticOrder();
      if ("order" in result) {
        order = result.order;
        break;
      }
      const cycle = new Set(result.cycle);
      if ([...cycle].every((node) => blocked.has(node))) {
        return { action: "cycle", cycle: [...cycle] };
      }
      for (const node of cycle) blocked.add(node);
      // Transitive dependents of the cycle go last too:
      // their predecessors are unmet, so they must not
      // enter the acyclic prefix.
      let changed = true;
      while (changed) {
        changed = false;
        for (const [node, deps] of graph) {
          if (!blocked.has(node) && deps.some((dep) => blocked.has(dep))) {
            blocked.add(node);
            changed = true;
          }
        }
      }
    }
    const tail: number[] = [];
    const seenInput = new Set<number>();
    for (const node of input) {
      if (seenInput.has(node)) continue;
      seenInput.add(node);
      if (blocked.has(node)) tail.push(node);
    }
    return { action: "order", order: [...order, ...tail] };
  }
  return fail("bad_facts", `unknown topo sort mode: ${String(mode)}`);
}

function judge(params: Record<string, unknown>): Verdict {
  switch (params.phase) {
    case "nodes":
      return nodesPhase(params);
    case "index":
      return indexPhase(params);
    case "deps":
      return depsPhase(params);
    case "order":
      return orderPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown topo sort phase: ${String(params.phase)}`,
      );
  }
}

export interface TopoSortRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchTopoSort(
  request: TopoSortRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.topo_sort_space_id);
  switch (request.method) {
    case "topological_order":
    case "has_cycle":
    case "topological_order_best_effort":
      return judge(params);
    default:
      return fail(
        "unknown_method",
        `unknown topo sort method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as TopoSortRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchTopoSort(request),
      }),
    );
  } catch (error) {
    const err = error as Error & {
      reason?: string;
      params?: Record<string, unknown>;
    };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: {
          name: err.name,
          message: err.message,
          reason: err.reason,
          params: err.params,
        },
      }),
    );
    process.exitCode = 1;
  }
}
