// Task priority judgement core: the deterministic
// verdicts behind src/common/task_priority.py --
// normalize (None/bool gate, numeric tiers >=9/7/4,
// text four tiers plus urgent/normal aliases, the
// two strict error shapes), effective_priority
// (base fallback to medium, created truthiness
// gate, now source selection, float conversion
// order, max(0, wait) clamp, 4-hour aging
// floor-division promotion capped at critical)
// and priority_sort_key (negated effective rank,
// epoch-or-inf selection, tie text selection).
// The former Python judgement is deleted; this
// core is the ONE authority. It stores nothing and
// reads nothing -- Python keeps the exported
// constants, the clock, and the SQL ordering
// mirrors (task_ledger / local_scheduler data-plane
// ordering), passing typed facts only (kind,
// conversion outcomes, truthiness probes, numeric
// facts, normalized priority word); the tie id
// text and the raw value repr never cross, they
// are refilled locally. A probe exception is
// re-raised locally from the source this core
// selects in the old evaluation order (the adapter
// executes the phase steps this core returns, one
// verdict per step, so later probes never run
// after an earlier rejection). Cold path (task
// create / claim / list ordering); a core outage
// fails closed and no priority verdict is
// fabricated.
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
// (carried over from the deleted Python judgement):
// the rules are JARVIS's own judgement, moved here
// verbatim. Quirks preserved: bool is unknown, not
// numeric; NaN numeric falls to low (every >=
// comparison false); strict unknown text carries
// the alias suffix, strict None/bool does not;
// falsy created_at (None/0/"") skips aging whole;
// max(0.0, NaN wait) is 0.0; an infinite wait
// floor-divides to NaN in Python, so int() raises
// ValueError; sort epoch is inf for falsy created.
// Narrowing registered: non-standard operands
// (evil __float__/__str__/__bool__/isinstance
// probes) keep their Python probes locally and
// this core selects the error source / verdict for
// the extracted facts; the normalized priority
// word crosses as a typed fact like the reminder
// switch word before it.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (priority tiers are
// owner-global; no Space data crosses); a payload
// claiming a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class TaskPriorityCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "TaskPriorityCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new TaskPriorityCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const PRIORITIES = ["low", "medium", "high", "critical"];
const ALIASES: Record<string, string> = {
  urgent: "critical",
  normal: "medium",
};
const DEFAULT_PRIORITY = "medium";
const AGING_PROMOTION_SECONDS = 4 * 3600;

function factNumber(fact: Record<string, unknown>): number {
  if (fact.special === "nan") return NaN;
  if (fact.special === "inf") return Infinity;
  if (fact.special === "-inf") return -Infinity;
  const value = fact.value as number;
  return fact.neg_zero === true ? -0 : value;
}

function normalizeOp(params: Record<string, unknown>): Verdict {
  if (params.kind === "none_bool") {
    return { action: "probe_strict", variant: "plain" };
  }
  if (params.kind === "number") {
    const fact = asObj(params.fact);
    if (fact.error) return { action: "raise", source: "float" };
    const number = factNumber(fact);
    if (number >= 9) return { action: "value", value: "critical" };
    if (number >= 7) return { action: "value", value: "high" };
    if (number >= 4) return { action: "value", value: "medium" };
    return { action: "value", value: "low" };
  }
  if (params.kind === "text") {
    if (params.text_error) return { action: "raise", source: "text" };
    const text = String(params.normalized ?? "");
    if (PRIORITIES.includes(text)) return { action: "value", value: text };
    if (text in ALIASES) return { action: "value", value: ALIASES[text] };
    return { action: "probe_strict", variant: "alias" };
  }
  return fail("bad_kind", `unknown normalize kind: ${String(params.kind)}`);
}

function normalizeStrictOp(params: Record<string, unknown>): Verdict {
  if (params.strict_error) return { action: "raise", source: "strict" };
  if (params.strict === true) {
    return {
      action: "raise_unknown",
      alias_suffix: params.variant === "alias",
    };
  }
  return { action: "value", value: null };
}

// CPython float floor-division (floatobject.c
// float_floor_div): fmod-based, so inf // x is NaN
// and boundary quotients match Python exactly.
function pyFloatFloorDiv(x: number, y: number): number {
  if (!Number.isFinite(x)) return NaN;
  const mod = x % y;
  const div = (x - mod) / y;
  let floordiv: number;
  if (div) {
    floordiv = Math.floor(div);
    if (div - floordiv > 0.5) floordiv += 1;
  } else {
    floordiv = x / y < 0 ? -0 : 0;
  }
  return floordiv;
}

function effectiveOp(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  if (phase === "base") {
    const normalized = params.normalized;
    const base = typeof normalized === "string" && normalized
      ? normalized
      : DEFAULT_PRIORITY;
    return { action: "probe_created", base };
  }
  const base = String(params.base ?? DEFAULT_PRIORITY);
  if (phase === "created") {
    const created = asObj(params.created);
    if (created.error) return { action: "raise", source: "created_bool" };
    if (created.truthy !== true) return { action: "done", value: base };
    return { action: "probe_now", base };
  }
  if (phase === "now") {
    const nowFact = asObj(params.now_fact);
    if (nowFact.error) return { action: "raise", source: "now_float" };
    return { action: "probe_created_float", base, now_fact: nowFact };
  }
  if (phase === "aging") {
    const createdFact = asObj(params.created_fact);
    if (createdFact.error) {
      return { action: "raise", source: "created_float" };
    }
    const now = factNumber(asObj(params.now_fact));
    const created = factNumber(createdFact);
    const diff = now - created;
    // Python max(0.0, diff): NaN diff keeps 0.0.
    const wait = diff > 0 ? diff : 0;
    const promotions = pyFloatFloorDiv(wait, AGING_PROMOTION_SECONDS);
    // Python int(promotions): NaN (infinite wait)
    // raises ValueError; finite huge promotions cap.
    if (Number.isNaN(promotions)) return { action: "raise_nan_int" };
    const rank = PRIORITIES.indexOf(base);
    const promoted = promotions > PRIORITIES.length
      ? PRIORITIES.length - 1
      : Math.min(PRIORITIES.length - 1, rank + Math.trunc(promotions));
    return { action: "done", value: PRIORITIES[promoted] };
  }
  return fail("bad_phase", `unknown effective phase: ${String(phase)}`);
}

function sortKeyOp(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  if (phase === "effective") {
    const rank = PRIORITIES.indexOf(String(params.effective ?? ""));
    return { action: "probe_created", neg_rank: -rank };
  }
  const negRank = params.neg_rank as number;
  if (phase === "created") {
    const created = asObj(params.created);
    if (created.error) return { action: "raise", source: "created_bool" };
    if (created.truthy !== true) {
      return {
        action: "probe_tie", neg_rank: negRank, epoch: { special: "inf" },
      };
    }
    return { action: "probe_epoch", neg_rank: negRank };
  }
  if (phase === "epoch") {
    const epochFact = asObj(params.epoch_fact);
    if (epochFact.error) return { action: "raise", source: "epoch_float" };
    return { action: "probe_tie", neg_rank: negRank, epoch: epochFact };
  }
  if (phase === "tie") {
    const tie = asObj(params.tie);
    if (tie.error === "bool") return { action: "raise", source: "tie_bool" };
    if (tie.error === "str") return { action: "raise", source: "tie_str" };
    return { action: "done", neg_rank: negRank, epoch: params.epoch };
  }
  return fail("bad_phase", `unknown sort_key phase: ${String(phase)}`);
}

export interface TaskPriorityRequest {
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

export function dispatchTaskPriority(
  request: TaskPriorityRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.task_priority_space_id);
  switch (request.method) {
    case "normalize":
      return normalizeOp(params);
    case "normalize_strict":
      return normalizeStrictOp(params);
    case "effective":
      return effectiveOp(params);
    case "sort_key":
      return sortKeyOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown task priority method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as TaskPriorityRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchTaskPriority(request),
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
