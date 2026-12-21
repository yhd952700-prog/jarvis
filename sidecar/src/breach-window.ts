// Breach window core: the breach notification judgement
// (deadline derivation -- an unset deadline, the Python
// 0.0 sentinel including False and -0.0, computes as
// detected_at plus the framework notification window,
// GDPR 72 hours / HIPAA 60 days as declared by the record
// class; an explicitly given deadline is kept untouched;
// and window membership -- an unknown breach is outside
// the window, a known breach is inside only while
// now < notification_deadline, strictly) as deterministic
// verdicts. This core stores nothing and reads nothing --
// Python keeps the breach records and manager tables
// (breach ids, descriptions, data/PHI categories, subject
// counts, officer/assessor text, notification state) as
// single truth and passes typed facts only: detected_at /
// notification_deadline / window_seconds / now as numeric
// facts and a found boolean. Breach ids, descriptions,
// categories, counts and officer text never cross IPC.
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
// src/compliance/breach.py): the rules are JARVIS's own
// judgement, moved here verbatim so breach notification
// deadlines have ONE authority; the Python copy is
// deleted. Quirks preserved: the unset sentinel is
// Python == 0.0, so False and -0.0 also trigger the
// derivation while True, nan, inf and any non-numeric
// deadline are kept as-is (the adapter keeps the original
// value locally, only the use_computed verdict crosses
// back); bool detected_at/window count as 1/0 and
// nan/inf arithmetic follows Python float semantics (a
// non-finite computed deadline returns as the string
// "nan" / "inf" / "-inf" because JSON cannot carry it,
// the adapter converts back); a non-numeric detected_at
// or window refuses instead of fabricating a deadline
// (Python raised TypeError); window membership is
// strict, exactly at the deadline the window is closed,
// and a nan deadline is never within; an unknown breach
// is outside even before the deadline fact is read
// (Python returned False on lookup miss). Sidecar
// unavailable fails closed in Python: record construction
// and window queries raise instead of fabricating a
// deadline or an all-clear.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// breach-window judgement is process-global judgement
// over already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class BreachWindowCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "BreachWindowCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new BreachWindowCoreError(reason, message, params);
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

// Python `deadline == 0.0`: 0, -0.0 and False trigger the
// derivation; True, nan, inf and non-numeric values do not.
function isUnsetSentinel(raw: unknown): boolean {
  const fact = asObj(raw);
  if (typeof fact.value === "number") return fact.value === 0;
  if (typeof fact.bool === "boolean") return fact.bool === false;
  return false;
}

function encodeComputed(value: number): number | string {
  if (Number.isNaN(value)) return "nan";
  if (value === Number.POSITIVE_INFINITY) return "inf";
  if (value === Number.NEGATIVE_INFINITY) return "-inf";
  return value;
}

function deadlineVerdict(params: Obj): Record<string, unknown> {
  if (!isUnsetSentinel(params.notification_deadline)) {
    return { use_computed: false, notification_deadline: null };
  }
  const computed =
    numFact(params.detected_at) + numFact(params.window_seconds);
  return {
    use_computed: true,
    notification_deadline: encodeComputed(computed),
  };
}

function windowVerdict(params: Obj): Record<string, unknown> {
  if (!boolFact(params, "found")) return { within: false };
  const within =
    numFact(params.now) < numFact(params.notification_deadline);
  return { within };
}

export interface BreachWindowRequest {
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

export function dispatchBreachWindow(
  request: BreachWindowRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.breach_window_space_id);
  switch (request.method) {
    case "deadline":
      return deadlineVerdict(params);
    case "window":
      return windowVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown breach window method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as BreachWindowRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchBreachWindow(request),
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
