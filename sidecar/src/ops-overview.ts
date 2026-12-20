// Ops overview core: the layer-0 four numbers and the
// aggregated pending-inbox de-duplication judgement for
// the ops console, as deterministic verdicts. This core
// stores nothing and reads nothing -- Python keeps the
// data sources (pump status, usage rows, pending buckets,
// audit events) and every item id/title/bot id as single
// truth, and passes typed facts only: numeric value
// facts for the running count and token fields, is-today
// booleans, the system outcome/event-type strings, bucket
// counts, and identity-encoded inbox id codes with their
// bucket kind. Item ids, titles, bot ids, usage actors,
// audit principals and credentials never cross IPC.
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
// src/ai/ops_console.py layer0/inbox_view):
// - The rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the Python
//   copy is deleted. Quirks preserved: int(value or 0)
//   conversion for running/token fields (falsy is 0, bool
//   is 1, float rounds toward zero, numeric strings parse with
//   Python int(str) rules, infinity/nan/unparseable and
//   truthy non-numeric values report the Python error
//   name, running evaluated before tokens); a today row
//   counts total_tokens when truthy else
//   tokens_in+tokens_out; today outputs count audit
//   events with outcome success/allow/allowed excluding
//   state_change, falling back to the today usage-row
//   count only when there are no audit events at all;
//   pending approvals sum workflow+gate only (probation
//   excluded); inbox de-duplicates within each bucket by
//   id first, then across gate/probation by id (workflow
//   ids never suppress gate/probation and vice versa),
//   preserving workflow, gate, probation order. Counts
//   return as decimal strings so big integers survive.
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a
//   Space must claim the envelope Space. Calls travel
//   under the global_legacy bucket, which grants nothing
//   (the overview is for the local owner). Sidecar
//   unavailable fails closed in Python: the call raises,
//   no overview verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class OpsOverviewCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OpsOverviewCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OpsOverviewCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

interface Fact {
  kind: string;
  value: unknown;
  truthy: boolean;
}

function asFact(raw: unknown): Fact {
  const obj = asObj(raw);
  return {
    kind: typeof obj.kind === "string" ? obj.kind : "other",
    value: obj.value,
    truthy: obj.truthy === true,
  };
}

const PY_WHITESPACE = new Set([
  " ", "\t", "\n", "\v", "\f", "\r", "\u001c", "\u001d", "\u001e",
  "\u001f", "\u0085", "\u00a0", "\u1680", "\u2000", "\u2001", "\u2002",
  "\u2003", "\u2004", "\u2005", "\u2006", "\u2007", "\u2008", "\u2009",
  "\u200a", "\u2028", "\u2029", "\u202f", "\u205f", "\u3000",
]);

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
// 4300-digit conversion limit.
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

// Python int(value or 0): falsy short-circuits to 0 before
// any conversion; the error name is what the old outer
// except recorded as error:<name>.
function pyIntOrZero(fact: Fact): bigint | string {
  if (!fact.truthy) return 0n;
  if (fact.kind === "bool") return 1n;
  if (fact.kind === "int" && typeof fact.value === "string") {
    try {
      return BigInt(fact.value);
    } catch {
      return "ValueError";
    }
  }
  if (fact.kind === "float") {
    if (fact.value === "inf" || fact.value === "-inf") return "OverflowError";
    if (fact.value === "nan") return "ValueError";
    if (typeof fact.value === "number") return BigInt(Math.trunc(fact.value));
    return "ValueError";
  }
  if (fact.kind === "string" && typeof fact.value === "string") {
    return parsePythonIntExact(fact.value) ?? "ValueError";
  }
  if (fact.kind === "bytes" && typeof fact.value === "string") {
    // Python int(bytes): ASCII digits/whitespace only --
    // the Unicode whitespace/digit acceptance of int(str)
    // does not apply (latin-1 carrier from the adapter).
    if (/[^\x00-\x7f]/.test(fact.value)) return "ValueError";
    const ascii = fact.value.replace(/[\u0085\u00a0]/g, "\u0000");
    return parsePythonIntExact(ascii) ?? "ValueError";
  }
  return "TypeError";
}


function layer0(params: Obj): Record<string, unknown> {
  const err = (error: string) => ({
    running_bots: "0",
    today_outputs: "0",
    today_tokens: "0",
    pending_approvals: "0",
    error,
  });
  const running = pyIntOrZero(asFact(params.running));
  if (typeof running === "string") return err(running);
  const rows = Array.isArray(params.rows) ? params.rows : [];
  let todayTokens = 0n;
  let todayRows = 0;
  for (const raw of rows) {
    const row = asObj(raw);
    if (row.is_today !== true) continue;
    todayRows += 1;
    const total = asFact(row.total);
    if (total.truthy) {
      const value = pyIntOrZero(total);
      if (typeof value === "string") return err(value);
      todayTokens += value;
    } else {
      const tin = pyIntOrZero(asFact(row.tokens_in));
      if (typeof tin === "string") return err(tin);
      const tout = pyIntOrZero(asFact(row.tokens_out));
      if (typeof tout === "string") return err(tout);
      todayTokens += tin + tout;
    }
  }
  const events = Array.isArray(params.events) ? params.events : [];
  let outputs = 0;
  for (const raw of events) {
    const event = asObj(raw);
    if (event.is_today !== true) continue;
    const outcome = typeof event.outcome === "string" ? event.outcome : "";
    if (
      (outcome === "success" || outcome === "allow" ||
        outcome === "allowed") &&
      event.event_type !== "state_change"
    ) {
      outputs += 1;
    }
  }
  if (!events.length) outputs = todayRows;
  const counts = asObj(params.pending_counts);
  const num = (v: unknown) =>
    typeof v === "number" && Number.isFinite(v) ? Math.trunc(v) : 0;
  const pending = num(counts.workflow) + num(counts.gate);
  return {
    running_bots: running.toString(),
    today_outputs: String(outputs),
    today_tokens: todayTokens.toString(),
    pending_approvals: String(pending),
    error: null,
  };
}

function inbox(params: Obj): Record<string, unknown> {
  const entries = Array.isArray(params.entries) ? params.entries : [];
  // Within-bucket de-duplication by id, bucket order as given
  // (the adapter flattens workflow, gate, probation).
  const seenByKind = new Map<string, Set<unknown>>();
  const firstPass: number[] = [];
  entries.forEach((raw, index) => {
    const entry = asObj(raw);
    const kind = typeof entry.kind === "string" ? entry.kind : "";
    let seen = seenByKind.get(kind);
    if (!seen) {
      seen = new Set();
      seenByKind.set(kind, seen);
    }
    if (seen.has(entry.id_code)) return;
    seen.add(entry.id_code);
    firstPass.push(index);
  });
  // Gate and probation describe the same underlying approvals;
  // de-duplicate by id across those two buckets only.
  const seenIds = new Set<unknown>();
  const kept: number[] = [];
  for (const index of firstPass) {
    const entry = asObj(entries[index]);
    const shared = entry.kind === "gate" || entry.kind === "probation";
    if (shared && seenIds.has(entry.id_code)) continue;
    if (shared) seenIds.add(entry.id_code);
    kept.push(index);
  }
  return { kept };
}

export interface OpsOverviewRequest {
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

export function dispatchOpsOverview(
  request: OpsOverviewRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.ops_overview_space_id);
  switch (request.method) {
    case "layer0":
      return layer0(params);
    case "inbox":
      return inbox(params);
    default:
      return fail(
        "unknown_method",
        `unknown ops overview method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OpsOverviewRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOpsOverview(request),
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
