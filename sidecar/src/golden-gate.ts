// Golden gate core: the golden-regression gate
// normalisation judgement (bool verdict, empty/unknown
// shape fail-closed, no-baseline registered-unverified
// allow, blocked before allowed=False, last-run blocked
// before last-run passed, baseline derivation
// baseline_set -> has_baseline -> baseline presence ->
// baseline_score presence, baseline-set-without-a-pass
// fail-closed, passed/allowed fallthrough, unknown last)
// as a deterministic verdict. This core stores nothing and
// reads nothing -- Python keeps the golden ledger, the
// status provider, shape extraction, detail/reason text
// and context as single truth and passes typed facts only:
// raw-kind enum, state/status enum strings, tri-state
// flags and presence booleans. Detail/reason free text,
// scores, timestamps, case names and credentials never
// cross IPC; the verdict carries a reason_code and a
// use_detail flag, and Python renders the exact message
// (substituting its local detail text when use_detail).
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
// src/evaluation/golden_gate.py): the normalisation rules
// are JARVIS's own judgement, moved here verbatim so the
// golden gate has ONE authority; the Python copy is
// deleted. Quirks preserved: a no-baseline state (or an
// explicitly unset baseline) allows but registers
// unverified, even when blocked=True (the ledger's
// bootstrap shape); baseline_score=None means no baseline
// while a present baseline_score key with a value means
// baseline set; blocked is judged before allowed=False;
// a last run whose state is blocked rejects even when its
// passed flag is true; baseline set + not blocked + a
// last score/run timestamp counts as passed; baseline set
// with no pass evidence fails closed; with no baseline
// evidence a passed/allowed flag still passes, otherwise
// unknown fails closed.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// gate judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space. Sidecar unavailable fails closed
// in Python: the gate returns unknown/blocked, never a
// fabricated passed or no-baseline verdict.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class GoldenGateCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "GoldenGateCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new GoldenGateCoreError(reason, message, params);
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

// Tri-state fact: true / false / null (absent or None in
// the Python status shape). Anything else is null, which
// the judgement treats exactly like the deleted Python
// _truthy() returning None.
function triFact(params: Obj, key: string): boolean | null {
  const value = params[key];
  return value === true ? true : value === false ? false : null;
}

function stringFact(params: Obj, key: string): string {
  const value = params[key];
  return typeof value === "string" ? value : "";
}

const NO_BASELINE_STATES = new Set([
  "no_baseline",
  "no-baseline",
  "not_set",
  "unset",
  "none",
  "empty",
  "not_established",
]);
const BLOCKED_STATES = new Set([
  "blocked",
  "regressed",
  "regression",
  "failed",
  "fail",
  "below_baseline",
  "dropped",
]);
const PASSED_STATES = new Set([
  "passed",
  "pass",
  "ok",
  "green",
  "within_baseline",
]);

interface Verdict {
  allowed: boolean;
  state: string;
  reason_code: string;
  use_detail: boolean;
  baseline_set: boolean;
  blocked: boolean;
}

function verdict(
  allowed: boolean,
  state: string,
  reasonCode: string,
  useDetail: boolean,
  baselineSet: boolean,
  blocked: boolean,
): Verdict {
  return {
    allowed,
    state,
    reason_code: reasonCode,
    use_detail: useDetail,
    baseline_set: baselineSet,
    blocked,
  };
}

function normalizeVerdict(params: Obj): Record<string, unknown> {
  const rawKind = stringFact(params, "raw_kind");
  if (rawKind === "bool_true") {
    return { ...verdict(true, "passed", "bool_passed", false, true, false) };
  }
  if (rawKind === "bool_false") {
    return { ...verdict(false, "blocked", "bool_blocked", false, true, true) };
  }
  if (rawKind !== "data") {
    return {
      ...verdict(false, "unknown", "unknown_shape", false, false, false),
    };
  }

  const state = stringFact(params, "state");
  let baselineSet = triFact(params, "baseline_set");
  if (baselineSet === null) baselineSet = triFact(params, "has_baseline");
  if (baselineSet === null && boolFact(params, "baseline_present")) {
    baselineSet = true;
  }
  if (baselineSet === null && boolFact(params, "baseline_score_key_present")) {
    baselineSet = boolFact(params, "baseline_score_nonnull");
  }

  if (NO_BASELINE_STATES.has(state) || baselineSet === false) {
    return {
      ...verdict(true, "no_baseline", "no_baseline", true, false, false),
    };
  }

  let blocked = triFact(params, "blocked");
  if (blocked === null) blocked = triFact(params, "is_blocked");
  if (blocked === true || BLOCKED_STATES.has(state)) {
    return { ...verdict(false, "blocked", "blocked", true, true, true) };
  }

  let allowed = triFact(params, "allowed");
  if (allowed === null) allowed = triFact(params, "ok");
  if (allowed === false) {
    return {
      ...verdict(
        false,
        "blocked",
        "not_allowed",
        true,
        baselineSet === true,
        true,
      ),
    };
  }

  let lastPassed: boolean | null = null;
  if (boolFact(params, "last_is_dict")) {
    lastPassed = triFact(params, "last_passed");
    if (lastPassed === null && boolFact(params, "last_blocked_truthy")) {
      lastPassed = false;
    }
    const lastState = stringFact(params, "last_state");
    if (BLOCKED_STATES.has(lastState)) {
      return {
        ...verdict(false, "blocked", "last_blocked", true, true, true),
      };
    }
    if (lastPassed === null && PASSED_STATES.has(lastState)) {
      lastPassed = true;
    }
  }

  let passed = triFact(params, "passed");
  if (passed === null) passed = lastPassed;
  if (passed === null && PASSED_STATES.has(state)) passed = true;
  if (
    passed === null &&
    blocked === false &&
    baselineSet === true &&
    (boolFact(params, "last_score_nonnull") ||
      boolFact(params, "last_run_at_nonnull"))
  ) {
    passed = true;
  }

  if (baselineSet === true) {
    if (passed === true) {
      return { ...verdict(true, "passed", "passed", true, true, false) };
    }
    return {
      ...verdict(false, "blocked", "baseline_no_pass", true, true, true),
    };
  }
  if (passed === true || allowed === true) {
    return {
      ...verdict(
        true,
        "passed",
        "gate_passed",
        true,
        baselineSet === true,
        false,
      ),
    };
  }
  return { ...verdict(false, "unknown", "unknown", true, false, false) };
}

export interface GoldenGateRequest {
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

export function dispatchGoldenGate(
  request: GoldenGateRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.golden_gate_space_id);
  switch (request.method) {
    case "normalize":
      return normalizeVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown golden gate method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as GoldenGateRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchGoldenGate(request),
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
