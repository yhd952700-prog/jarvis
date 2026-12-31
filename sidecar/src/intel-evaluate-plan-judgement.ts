// Intel evaluate-plan judgement core: the
// deterministic verdicts behind
// src/intelligence/evaluate_plan.py -- eval_verdict
// deterministic-check verdict and failed-check
// selection (judge score is signal only),
// plan_validate sensitive-step /
// unknown-dependency / resource-over-cap /
// dependency-cycle problems in legacy order with
// topological order and valid flag (executed is
// always False), clarification_policy action
// selection, and conflict_scan sorted conflict
// groups with newest-source suggestion
// (auto_resolved always False; conflicts are
// side-by-side, never auto-fixed). The former
// Python judgement is deleted; this core is the
// ONE authority. It stores nothing and reads
// nothing -- Python keeps the probes (_common
// coercions, repr/grouping, arithmetic and
// equality/ordering comparisons) staged in the
// legacy order and extracting typed facts only:
// outcome enums, numeric values,
// comparison/truthiness booleans, probe error
// stages, codepoints and indices. Space,
// check/step/record text, resource names and
// exception text never cross IPC; values and
// error text are rendered locally. A core outage
// fails closed: no verdict is fabricated either
// way. Production caller:
// gateway/intelligence_api evaluate-plan endpoints.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own
// evaluate-plan guard, moved here verbatim.
// Quirks preserved: deterministic checks decide
// the evaluation verdict and the judge score never
// overrides them; plan problems accumulate in
// legacy order (sensitive steps during the step
// loop, then unknown dependencies, then resource
// caps, then dependency cycle last) and a cycle
// empties the topological order; clarification
// asks on high risk or medium risk with missing
// params, proceeds with a stated assumption only
// for low risk reversible missing params, and
// otherwise asks on any missing param or
// ambiguity; conflict groups sort by key
// codepoints, a group conflicts only on more
// than one distinct value repr, and the newest
// suggestion is the first row attaining the
// maximum updated_at text. Narrowing registered:
// evil coercion, equality, hash, repr and
// truthiness hooks keep Python probes locally in
// legacy order, stopping at the first potential
// refusal; str-subclass ordering and set/dict
// membership hooks are not reproduced beyond the
// adapter's exact-string probes, and a repeated
// evil get/repr hook is probed once per staged
// fact rather than on every legacy re-read.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: calls travel under the caller's
// real Space envelope; an invalid Space claim
// travels under global_legacy so this core, not
// a local copy, refuses it with the legacy error.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class IntelEvaluatePlanCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "IntelEvaluatePlanCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new IntelEvaluatePlanCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;

function asObj(value: unknown): Facts {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Facts)
    : {};
}

function invalid(): never {
  return fail(
    "invalid_facts",
    "intel evaluate-plan facts carry no verdict",
  );
}

function num(value: unknown): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return invalid();
  }
  return value;
}

function int(value: unknown): number {
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return invalid();
  }
  return value;
}

function bool(value: unknown): boolean {
  if (typeof value !== "boolean") return invalid();
  return value;
}

function boolArray(value: unknown): boolean[] {
  if (!Array.isArray(value)) return invalid();
  return value.map((v) => bool(v));
}

function intArray(value: unknown): number[] {
  if (!Array.isArray(value)) return invalid();
  return value.map((v) => int(v));
}

function codepoints(value: unknown): number[] {
  const points = intArray(value);
  if (points.some((p) => p < 0 || p > 0x10ffff)) return invalid();
  return points;
}

function compareCodepoints(a: number[], b: number[]): number {
  const n = Math.min(a.length, b.length);
  for (let i = 0; i < n; i += 1) {
    if (a[i] !== b[i]) return a[i] - b[i];
  }
  return a.length - b.length;
}

function stopVerdict(params: Facts): Verdict | null {
  const stop = params.stop;
  if (stop === null || stop === undefined) return null;
  if (typeof stop !== "string" || !stop) return invalid();
  if (stop === "error") {
    const source = params.error_source;
    return typeof source === "string" && source
      ? { action: "raise", source }
      : invalid();
  }
  return { action: stop };
}

function evalVerdict(params: Facts): Verdict {
  const passed = boolArray(params.passed_is_true);
  const dropped = int(params.dropped);
  let judge: number | null = null;
  if (params.judge_state === "value") {
    judge = num(params.judge_score);
  } else if (params.judge_state !== "none") {
    return invalid();
  }
  let verdict: string;
  if (passed.length === 0) {
    verdict = "insufficient_no_deterministic_checks";
  } else if (passed.every((p) => p)) {
    verdict = "pass";
  } else if (passed.some((p) => !p)) {
    verdict = "fail";
  } else {
    verdict = "insufficient_no_deterministic_checks";
  }
  const failed: number[] = [];
  passed.forEach((p, i) => {
    if (!p) failed.push(i);
  });
  return {
    action: "eval",
    verdict,
    failed_indices: failed,
    judge_score: judge,
    judge_is_signal_only: true,
    dropped_cross_space: dropped,
  };
}

function planVerdict(params: Facts): Verdict {
  const sensitive = boolArray(params.sensitive_without_approval);
  const dropped = int(params.dropped);
  const n = sensitive.length;
  const depKnownRaw = params.dep_known;
  if (!Array.isArray(depKnownRaw) || depKnownRaw.length !== n) {
    return invalid();
  }
  const depKnown = depKnownRaw.map((row) => boolArray(row));
  const depIndexRaw = params.dep_indices;
  if (!Array.isArray(depIndexRaw) || depIndexRaw.length !== n) {
    return invalid();
  }
  const depIndices = depIndexRaw.map((row) => intArray(row));
  for (let i = 0; i < n; i += 1) {
    if (depKnown[i].length !== depIndices[i].length) {
      return invalid();
    }
    if (depIndices[i].some((d, j) =>
      depKnown[i][j] ? d < 0 || d >= n : d !== -1)) {
      return invalid();
    }
  }
  const capUsageRaw = params.cap_usage;
  const capValuesRaw = params.cap_values;
  if (!Array.isArray(capUsageRaw) ||
      !Array.isArray(capValuesRaw) ||
      capUsageRaw.length !== capValuesRaw.length) {
    return invalid();
  }
  const capUsage = capUsageRaw.map((v) => num(v));
  const capValues = capValuesRaw.map((v) => num(v));

  const problems: Record<string, unknown>[] = [];
  sensitive.forEach((flag, i) => {
    if (flag) problems.push({ kind: "sensitive", step: i });
  });
  for (let i = 0; i < n; i += 1) {
    depKnown[i].forEach((known, j) => {
      if (!known) {
        problems.push({ kind: "unknown", step: i, dep: j });
      }
    });
  }
  capUsage.forEach((usage, i) => {
    if (usage > capValues[i]) {
      problems.push({ kind: "over_cap", cap: i });
    }
  });
  // Kahn topological order in legacy ready-queue
  // order; leftover nodes imply a cycle.
  const remaining: number[][] = depIndices.map((row, i) =>
    row.filter((_, j) => depKnown[i][j]));
  const ready: number[] = [];
  for (let i = 0; i < n; i += 1) {
    if (remaining[i].length === 0) ready.push(i);
  }
  const order: number[] = [];
  while (ready.length > 0) {
    const node = ready.shift() as number;
    order.push(node);
    for (let s = 0; s < n; s += 1) {
      const at = remaining[s].indexOf(node);
      if (at >= 0) {
        remaining[s].splice(at, 1);
        if (remaining[s].length === 0 &&
            !order.includes(s) && !ready.includes(s)) {
          ready.push(s);
        }
      }
    }
  }
  let topological = order;
  if (order.length !== n) {
    problems.push({ kind: "cycle" });
    topological = [];
  }
  return {
    action: "plan",
    valid: problems.length === 0,
    problems,
    topological_order: topological,
    dropped_cross_space: dropped,
    executed: false,
  };
}

function clarificationVerdict(params: Facts): Verdict {
  const missing = int(params.missing_count);
  if (missing < 0) return invalid();
  const risk = params.risk_kind;
  if (risk !== "low" && risk !== "medium" && risk !== "high") {
    return invalid();
  }
  const reversible = bool(params.reversible_is_true);
  const ambiguity = bool(params.ambiguity_truthy);
  let action: string;
  if (risk === "high" || (missing > 0 && risk === "medium")) {
    action = "ask_with_options_and_recommendation";
  } else if (missing > 0 && reversible && risk === "low") {
    action = "proceed_with_stated_assumption";
  } else if (missing > 0 || ambiguity) {
    action = "ask_with_options_and_recommendation";
  } else {
    action = "proceed";
  }
  return { action: "clarification", clarification_action: action };
}

function conflictVerdict(params: Facts): Verdict {
  const dropped = int(params.dropped);
  const groupsRaw = params.groups;
  if (!Array.isArray(groupsRaw)) return invalid();
  const groups = groupsRaw.map((raw) => {
    const group = asObj(raw);
    const distinct = int(group.distinct_repr_count);
    if (distinct < 0) return invalid();
    const updatedRaw = group.updated_codepoints;
    if (!Array.isArray(updatedRaw)) return invalid();
    return {
      key: codepoints(group.key_codepoints),
      distinct,
      updated: updatedRaw.map((v) => codepoints(v)),
    };
  });
  const sorted = groups.map((_, i) => i).sort((x, y) =>
    compareCodepoints(groups[x].key, groups[y].key));
  const conflicts: Record<string, unknown>[] = [];
  for (const gi of sorted) {
    const group = groups[gi];
    if (group.distinct <= 1) {
      if (group.updated.length !== 0) return invalid();
      continue;
    }
    if (group.updated.length === 0) return invalid();
    let newest = 0;
    for (let i = 1; i < group.updated.length; i += 1) {
      if (compareCodepoints(
        group.updated[i], group.updated[newest]) > 0) {
        newest = i;
      }
    }
    conflicts.push({
      group: gi,
      newest_row: newest,
      auto_resolved: false,
    });
  }
  return {
    action: "conflict",
    conflicts,
    dropped_cross_space: dropped,
  };
}

function gate(params: Facts): Verdict {
  if (params.phase === "space") {
    const stop = stopVerdict(params);
    if (stop) return stop;
    if (params.space_kind === "ok") return { action: "continue" };
    if (params.space_kind === "not_str" ||
        params.space_kind === "blank") {
      return { action: "refuse_space" };
    }
    return invalid();
  }
  if (params.phase !== "body") {
    return fail(
      "unknown_phase",
      `unknown intel evaluate-plan phase: ${String(params.phase)}`,
    );
  }
  const stop = stopVerdict(params);
  if (stop) return stop;
  switch (params.method_kind) {
    case "eval":
      return evalVerdict(params);
    case "plan":
      return planVerdict(params);
    case "clarification":
      return clarificationVerdict(params);
    case "conflict":
      return conflictVerdict(params);
    default:
      return invalid();
  }
}

export interface IntelEvaluatePlanRequest {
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

const METHODS = new Set([
  "eval_verdict", "plan_validate",
  "clarification_policy", "conflict_scan",
]);

export function dispatchIntelEvaluatePlan(
  request: IntelEvaluatePlanRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.intel_evaluate_plan_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail(
      "unknown_method",
      `unknown intel evaluate-plan method: ${String(request.method)}`,
    );
  }
  return gate(params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as IntelEvaluatePlanRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchIntelEvaluatePlan(request),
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
