// Self-upgrade state core: the self-upgrade state-machine
// judgement (the twelve known states and the six transient
// states; crash recovery -- a snapshot left in a transient
// state counts one failure; failure increments the
// consecutive-failure counter and locks at the cap, LOCKED
// at or past it, FAILED below, with the journal event name
// following the verdict; success lands DONE with the
// counter cleared; unlock requires a stated reason and
// lands IDLE cleared; enter refuses an unknown state and
// only overwrites last_error when a detail is present) as
// deterministic verdicts. This core stores nothing and
// reads nothing -- Python keeps snapshot persistence,
// history, journal and known-good records (attempt ids,
// last-error/detail/reason text, history entries, paths)
// as single truth and passes typed facts only: the state
// enum string, consecutive-failure and cap numeric facts,
// detail/reason presence booleans. Attempt ids, error /
// detail / reason text, history and paths never cross IPC.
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
// src/selfupgrade/state.py): the rules are JARVIS's own
// judgement, moved here verbatim so self-upgrade state
// transitions have ONE authority; the Python copy is
// deleted. Quirks preserved: crash recovery only fires
// for the six transient states (an unknown or terminal
// state on disk is left untouched, no failure counted);
// the lock comparison is >=, so a counter already past
// the cap, or a cap of 0, locks on the next failure;
// bool counters count as 1/0 and nan never reaches the
// cap (Python float semantics; a non-finite counter
// returns as the string "nan" / "inf" / "-inf" because
// JSON cannot carry it, the adapter converts back); a
// non-numeric counter or cap refuses instead of
// fabricating a state (Python raised TypeError); a
// non-string hashable state is never known or transient,
// an unhashable state refuses on recovery (Python set
// membership raised TypeError) but simply fails enter
// validation (Python tuple membership); unlock without a
// reason is invalid, the adapter raises the original
// ValueError locally. Sidecar unavailable fails closed in
// Python: transitions and recovery raise instead of
// fabricating a state.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// self-upgrade state judgement is process-global
// judgement over already-read facts, so calls travel
// under the global_legacy envelope bucket; the signed
// envelope Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SelfupgradeStateCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SelfupgradeStateCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SelfupgradeStateCoreError(reason, message, params);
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

// Numeric fact: {value: finite number}, {special:
// "nan" | "inf" | "-inf"}, {bool: bool} or {other: true}
// (any non-numeric Python value, content never crosses).
// Python float semantics apply: bool is 1/0.
function numFact(raw: unknown): number {
  const fact = asObj(raw);
  if (typeof fact.value === "number" && Number.isFinite(fact.value)) {
    return fact.value;
  }
  if (typeof fact.bool === "boolean") return fact.bool ? 1 : 0;
  if (fact.special === "nan") return Number.NaN;
  if (fact.special === "inf") return Number.POSITIVE_INFINITY;
  if (fact.special === "-inf") return Number.NEGATIVE_INFINITY;
  return fail("invalid_fact", "numeric fact is malformed");
}

function encodeCounter(value: number): number | string {
  if (Number.isNaN(value)) return "nan";
  if (value === Number.POSITIVE_INFINITY) return "inf";
  if (value === Number.NEGATIVE_INFINITY) return "-inf";
  return value;
}

const STATES = new Set([
  "IDLE",
  "REQUESTED",
  "PREFLIGHT",
  "GATES",
  "PACKAGE",
  "INSTALL",
  "SMOKE",
  "DONE",
  "ROLLED_BACK",
  "FAILED",
  "LOCKED",
  "BLOCKED_ENV",
]);

const TRANSIENT = new Set([
  "REQUESTED",
  "PREFLIGHT",
  "GATES",
  "PACKAGE",
  "INSTALL",
  "SMOKE",
]);

// State fact: {kind: "text", text}, {kind: "other"} (any
// other hashable Python value) or {kind: "unhashable"}.
function stateText(raw: unknown): string | null {
  const fact = asObj(raw);
  return fact.kind === "text" && typeof fact.text === "string"
    ? fact.text
    : null;
}

function failureVerdict(params: Obj): Record<string, unknown> {
  const failures = numFact(params.consecutive_failures) + 1;
  const locked = failures >= numFact(params.max_consecutive_failures);
  return {
    state: locked ? "LOCKED" : "FAILED",
    consecutive_failures: encodeCounter(failures),
    event: locked ? "locked" : "failure",
  };
}

function recoverVerdict(params: Obj): Record<string, unknown> {
  const fact = asObj(params.state);
  if (fact.kind === "unhashable") {
    return fail("invalid_fact", "state fact is malformed");
  }
  const state = stateText(params.state);
  if (state === null || !TRANSIENT.has(state)) {
    return { recovered: false, state: null, consecutive_failures: null };
  }
  const verdict = failureVerdict(params);
  return {
    recovered: true,
    state: verdict.state,
    consecutive_failures: verdict.consecutive_failures,
  };
}

function enterVerdict(params: Obj): Record<string, unknown> {
  const state = stateText(params.state);
  const valid = state !== null && STATES.has(state);
  return { valid, set_last_error: valid && boolFact(params, "detail_present") };
}

function unlockVerdict(params: Obj): Record<string, unknown> {
  if (!boolFact(params, "reason_present")) {
    return { valid: false, state: null, consecutive_failures: null, event: null };
  }
  return {
    valid: true,
    state: "IDLE",
    consecutive_failures: 0,
    event: "unlock",
  };
}

export interface SelfupgradeStateRequest {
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

export function dispatchSelfupgradeState(
  request: SelfupgradeStateRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.selfupgrade_state_space_id);
  switch (request.method) {
    case "recover":
      return recoverVerdict(params);
    case "enter":
      return enterVerdict(params);
    case "success":
      return { state: "DONE", consecutive_failures: 0, event: "success" };
    case "failure":
      return failureVerdict(params);
    case "unlock":
      return unlockVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown selfupgrade state method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SelfupgradeStateRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSelfupgradeState(request),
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
