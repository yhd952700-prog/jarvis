// Workflow definition normalisation / graph validation core.
//
// Single-authority split (Hughes dual-engine ruling, 2026-12-19):
// definition judgement (node/edge/condition/trigger normalisation,
// branch constraints, Kahn DAG cycle check, parallel-branch approval
// refusal) lives ONLY here. The former Python judgement in
// src/workflow/definition.py was deleted when this core landed; that
// module is now the adapter (shape constants, graph query helpers,
// runtime condition evaluation over live variables -- context values
// never cross IPC -- and the builtin template shape).
//
// Upstream provenance: validator form after Paperclip
// @76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// (packages/shared/src/validators/* pure validators), MIT
// (repository root LICENSE MIT; no enterprise/ee/AGPL/BSL/SSPL
// paths, no upstream root NOTICE at the pinned commit). JARVIS node
// types, limits and error codes/messages are JARVIS's own and are
// preserved verbatim from the deleted Python judgement.
//
// Space: definition callers are principal-scoped and carry no real
// space_id; an explicitly unbound call travels under the
// global_legacy bucket, which grants nothing. A payload, definition
// or variables claim naming a different Space is refused.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class WorkflowDefinitionError extends Error {
  reason: string;
  constructor(reason: string, message: string) {
    super(message);
    this.name = "WorkflowDefinitionError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new WorkflowDefinitionError(reason, message);
}

const SCHEMA_VERSION = 1;
const NODE_TYPES = [
  "start", "end", "task", "agent", "approval",
  "review", "notify", "archive", "parallel", "join",
] as const;
const APPROVAL_NODE_TYPES = ["approval", "review"];
const CONDITION_OPS = ["eq", "ne", "in", "contains", "truthy", "falsy"];
const TRIGGER_TYPES = ["manual", "interval", "daily", "event"];
const NODE_TYPE_LABELS: Record<string, string> = {
  start: "开始", end: "结束", task: "创建任务", agent: "Agent 执行",
  approval: "人工审批", review: "结果审核", notify: "通知",
  archive: "归档", parallel: "并行分支", join: "汇聚",
};
const DEFAULT_APPROVAL_TIMEOUT = 3600;
const DEFAULT_EXECUTION_TIMEOUT = 600;
const MAX_NODES = 200;
const MAX_EDGES = 400;
const MAX_TIMEOUT_SECONDS = 7 * 24 * 3600;
const TIME_PATTERN = /^([01]?\d|2[0-3]):([0-5]\d)$/;

type Obj = Record<string, unknown>;

function isObj(value: unknown): value is Obj {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

// Python str() shape for JSON values (bool capitalised).
function pyStr(value: unknown): string {
  if (value === true) return "True";
  if (value === false) return "False";
  if (value === null || value === undefined) return "None";
  return String(value);
}

function text(value: unknown, limit = 500): string {
  if (value === null || value === undefined) return "";
  return pyStr(value).trim().slice(0, limit);
}

// Python int() shape for JSON values; null when int() would raise.
function pyInt(value: unknown): number | null {
  if (typeof value === "boolean") return value ? 1 : 0;
  if (typeof value === "number" && Number.isFinite(value)) {
    return Math.trunc(value);
  }
  if (typeof value === "string" && /^[+-]?\d+$/.test(value.trim())) {
    return Number.parseInt(value.trim(), 10);
  }
  return null;
}

function positiveInt(value: unknown, fallback: number, maximum: number): number {
  const number = pyInt(value);
  if (number === null || number <= 0) return fallback;
  return Math.min(number, maximum);
}

function nonNegativeInt(value: unknown, fallback: number, maximum: number): number {
  const number = pyInt(value);
  if (number === null || number < 0) return fallback;
  return Math.min(number, maximum);
}

function pyTruthy(value: unknown): boolean {
  if (value === null || value === undefined || value === false) return false;
  if (typeof value === "number") return value !== 0;
  if (typeof value === "string" || Array.isArray(value)) return value.length > 0;
  if (isObj(value)) return Object.keys(value).length > 0;
  return true;
}

function strList(value: unknown, limit = 50): string[] {
  let raw: unknown[];
  if (typeof value === "string") raw = value.split(",");
  else if (Array.isArray(value)) raw = value;
  else return [];
  const items: string[] = [];
  for (const item of raw) {
    const entry = text(item, 128);
    if (entry && !items.includes(entry)) items.push(entry);
  }
  return items.slice(0, limit);
}

function defaultConfig(nodeType: string): Obj {
  if (nodeType === "task" || nodeType === "agent") {
    return {
      instruction: "", employee_name: "", scope: "L1", project_id: "",
      wait: nodeType === "agent",
      timeout_seconds: DEFAULT_EXECUTION_TIMEOUT,
      retry: { max_attempts: 1, backoff_seconds: 0 },
    };
  }
  if (APPROVAL_NODE_TYPES.includes(nodeType)) {
    return {
      title: "", operation: "", reason: "", approvers: [],
      timeout_seconds: DEFAULT_APPROVAL_TIMEOUT,
    };
  }
  if (nodeType === "notify") return { message: "", level: "info", channel: "event" };
  if (nodeType === "archive") return { note: "" };
  if (nodeType === "join") return { mode: "all" };
  return {};
}

function normaliseRetry(raw: unknown): Obj {
  if (!isObj(raw)) return { max_attempts: 1, backoff_seconds: 0 };
  return {
    max_attempts: nonNegativeInt(raw.max_attempts, 1, 5),
    backoff_seconds: nonNegativeInt(raw.backoff_seconds, 0, 120),
  };
}

function normaliseConfig(nodeType: string, raw: unknown): Obj {
  const config = defaultConfig(nodeType);
  if (!isObj(raw)) return config;
  if (nodeType === "task" || nodeType === "agent") {
    config.instruction = text(raw.instruction, 4000);
    config.employee_name = text(raw.employee_name, 128);
    config.scope = text(raw.scope, 8) || "L1";
    config.project_id = text(raw.project_id, 128);
    config.wait = pyTruthy("wait" in raw ? raw.wait : nodeType === "agent");
    config.timeout_seconds = positiveInt(
      raw.timeout_seconds, DEFAULT_EXECUTION_TIMEOUT, MAX_TIMEOUT_SECONDS);
    config.retry = normaliseRetry(raw.retry);
  } else if (APPROVAL_NODE_TYPES.includes(nodeType)) {
    config.title = text(raw.title, 200);
    config.operation = text(raw.operation, 200);
    config.reason = text(raw.reason, 1000);
    config.approvers = strList(raw.approvers);
    config.timeout_seconds = positiveInt(
      raw.timeout_seconds, DEFAULT_APPROVAL_TIMEOUT, MAX_TIMEOUT_SECONDS);
  } else if (nodeType === "notify") {
    config.message = text(raw.message, 2000);
    config.level = text(raw.level, 16) || "info";
    config.channel = text(raw.channel, 32) || "event";
  } else if (nodeType === "archive") {
    config.note = text(raw.note, 500);
  } else if (nodeType === "join") {
    config.mode = pyStr(raw.mode ?? "").trim() === "any" ? "any" : "all";
  }
  return config;
}

function normalisePosition(raw: unknown, index: number): Obj {
  if (isObj(raw)) {
    const x = pyInt("x" in raw ? raw.x : 0);
    const y = pyInt("y" in raw ? raw.y : 0);
    if (x !== null && y !== null) return { x, y };
  }
  return { x: 80 + (index % 4) * 220, y: 60 + Math.floor(index / 4) * 140 };
}

function normaliseCondition(raw: unknown): Obj | null {
  if (raw === null || raw === undefined) return null;
  if (!isObj(raw)) fail("invalid_condition", "连线条件必须是对象或 null");
  const field = text(raw.field, 200);
  const op = text(raw.op, 20) || "eq";
  if (!field) fail("invalid_condition", "连线条件缺少 field");
  if (!CONDITION_OPS.includes(op)) {
    fail("invalid_condition",
      `不支持的连线条件操作符：${op}；可选 ${CONDITION_OPS.join(", ")}`);
  }
  return { field, op, value: "value" in raw ? raw.value : null };
}

function normaliseTrigger(raw: unknown, index: number): Obj {
  if (!isObj(raw)) {
    fail("invalid_trigger", `第 ${index + 1} 个触发器不是对象`);
  }
  const kind = text(raw.type, 16) || "manual";
  if (!TRIGGER_TYPES.includes(kind)) {
    fail("invalid_trigger",
      `不支持的触发器类型：${kind}；可选 ${TRIGGER_TYPES.join(", ")}`);
  }
  const trigger: Obj = { type: kind };
  if (kind === "interval") {
    const seconds = positiveInt(raw.every_seconds, 0, MAX_TIMEOUT_SECONDS);
    if (seconds <= 0) {
      fail("invalid_trigger", "定时触发（interval）必须给出 every_seconds（>0）");
    }
    trigger.every_seconds = seconds;
  } else if (kind === "daily") {
    const at = text(raw.at, 5);
    if (!TIME_PATTERN.test(at)) {
      fail("invalid_trigger", "每日触发（daily）必须给出 24 小时制 at，例如 09:00");
    }
    trigger.at = at;
  } else if (kind === "event") {
    const event = text(raw.event, 128);
    if (!event) fail("invalid_trigger", "事件触发（event）必须给出事件名");
    trigger.event = event;
    if (isObj(raw.filters)) {
      const filters: Obj = {};
      for (const [key, value] of Object.entries(raw.filters)) {
        const name = text(key, 64);
        if (name) filters[name] = text(value, 128);
      }
      trigger.filters = filters;
    }
  }
  return trigger;
}

function validateGraph(nodes: Obj[], edges: Obj[], byId: Map<string, Obj>): void {
  const incoming = new Map<string, Obj[]>(nodes.map((n) => [n.id as string, []]));
  const outgoing = new Map<string, Obj[]>(nodes.map((n) => [n.id as string, []]));
  for (const edge of edges) {
    outgoing.get(edge.from as string)?.push(edge);
    incoming.get(edge.to as string)?.push(edge);
  }
  for (const node of nodes) {
    const nodeId = node.id as string;
    if (node.type === "start" && incoming.get(nodeId)?.length) {
      fail("invalid_edge", `start 节点不允许有入边：${nodeId}`);
    }
    if (node.type === "end" && outgoing.get(nodeId)?.length) {
      fail("invalid_edge", `end 节点不允许有出边：${nodeId}`);
    }
    if (node.type !== "start" && node.type !== "end" && !incoming.get(nodeId)?.length) {
      fail("invalid_graph", `节点 ${nodeId} 没有上游连线，永远不会被执行`);
    }
    if (node.type !== "end" && !outgoing.get(nodeId)?.length) {
      fail("invalid_graph", `节点 ${nodeId} 没有下游连线，流程会断在这里`);
    }
  }
  for (const node of nodes) {
    const outs = outgoing.get(node.id as string) ?? [];
    if (outs.length <= 1 || node.type === "parallel") continue;
    if (node.type === "join") {
      fail("invalid_graph", `汇聚节点 ${node.id} 只能有一条出边`);
    }
    const unconditional = outs.filter((edge) => edge.condition === null);
    if (unconditional.length > 1) {
      fail("invalid_graph",
        `节点 ${node.id} 有多条无条件出边；请改用 parallel 节点或给连线加条件`);
    }
  }
  // DAG check (Kahn): a cycle can never finish, refuse at definition time.
  const indegree = new Map<string, number>(
    [...incoming.entries()].map(([id, list]) => [id, list.length]));
  const queue = [...indegree.entries()].filter(([, d]) => d === 0).map(([id]) => id);
  let visited = 0;
  while (queue.length) {
    const current = queue.pop() as string;
    visited += 1;
    for (const edge of outgoing.get(current) ?? []) {
      const target = edge.to as string;
      const degree = (indegree.get(target) ?? 0) - 1;
      indegree.set(target, degree);
      if (degree === 0) queue.push(target);
    }
  }
  if (visited !== nodes.length) {
    fail("invalid_graph", "流程存在环路；当前版本只支持有向无环图");
  }
  // Approval inside a parallel branch cannot rebuild its fence on
  // resume; refuse at definition time, not mid-run.
  for (const node of nodes) {
    if (node.type !== "parallel") continue;
    const pending = (outgoing.get(node.id as string) ?? []).map((e) => e.to as string);
    const seen = new Set<string>();
    while (pending.length) {
      const current = pending.pop() as string;
      if (seen.has(current)) continue;
      seen.add(current);
      const target = byId.get(current) as Obj;
      if (target.type === "join") continue;
      if (APPROVAL_NODE_TYPES.includes(target.type as string)) {
        fail("invalid_graph",
          `并行分支内的节点 ${current} 是人工审批；请把审批节点移到并行之外`);
      }
      pending.push(...(outgoing.get(current) ?? []).map((e) => e.to as string));
    }
  }
}

export function normaliseDefinition(
  raw: unknown,
  ownerAccountId: unknown = "",
  createdBy: unknown = "",
): Obj {
  if (!isObj(raw)) fail("invalid_definition", "流程定义必须是 JSON 对象");
  const name = text(raw.name, 128);
  if (!name) fail("invalid_definition", "流程名称不能为空");
  const nodesRaw = raw.nodes;
  if (!Array.isArray(nodesRaw) || nodesRaw.length === 0) {
    fail("invalid_definition", "流程至少需要一个节点");
  }
  if (nodesRaw.length > MAX_NODES) {
    fail("invalid_definition", `节点数量超过上限（${MAX_NODES}）`);
  }
  const nodes: Obj[] = [];
  const seenIds = new Set<string>();
  nodesRaw.forEach((item, index) => {
    if (!isObj(item)) fail("invalid_node", `第 ${index + 1} 个节点不是对象`);
    const nodeId = text(item.id, 64);
    if (!nodeId) fail("invalid_node", `第 ${index + 1} 个节点缺少 id`);
    if (seenIds.has(nodeId)) fail("duplicate_node_id", `节点 id 重复：${nodeId}`);
    seenIds.add(nodeId);
    const nodeType = text(item.type, 16);
    if (!(NODE_TYPES as readonly string[]).includes(nodeType)) {
      fail("invalid_node",
        `节点 ${nodeId} 的类型 ${nodeType || "(空)"} 不支持；可选 ${NODE_TYPES.join(", ")}`);
    }
    nodes.push({
      id: nodeId,
      type: nodeType,
      name: text(item.name, 128) || NODE_TYPE_LABELS[nodeType],
      config: normaliseConfig(nodeType, item.config),
      position: normalisePosition(item.position, index),
    });
  });
  const byId = new Map(nodes.map((node) => [node.id as string, node]));
  const startNodes = nodes.filter((node) => node.type === "start");
  const endNodes = nodes.filter((node) => node.type === "end");
  if (startNodes.length !== 1) {
    fail("invalid_definition",
      `必须且只能有一个 start 节点，当前 ${startNodes.length} 个`);
  }
  if (endNodes.length === 0) {
    fail("invalid_definition", "流程至少需要一个 end 节点");
  }
  let edgesRaw: unknown = raw.edges;
  if (edgesRaw === null || edgesRaw === undefined) edgesRaw = [];
  if (!Array.isArray(edgesRaw)) fail("invalid_definition", "edges 必须是数组");
  if (edgesRaw.length > MAX_EDGES) {
    fail("invalid_definition", `连线数量超过上限（${MAX_EDGES}）`);
  }
  const edges: Obj[] = [];
  const seenEdges = new Set<string>();
  edgesRaw.forEach((item, index) => {
    if (!isObj(item)) fail("invalid_edge", `第 ${index + 1} 条连线不是对象`);
    const source = text(item.from, 64);
    const target = text(item.to, 64);
    if (!byId.has(source)) fail("invalid_edge", `连线起点不存在：${source}`);
    if (!byId.has(target)) fail("invalid_edge", `连线终点不存在：${target}`);
    if (source === target) fail("invalid_edge", `不允许自环：${source}`);
    const condition = normaliseCondition(item.condition);
    const signature = JSON.stringify([source, target, condition]);
    if (seenEdges.has(signature)) {
      fail("duplicate_edge", `重复连线：${source} → ${target}`);
    }
    seenEdges.add(signature);
    edges.push({
      id: text(item.id, 64) || `e${index + 1}`,
      from: source, to: target, condition,
    });
  });
  validateGraph(nodes, edges, byId);
  let triggersRaw: unknown = raw.triggers;
  if (triggersRaw === null || triggersRaw === undefined) {
    triggersRaw = [{ type: "manual" }];
  }
  if (!Array.isArray(triggersRaw)) {
    fail("invalid_definition", "triggers 必须是数组");
  }
  let triggers = triggersRaw.map((item, index) => normaliseTrigger(item, index));
  if (triggers.length === 0) triggers = [{ type: "manual" }];
  const variables = isObj(raw.variables)
    ? JSON.parse(JSON.stringify(raw.variables)) as Obj
    : {};
  return {
    schema_version: SCHEMA_VERSION,
    name,
    description: text(raw.description, 2000),
    enabled: pyTruthy("enabled" in raw ? raw.enabled : true),
    variables,
    nodes,
    edges,
    triggers,
    owner_account_id: text(ownerAccountId, 128),
    created_by: text(createdBy, 128),
  };
}

// ---------------------------------------------------------------------------
// JSON dispatch (Space guard layer)
// ---------------------------------------------------------------------------

export interface WorkflowDefinitionRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return; // unbound: envelope bucket carries the call
  if (space !== envelopeSpace) {
    fail("space_mismatch",
      "payload space does not match the signed envelope space");
  }
}

export function dispatchWorkflowDefinition(
  request: WorkflowDefinitionRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  if (isObj(params.definition)) {
    guardSpace(envelopeSpace, params.definition.space_id);
    if (isObj(params.definition.variables)) {
      guardSpace(envelopeSpace, params.definition.variables.space_id);
    }
  }
  switch (request.method) {
    case "normalise_definition":
      return {
        definition: normaliseDefinition(
          params.definition, params.owner_account_id, params.created_by),
      };
    default:
      fail("unknown_method",
        `unknown workflow definition method: ${String(request.method)}`);
  }
}

// One-shot test transport: request JSON on stdin, envelope JSON on
// stdout. The persistent sidecar host imports the dispatch instead.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as WorkflowDefinitionRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchWorkflowDefinition(request) }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
