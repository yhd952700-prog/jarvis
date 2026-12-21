// Alert rule core: the metric alert-rule judgement
// (threshold operator truth table gt/gte/lt/lte/eq/ne with
// unknown operator -> null, the enabled gate, and the
// batch transition judgement -- missing metric skips with
// no auto-resolve, a new breach dispatches and enters
// history, a sustained breach only refreshes, a recovered
// / disabled / unknown-operator rule auto-resolves only
// when a store is present and the alert was firing) as
// deterministic verdicts. This core stores nothing and
// reads nothing -- Python keeps the rule registry, the
// alert construction (name, metric name, message text,
// tags), the alert store and notification dispatch as
// single truth and passes typed facts only: operator
// enum string, numeric threshold/current facts (finite
// value or a nan/inf special marker, so Python float
// comparison semantics survive JSON), and enabled /
// metric-present / already-firing / store-present
// booleans. Rule ids, names, metric names, message text,
// tags, receivers and credentials never cross IPC.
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
// src/observability/alerts/models.py): the rules are
// JARVIS's own judgement, moved here verbatim so alert
// evaluation has ONE authority; the Python copy is
// deleted. Quirks preserved: the operator match is exact
// and case-sensitive ("GT" / " gt" are unknown and never
// fire); an unknown operator, a disabled rule and a
// recovered metric all take the same not-triggered path,
// so a firing alert auto-resolves when its rule is
// disabled or its operator becomes unknown; a missing
// metric skips the rule entirely and never auto-resolves
// a firing alert; auto-resolve requires the store to be
// present; NaN comparisons keep Python semantics (every
// operator false except ne). Sidecar unavailable fails
// closed in Python: no alert is fabricated and no
// recovery is fabricated (the batch returns empty and
// firing state is left untouched).
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// alert judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class AlertRuleCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "AlertRuleCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new AlertRuleCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function boolFact(params: Obj, key: string): boolean {
  return params[key] === true;
}

function stringFact(params: Obj, key: string): string {
  const value = params[key];
  return typeof value === "string" ? value : "";
}

// Numeric fact: {value: finite number} or
// {special: "nan" | "inf" | "-inf"}. Anything else is a
// malformed fact and refuses (fail closed), never a
// guessed comparison.
function numFact(params: Obj, key: string): number {
  const raw = asObj(params[key]);
  if (typeof raw.value === "number" && Number.isFinite(raw.value)) {
    return raw.value;
  }
  if (raw.special === "nan") return Number.NaN;
  if (raw.special === "inf") return Number.POSITIVE_INFINITY;
  if (raw.special === "-inf") return Number.NEGATIVE_INFINITY;
  return fail("invalid_fact", `numeric fact ${key} is malformed`);
}

// The deleted Python AlertThreshold.check truth table,
// verbatim: unknown operator -> null (never fires).
function checkTriggered(params: Obj): boolean | null {
  const operator = stringFact(params, "operator");
  const threshold = numFact(params, "threshold");
  const current = numFact(params, "current");
  switch (operator) {
    case "gt":
      return current > threshold;
    case "gte":
      return current >= threshold;
    case "lt":
      return current < threshold;
    case "lte":
      return current <= threshold;
    case "eq":
      return current === threshold;
    case "ne":
      return current !== threshold;
    default:
      return null;
  }
}

function evaluateVerdict(params: Obj): Record<string, unknown> {
  if (!boolFact(params, "enabled")) {
    return { triggered: false, reason_code: "disabled" };
  }
  const triggered = checkTriggered(params);
  if (triggered === null) {
    return { triggered: false, reason_code: "unknown_operator" };
  }
  return {
    triggered,
    reason_code: triggered ? "triggered" : "not_triggered",
  };
}

function batchVerdict(params: Obj): Record<string, unknown> {
  const rules = Array.isArray(params.rules) ? params.rules : [];
  const verdicts = rules.map((raw) => {
    const rule = asObj(raw);
    if (!boolFact(rule, "metric_present")) {
      return {
        outcome: "skip_missing",
        triggered: null,
        reason_code: "metric_missing",
        dispatch: false,
        history: false,
        resolve: false,
      };
    }
    const evaluated = evaluateVerdict(rule);
    const alreadyFiring = boolFact(rule, "already_firing");
    if (evaluated.triggered === true) {
      return alreadyFiring
        ? {
            outcome: "refresh_firing",
            triggered: true,
            reason_code: evaluated.reason_code,
            dispatch: false,
            history: false,
            resolve: false,
          }
        : {
            outcome: "new_firing",
            triggered: true,
            reason_code: evaluated.reason_code,
            dispatch: true,
            history: true,
            resolve: false,
          };
    }
    const resolve = boolFact(rule, "store_present") && alreadyFiring;
    return {
      outcome: resolve ? "auto_resolve" : "idle",
      triggered: false,
      reason_code: evaluated.reason_code,
      dispatch: false,
      history: false,
      resolve,
    };
  });
  return { verdicts };
}

export interface AlertRuleRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchAlertRule(
  request: AlertRuleRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.alert_rule_space_id);
  switch (request.method) {
    case "check":
      return { triggered: checkTriggered(params) };
    case "evaluate":
      return evaluateVerdict(params);
    case "evaluate_batch":
      return batchVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown alert rule method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AlertRuleRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchAlertRule(request),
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
