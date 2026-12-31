// Assignment select core: the member assignment selection
// judgement (hidden-pool filter, preassigned member kept /
// preassigned-not-in-pool refused without reassignment,
// required-skill direct match, task-type job-keyword direct
// match, single direct hit, Lead chooser stage,
// reputation-minus-load scoring with order/id tie-break and
// per-round load accumulation, reason codes, old weird-type
// error order) as a deterministic unit plan. This core
// stores nothing and reads nothing -- Python keeps the
// task/member records, the Lead chooser callback and the
// metadata writes as single truth and passes typed facts
// only: member/task indices, identity-encoded bot codes
// with sort ranks (bot ids never cross IPC), job / skills /
// required-skill / task-type strings, numeric kind/value
// facts. Chosen codes map back locally.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/ai/orchestration.py select_assignments): the rules
// are JARVIS's own judgement, moved here verbatim so
// assignment selection has ONE authority; the Python copy
// is deleted. Quirks preserved: a preassigned member
// outside the pool is refused with no reassignment even
// when a direct match exists; skilled matches shadow
// job-keyword matches entirely; a chooser pick outside
// the load table raises the old KeyError; reputation is
// clamped to [0,1] with the Python max/min NaN order
// (NaN clamps to 0); score ties within 1e-12 keep the
// order_index/id order; duplicate bot ids share one load
// counter; synthesis tasks are skipped entirely.
// Two-phase chooser seam: "plan" returns the tasks needing
// the Lead chooser with candidate member indices (the
// callback itself stays Python), "select" finalizes with
// the picks as facts; when no task needs the chooser the
// plan verdict already carries the final selection.
// Sidecar unavailable fails closed in Python: selection
// refuses instead of fabricating an assignment.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// selection judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class AssignmentSelectCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "AssignmentSelectCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new AssignmentSelectCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asArr(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map((v) => asObj(v)) : [];
}

function asStr(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function asBool(value: unknown): boolean {
  return value === true;
}

function asInt(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value)
    ? Math.trunc(value)
    : -1;
}

// task_type -> job keywords (member job text containing any
// keyword is a direct match). Moved verbatim from Python.
const TASK_JOB_KEYWORDS: Record<string, string[]> = {
  research: ["调研", "市场", "研究", "情报", "搜索"],
  writing: ["文案", "编辑", "写作", "撰稿", "内容"],
  data: ["数据", "分析", "统计", "表格"],
  review: ["审核", "校对", "质检", "审查", "把关"],
  tool: ["执行", "助理", "操作", "跑腿"],
  general: [],
};

const LOAD_PENALTY_PER_TASK = 0.05;

// Python str.strip() whitespace set (str.isspace).
const PY_WS = new Set([
  "\t", "\n", "\v", "\f", "\r", " ", "\x1c", "\x1d", "\x1e", "\x1f",
  "\x85", "\xa0", "\u1680", "\u2000", "\u2001", "\u2002", "\u2003",
  "\u2004", "\u2005", "\u2006", "\u2007", "\u2008", "\u2009",
  "\u200a", "\u2028", "\u2029", "\u202f", "\u205f", "\u3000",
]);

function pyStrip(text: string): string {
  let start = 0;
  let end = text.length;
  while (start < end && PY_WS.has(text[start])) start++;
  while (end > start && PY_WS.has(text[end - 1])) end--;
  return text.slice(start, end);
}

type JudgementError = { code: string; task_index: number };

class OldError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

// Python int(value or 0) over a typed fact. Returns BigInt
// so order_index sorting keeps exact integer order.
function pyIntFact(fact: Obj): bigint {
  const kind = asStr(fact.kind);
  const text = asStr(fact.text);
  if (kind === "falsy") return 0n;
  if (kind === "int") {
    try {
      return BigInt(text);
    } catch {
      throw new OldError("value");
    }
  }
  if (kind === "float") {
    const value = pyFloatText(text);
    if (Number.isNaN(value)) throw new OldError("value");
    if (!Number.isFinite(value)) throw new OldError("overflow");
    return BigInt(Math.trunc(value));
  }
  if (kind === "str") {
    const cleaned = pyStrip(text);
    if (!/^[+-]?[0-9](?:_?[0-9])*$/.test(cleaned)) {
      throw new OldError("value");
    }
    return BigInt(cleaned.replace(/_/g, ""));
  }
  throw new OldError("type");
}

// Python float(text) for a repr/fact string.
function pyFloatText(text: string): number {
  const cleaned = pyStrip(text);
  const lower = cleaned.toLowerCase();
  if (lower === "inf" || lower === "+inf" || lower === "infinity" ||
      lower === "+infinity") return Infinity;
  if (lower === "-inf" || lower === "-infinity") return -Infinity;
  if (lower === "nan" || lower === "+nan" || lower === "-nan") return NaN;
  if (!/^[+-]?(?:[0-9](?:_?[0-9])*)?(?:\.(?:[0-9](?:_?[0-9])*)?)?(?:[eE][+-]?[0-9](?:_?[0-9])*)?$/.test(cleaned) ||
      !/[0-9]/.test(cleaned)) {
    throw new OldError("value");
  }
  return Number(cleaned.replace(/_/g, ""));
}

// Python float(reputation) with None/missing defaulting to
// the neutral 0.5, then min(1.0, max(0.0, value)) with the
// Python NaN order (max(0.0, NaN) is 0.0).
function reputationFact(fact: Obj): number {
  const kind = asStr(fact.kind);
  const text = asStr(fact.text);
  let value: number;
  if (kind === "none") {
    value = 0.5;
  } else if (kind === "int") {
    value = Number(text);
    if (!Number.isFinite(value)) throw new OldError("overflow");
  } else if (kind === "float" || kind === "str") {
    value = pyFloatText(text);
  } else {
    throw new OldError("type");
  }
  const floored = value > 0 ? value : 0;
  return floored < 1 ? floored : 1;
}

interface Member {
  index: number;
  idCode: number;
  idRank: number;
  job: string;
  skillsKind: string;
  skills: string[];
  reputation: Obj;
  currentLoad: Obj;
  orderIndex: Obj;
}

interface Task {
  index: number;
  synthesis: boolean;
  preassignedCode: number;
  preassignedTruthy: boolean;
  requiredSkill: string;
  taskTypeKind: string;
  taskType: string;
}

function skillMatches(skill: string, member: Member): boolean {
  if (!skill) return false;
  if (member.job.includes(skill)) return true;
  if (member.skillsKind === "non_iterable") throw new OldError("type");
  if (member.skillsKind !== "list") return false;
  return member.skills.some((item) => pyStrip(item) === skill);
}

function jobMatches(task: Task, member: Member): boolean {
  if (task.taskTypeKind === "unhashable") throw new OldError("type");
  const key = task.taskTypeKind === "str" ? task.taskType : "general";
  const keywords = TASK_JOB_KEYWORDS[key] ?? [];
  return keywords.some((kw) => member.job.includes(kw));
}

type Stage =
  | { kind: "skip" }
  | { kind: "chosen"; code: number; reason: string }
  | { kind: "refused" }
  | { kind: "none" }
  | { kind: "chooser"; candidates: Member[]; direct: boolean }
  | { kind: "reputation"; candidates: Member[]; direct: boolean };

function stageFor(
  task: Task,
  pool: Member[],
  chooserPresent: boolean,
): Stage {
  if (task.synthesis) return { kind: "skip" };
  const preassignedInPool =
    task.preassignedTruthy &&
    pool.some((m) => m.idCode === task.preassignedCode);
  // Skilled/direct are computed even when preassigned, as
  // in the deleted Python (its weird-type errors surface).
  const skill = pyStrip(task.requiredSkill);
  const skilled = pool.filter((m) => skillMatches(skill, m));
  const direct = skilled.length > 0
    ? skilled
    : pool.filter((m) => jobMatches(task, m));
  if (preassignedInPool) {
    return { kind: "chosen", code: task.preassignedCode, reason: "preassigned" };
  }
  if (task.preassignedTruthy) return { kind: "refused" };
  if (direct.length === 1) {
    return { kind: "chosen", code: direct[0].idCode, reason: "direct" };
  }
  const candidates = direct.length > 0 ? direct : pool;
  if (candidates.length === 0) return { kind: "none" };
  if (chooserPresent) {
    return { kind: "chooser", candidates, direct: direct.length > 0 };
  }
  return { kind: "reputation", candidates, direct: direct.length > 0 };
}

function pickByReputationLoad(
  candidates: Member[],
  load: Map<number, number>,
): number {
  const ordered = candidates
    .map((member) => ({ member, order: pyIntFact(member.orderIndex) }))
    .sort((a, b) => {
      if (a.order !== b.order) return a.order < b.order ? -1 : 1;
      return a.member.idRank - b.member.idRank;
    })
    .map((entry) => entry.member);
  const posterior = ordered.map((m) => reputationFact(m.reputation));
  const loads = ordered.map((m) => {
    const current = Number(pyIntFact(m.currentLoad));
    if (!Number.isFinite(current)) throw new OldError("overflow");
    return current + (load.get(m.idCode) ?? 0);
  });
  const scores = posterior.map(
    (value, i) => value - LOAD_PENALTY_PER_TASK * loads[i],
  );
  const best = Math.max(...scores);
  for (let i = 0; i < ordered.length; i++) {
    if (scores[i] >= best - 1e-12) return ordered[i].idCode;
  }
  return ordered[0].idCode;
}

interface Result {
  skip: boolean;
  clear: boolean;
  chosen_code: number;
  reason_code: string;
}

function finalize(
  tasks: Task[],
  pool: Member[],
  chooserPresent: boolean,
  picks: Obj,
): Record<string, unknown> {
  const load = new Map<number, number>();
  for (const member of pool) {
    if (!load.has(member.idCode)) load.set(member.idCode, 0);
  }
  const results: Result[] = [];
  for (const task of tasks) {
    let stage: Stage;
    try {
      stage = stageFor(task, pool, chooserPresent);
    } catch (error) {
      if (error instanceof OldError) {
        return { error: { code: error.code, task_index: task.index } };
      }
      throw error;
    }
    if (stage.kind === "skip") {
      results.push({ skip: true, clear: false, chosen_code: -1, reason_code: "" });
      continue;
    }
    let chosen = -1;
    let reason = "none";
    let clear = false;
    try {
      if (stage.kind === "chosen") {
        chosen = stage.code;
        reason = stage.reason;
      } else if (stage.kind === "refused") {
        clear = true;
        reason = "preassigned_not_in_pool";
      } else if (stage.kind === "chooser") {
        const pick = asObj(picks[String(task.index)]);
        const pickKind = asStr(pick.kind);
        if (pickKind === "code") {
          chosen = asInt(pick.code);
          reason = "chooser";
        } else if (pickKind === "invalid") {
          throw new OldError("key");
        } else {
          chosen = pickByReputationLoad(stage.candidates, load);
          reason = stage.direct ? "multi_reputation" : "fallback_reputation";
        }
      } else if (stage.kind === "reputation") {
        chosen = pickByReputationLoad(stage.candidates, load);
        reason = stage.direct ? "multi_reputation" : "fallback_reputation";
      }
    } catch (error) {
      if (error instanceof OldError) {
        return { error: { code: error.code, task_index: task.index } };
      }
      throw error;
    }
    if (chosen >= 0) {
      if (!load.has(chosen)) {
        return { error: { code: "key", task_index: task.index } };
      }
      load.set(chosen, (load.get(chosen) ?? 0) + 1);
    }
    results.push({ skip: false, clear, chosen_code: chosen, reason_code: reason });
  }
  return { results };
}

function selectVerdict(p: Obj, phase: string): Record<string, unknown> {
  const members: Member[] = asArr(p.members).map((raw, index) => ({
    index,
    idCode: asInt(raw.id_code),
    idRank: asInt(raw.id_rank),
    job: asStr(raw.job),
    skillsKind: asStr(raw.skills_kind),
    skills: Array.isArray(raw.skills)
      ? raw.skills.map((item) => asStr(item))
      : [],
    reputation: asObj(raw.reputation),
    currentLoad: asObj(raw.current_load),
    orderIndex: asObj(raw.order_index),
  }));
  const hidden = asArr(p.members).map((raw) => asBool(raw.hidden));
  const pool = members.filter((m) => !hidden[m.index]);
  const tasks: Task[] = asArr(p.tasks).map((raw, index) => ({
    index,
    synthesis: asBool(raw.synthesis),
    preassignedCode: asInt(raw.preassigned_code),
    preassignedTruthy: asBool(raw.preassigned_truthy),
    requiredSkill: asStr(raw.required_skill),
    taskTypeKind: asStr(raw.task_type_kind),
    taskType: asStr(raw.task_type),
  }));
  const chooserPresent = asBool(p.chooser_present);
  if (phase === "select") {
    return finalize(tasks, pool, chooserPresent, asObj(p.picks));
  }
  // plan: collect chooser needs in task order, simulating
  // the finalize load/reputation judgement until the first
  // chooser need so a definite earlier error (stage or
  // reputation) surfaces before any chooser callback runs,
  // matching the deleted Python loop order. Stage errors
  // after a need are deferred to finalize, which re-runs
  // in task order with the picks.
  const needs: { task_index: number; candidates: number[] }[] = [];
  const load = new Map<number, number>();
  for (const member of pool) {
    if (!load.has(member.idCode)) load.set(member.idCode, 0);
  }
  let pending = false;
  for (const task of tasks) {
    let stage: Stage;
    try {
      stage = stageFor(task, pool, chooserPresent);
    } catch (error) {
      if (error instanceof OldError) {
        if (pending) break;
        return { error: { code: error.code, task_index: task.index } };
      }
      throw error;
    }
    if (stage.kind === "chooser") {
      needs.push({
        task_index: task.index,
        candidates: stage.candidates.map((m) => m.index),
      });
      pending = true;
      continue;
    }
    if (pending) continue;
    try {
      if (stage.kind === "chosen") {
        load.set(stage.code, (load.get(stage.code) ?? 0) + 1);
      } else if (stage.kind === "reputation") {
        const code = pickByReputationLoad(stage.candidates, load);
        load.set(code, (load.get(code) ?? 0) + 1);
      }
    } catch (error) {
      if (error instanceof OldError) {
        return { error: { code: error.code, task_index: task.index } };
      }
      throw error;
    }
  }
  if (needs.length > 0) return { needs, verdict: null };
  return { needs, verdict: finalize(tasks, pool, chooserPresent, {}) };
}

function substituteVerdict(p: Obj): Record<string, unknown> {
  const rawMembers = asArr(p.members);
  const members: Member[] = rawMembers.map((raw, index) => ({
    index,
    idCode: asInt(raw.id_code),
    idRank: asInt(raw.id_rank),
    job: asStr(raw.job),
    skillsKind: asStr(raw.skills_kind),
    skills: [],
    reputation: asObj(raw.reputation),
    currentLoad: asObj(raw.current_load),
    orderIndex: asObj(raw.order_index),
  }));
  const tried = new Set(
    Array.isArray(p.tried_codes)
      ? p.tried_codes.map((v) => asInt(v))
      : [],
  );
  const leadCode = asInt(p.lead_code);
  const pool = members.filter(
    (m, i) =>
      !asBool(rawMembers[i].hidden) &&
      !tried.has(m.idCode) &&
      m.idCode !== leadCode,
  );
  if (pool.length === 0) return { chosen_code: -1 };
  const task: Task = {
    index: 0,
    synthesis: false,
    preassignedCode: -1,
    preassignedTruthy: false,
    requiredSkill: "",
    taskTypeKind: asStr(p.task_type_kind),
    taskType: asStr(p.task_type),
  };
  try {
    const sameJob = pool.filter((m) => jobMatches(task, m));
    const candidates = sameJob.length > 0 ? sameJob : pool;
    return {
      chosen_code: pickByReputationLoad(candidates, new Map()),
    };
  } catch (error) {
    if (error instanceof OldError) {
      return { error: { code: error.code, task_index: 0 } };
    }
    throw error;
  }
}

export interface AssignmentSelectRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchAssignmentSelect(
  request: AssignmentSelectRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.assignment_select_space_id);
  switch (request.method) {
    case "plan":
    case "select":
      return selectVerdict(params, request.method);
    case "substitute":
      return substituteVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown assignment select method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AssignmentSelectRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchAssignmentSelect(request),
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
