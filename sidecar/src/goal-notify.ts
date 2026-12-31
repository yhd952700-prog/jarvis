// Goal outcome notification judgement core: failed-subtask
// counting (summary field Python int() parse with fallback
// to counting task rows), real-artifact counting, state
// normalisation and the five-outcome branch selection as a
// deterministic verdict. This core stores nothing and reads
// nothing -- Python keeps the goal text, the artifact paths,
// the needs-artifact text scan (user text never crosses
// IPC; only its boolean verdict does), the notification
// wording and delivery as single truth, and passes typed
// facts only: value kinds, numeric values, the system
// state/status enum strings and presence booleans. Goal
// ids, goal text, artifact paths and credentials never
// cross IPC; wording is refilled locally in Python from
// the outcome kind.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT",
// covered by the repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/tasks/goal_notify.py):
// - The notification rules are JARVIS's own judgement, moved
//   here verbatim so the verdict has ONE authority; the
//   Python copy is deleted. Quirks preserved: a summary
//   failed_tasks that Python int() accepts wins over the
//   task rows (sign, single underscores between digits,
//   Unicode decimal digits, 4300-digit limit, float
//   rounding toward zero, bool counts as 1, negative
//   counts kept); int(float nan) and unparseable values
//   fall back to counting rows whose status string is
//   exactly "failed"; int(float infinity) raised
//   OverflowError uncaught in Python and still does (the
//   verdict carries error="overflow" and Python re-raises
//   it verbatim); an artifact counts when it is a
//   non-blank string, or a dict whose path string form is
//   non-blank and whose exists flag is not exactly False
//   (exists=0 still counts); completed with failures is
//   reported before the missing-artifact branch; any state
//   other than completed/cancelled is "not completed".
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a Space
//   must claim the envelope Space. Calls travel under the
//   global_legacy bucket, which grants nothing (the
//   notification is for the local owner). Sidecar
//   unavailable fails closed in Python: the call raises
//   and no notification verdict is fabricated (the notify
//   face then sends nothing, by its own contract).

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class GoalNotifyCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "GoalNotifyCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new GoalNotifyCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): Array<unknown> {
  return Array.isArray(value) ? value : [];
}

// Typed fact for one Python value: kind distinguishes the
// Python types the old judgement distinguished (bool is an
// int subclass, float is not), value carries the payload
// (decimal string for int, JSON number or inf/-inf/nan tag
// for float, raw string for the system enum/count fields).
interface Fact {
  kind: string;
  value: unknown;
  truthy: boolean;
  stripNonempty: boolean;
}

function asFact(raw: unknown): Fact {
  const obj = asObj(raw);
  return {
    kind: typeof obj.kind === "string" ? obj.kind : "other",
    value: obj.value,
    truthy: obj.truthy === true,
    stripNonempty: obj.strip_nonempty === true,
  };
}

const PY_WHITESPACE = new Set([
  " ", "\t", "\n", "\v", "\f", "\r", "\u001c", "\u001d", "\u001e",
  "\u001f", "\u0085", "\u00a0", "\u1680", "\u2000", "\u2001", "\u2002",
  "\u2003", "\u2004", "\u2005", "\u2006", "\u2007", "\u2008", "\u2009",
  "\u200a", "\u2028", "\u2029", "\u202f", "\u205f", "\u3000",
]);

// Unicode decimal-digit block starts (category Nd, digit
// zero of each block), matching Python int() acceptance.
const ND_ZERO_STARTS: ReadonlyArray<number> = [
  0x30, 0x660, 0x6f0, 0x7c0, 0x966, 0x9e6, 0xa66, 0xae6, 0xb66, 0xbe6,
  0xc66, 0xce6, 0xd66, 0xde6, 0xe50, 0xed0, 0xf20, 0x1040, 0x1090,
  0x17e0, 0x1810, 0x1946, 0x19d0, 0x1a80, 0x1a90, 0x1b50, 0x1bb0,
  0x1c40, 0x1c50, 0xa620, 0xa8d0, 0xa900, 0xa9d0, 0xa9f0, 0xaa50,
  0xabf0, 0xff10, 0x104a0, 0x10d30, 0x11066, 0x110f0, 0x11136,
  0x111d0, 0x112f0, 0x11450, 0x114d0, 0x11650, 0x116c0, 0x11730,
  0x118e0, 0x11950, 0x11c50, 0x11d50, 0x11da0, 0x11f50, 0x16a60,
  0x16ac0, 0x16b50, 0x1d7ce, 0x1d7d8, 0x1d7e2, 0x1d7ec, 0x1d7f6,
  0x1e140, 0x1e2f0, 0x1e4f0, 0x1e950, 0x1fbf0,
];

function ndDigit(ch: string): number | null {
  const cp = ch.codePointAt(0);
  if (cp === undefined) return null;
  for (const start of ND_ZERO_STARTS) {
    if (cp >= start && cp <= start + 9) return cp - start;
  }
  return null;
}

// Python int(str), exact: strip, optional sign, decimal
// digits with single underscores strictly between digits,
// 4300-digit conversion limit. Null when Python would
// raise ValueError (the old code then fell back to rows).
function parsePythonIntExact(raw: string): bigint | null {
  const chars = Array.from(raw);
  let lo = 0;
  let hi = chars.length;
  while (lo < hi && PY_WHITESPACE.has(chars[lo])) lo += 1;
  while (hi > lo && PY_WHITESPACE.has(chars[hi - 1])) hi -= 1;
  if (lo >= hi) return null;
  let sign = 1n;
  if (chars[lo] === "+" || chars[lo] === "-") {
    sign = chars[lo] === "-" ? -1n : 1n;
    lo += 1;
  }
  if (lo >= hi) return null;
  let digits = 0;
  let value = 0n;
  let prevDigit = false;
  for (let i = lo; i < hi; i += 1) {
    const ch = chars[i];
    if (ch === "_") {
      if (!prevDigit || i + 1 >= hi || ndDigit(chars[i + 1]) === null) {
        return null;
      }
      prevDigit = false;
      continue;
    }
    const digit = ndDigit(ch);
    if (digit === null) return null;
    digits += 1;
    if (digits > 4300) return null;
    value = value * 10n + BigInt(digit);
    prevDigit = true;
  }
  if (!prevDigit) return null;
  return sign * value;
}

// Python str(value or "").strip().lower() reduced to what
// the branch selection can observe: equality with the
// ASCII outcomes "completed"/"cancelled". A falsy value
// normalises to ""; a truthy non-string's str() form can
// only equal an outcome through a custom __str__, which
// JSON-origin entries cannot carry, so it never matches.
function normalisedState(fact: Fact): string {
  if (!fact.truthy) return "";
  if (fact.kind !== "string" || typeof fact.value !== "string") {
    return "\u0000other";
  }
  const chars = Array.from(fact.value);
  let lo = 0;
  let hi = chars.length;
  while (lo < hi && PY_WHITESPACE.has(chars[lo])) lo += 1;
  while (hi > lo && PY_WHITESPACE.has(chars[hi - 1])) hi -= 1;
  return chars
    .slice(lo, hi)
    .map((ch) => (ch >= "A" && ch <= "Z" ? ch.toLowerCase() : ch))
    .join("");
}

function countFailedRows(tasks: Obj): bigint {
  if (tasks.kind !== "list") return 0n;
  let count = 0n;
  for (const item of asList(tasks.items)) {
    const row = asObj(item);
    if (row.is_dict !== true) continue;
    const status = asFact(row.status);
    // Python: str(item.get("status") or "") == "failed".
    if (status.kind === "string" && status.value === "failed") {
      count += 1n;
    }
  }
  return count;
}

// Returns the failed count, or "overflow" for the
// int(float infinity) case Python let propagate.
function failedTaskCount(params: Obj): bigint | "overflow" {
  const raw = asFact(params.failed_raw);
  if (raw.kind === "missing" || raw.kind === "null") {
    return countFailedRows(asObj(params.tasks));
  }
  if (raw.kind === "bool") return raw.value === true ? 1n : 0n;
  if (raw.kind === "int" && typeof raw.value === "string") {
    try {
      return BigInt(raw.value);
    } catch {
      return countFailedRows(asObj(params.tasks));
    }
  }
  if (raw.kind === "float") {
    if (raw.value === "inf" || raw.value === "-inf") return "overflow";
    if (raw.value === "nan") return countFailedRows(asObj(params.tasks));
    if (typeof raw.value === "number") {
      // Python int(float) rounds toward zero; the exact
      // integer value of the double is preserved by BigInt.
      return BigInt(Math.trunc(raw.value));
    }
    return countFailedRows(asObj(params.tasks));
  }
  if (raw.kind === "string" && typeof raw.value === "string") {
    const parsed = parsePythonIntExact(raw.value);
    return parsed ?? countFailedRows(asObj(params.tasks));
  }
  // list/dict/other: Python int() raised TypeError, caught.
  return countFailedRows(asObj(params.tasks));
}

function artifactCount(params: Obj): number {
  const artifacts = asObj(params.artifacts);
  if (artifacts.kind !== "list") return 0;
  let count = 0;
  for (const item of asList(artifacts.items)) {
    const row = asObj(item);
    if (row.kind === "string") {
      if (row.strip_nonempty === true) count += 1;
    } else if (row.kind === "dict") {
      const path = asFact(row.path);
      // Python: str(item.get("path") or "").strip() non-empty.
      // A truthy non-string's str() form is non-blank for
      // every JSON-origin value; a falsy one becomes "".
      const pathNonempty =
        path.kind === "string" ? path.stripNonempty : path.truthy;
      const exists = asFact(row.exists);
      const existsNotFalse = !(exists.kind === "bool" && exists.value === false);
      if (pathNonempty && existsNotFalse) count += 1;
    }
  }
  return count;
}

function classify(params: Obj): Record<string, unknown> {
  const failed = failedTaskCount(params);
  if (failed === "overflow") {
    return {
      outcome: null,
      failed_tasks: null,
      artifact_count: artifactCount(params),
      error: "overflow",
    };
  }
  const artifacts = artifactCount(params);
  const state = normalisedState(asFact(params.state));
  const needsArtifact = params.needs_artifact === true;
  let outcome: string;
  if (state === "completed") {
    if (failed > 0n) outcome = "completed_with_failures";
    else if (needsArtifact && artifacts === 0) {
      outcome = "completed_no_artifact";
    } else outcome = "completed";
  } else if (state === "cancelled") {
    outcome = "stopped";
  } else {
    outcome = "not_completed";
  }
  return {
    outcome,
    failed_tasks: failed.toString(),
    artifact_count: artifacts,
    error: null,
  };
}

export interface GoalNotifyRequest {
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

export function dispatchGoalNotify(
  request: GoalNotifyRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.goal_notify_space_id);
  switch (request.method) {
    case "classify":
      return classify(params);
    default:
      return fail(
        "unknown_method",
        `unknown goal notify method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as GoalNotifyRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchGoalNotify(request),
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
