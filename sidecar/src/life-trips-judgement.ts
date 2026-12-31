// Life trips judgement core: the deterministic
// verdicts behind src/life/trips.py --
// create_trip Space / date-window / title /
// destination gates, add_item currency-before-
// Space / kind-set / time-window / cost gates,
// trip_summary day count, per-currency cost
// ordering, outside-window and conflict selection
// and unbooked count, list_trips count;
// booking_placed is always False (planning only,
// booking spend stays Hughes-confirmed). The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python keeps the probes
// (_common coercions, Decimal, sorting
// comparisons) and the JSON store execution as
// the data plane, staged in the legacy order and
// extracting typed facts only: outcome enums,
// comparison/truthiness booleans, probe error
// stages, currency codepoints and indices. Space,
// title, destination and booked_ref text and
// exception text never cross IPC; values and
// error text are rendered locally. A core outage
// fails closed: no verdict is fabricated either
// way. Production caller: gateway/life_api trip
// endpoints.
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
// judgement): the rules are JARVIS's own trip
// guard, moved here verbatim. Quirks preserved:
// add_item checks currency before Space; text is
// stripped before the empty gate and silently
// sliced to its limit (title 200, destination and
// booked_ref 100, never refused for length); the
// date text is sliced to ten characters before
// parsing; a same-day window and a zero-length
// item are allowed (only strictly-before refuses);
// conflicts need strict overlap (touching ends do
// not conflict); costs group per currency with no
// invented exchange rate; probe errors captured
// by the adapter raise only where legacy raised
// them, in legacy order.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: calls travel under the caller's
// real Space envelope; an invalid Space claim
// travels under global_legacy so this core, not
// a local copy, refuses it with the legacy error.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class LifeTripsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "LifeTripsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new LifeTripsCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;

const KINDS = new Set(["transport", "stay", "activity"]);
const TITLE_LIMIT = 200;
const SHORT_LIMIT = 100;

function asObj(value: unknown): Facts {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Facts)
    : {};
}

function invalid(): never {
  return fail("invalid_facts", "life trips facts carry no verdict");
}

function probeError(facts: Facts): Verdict | null {
  if (facts.outcome !== "error") return null;
  const stage = facts.error_stage;
  return typeof stage === "string" && stage
    ? { action: "raise", source: stage }
    : invalid();
}

function boolGate(
  facts: Facts,
  key: string,
  whenTrue: Verdict,
  whenFalse: Verdict,
): Verdict {
  const error = probeError(facts);
  if (error) return error;
  if (facts[key] === true) return whenTrue;
  if (facts[key] === false) return whenFalse;
  return invalid();
}

function boolArray(value: unknown): boolean[] {
  if (!Array.isArray(value) ||
      value.some((v) => typeof v !== "boolean")) return invalid();
  return value as boolean[];
}

function compareCodepoints(a: number[], b: number[]): number {
  const n = Math.min(a.length, b.length);
  for (let i = 0; i < n; i += 1) {
    if (a[i] !== b[i]) return a[i] - b[i];
  }
  return a.length - b.length;
}

function summaryVerdict(params: Facts): Verdict {
  const error = probeError(params);
  if (error) return error;
  const diff = params.day_diff;
  if (typeof diff !== "number" || !Number.isInteger(diff)) {
    return invalid();
  }
  const before = boolArray(params.outside_before);
  const after = boolArray(params.outside_after);
  const booked = boolArray(params.booked_truthy);
  const beginBeforeEnd = params.conflict_begin_before_end;
  const startBeforeFinish = params.conflict_start_before_finish;
  if (!Array.isArray(beginBeforeEnd) ||
      !Array.isArray(startBeforeFinish) ||
      beginBeforeEnd.length !== before.length ||
      startBeforeFinish.length !== before.length ||
      after.length !== before.length ||
      booked.length !== before.length) return invalid();
  const outside: number[] = [];
  for (let i = 0; i < before.length; i += 1) {
    if (before[i] || after[i]) outside.push(i);
  }
  const conflicts: number[][] = [];
  for (let i = 0; i < before.length; i += 1) {
    const rowA = boolArray(beginBeforeEnd[i]);
    const rowB = boolArray(startBeforeFinish[i]);
    for (let j = i + 1; j < before.length; j += 1) {
      if (rowA[j] && rowB[j]) conflicts.push([i, j]);
    }
  }
  const currencies = params.currency_codepoints;
  if (!Array.isArray(currencies) || currencies.some(
    (c) => !Array.isArray(c) ||
      c.some((n) => typeof n !== "number" || !Number.isInteger(n)),
  )) return invalid();
  const order = currencies.map((_, i) => i).sort((x, y) =>
    compareCodepoints(
      currencies[x] as number[], currencies[y] as number[]));
  return {
    action: "summary",
    days: diff + 1,
    outside_indices: outside,
    conflict_pairs: conflicts,
    unbooked: booked.filter((b) => !b).length,
    currency_order: order,
    booking_placed: false,
  };
}

function gate(params: Facts): Verdict {
  switch (params.phase) {
    case "space":
      return boolGate(params, "empty",
        { action: "refuse_space" }, { action: "proceed" });
    case "currency": {
      const error = probeError(params);
      if (error) return error;
      if (params.length_ok === true && params.alpha === true) {
        return { action: "proceed" };
      }
      if (typeof params.length_ok === "boolean" &&
          typeof params.alpha === "boolean") {
        return { action: "refuse_currency" };
      }
      return invalid();
    }
    case "day":
    case "dt": {
      const error = probeError(params);
      if (error) return error;
      if (params.outcome === "ok") return { action: "proceed" };
      if (params.outcome === "invalid") {
        return { action: "refuse_parse" };
      }
      return invalid();
    }
    case "window":
      return boolGate(params, "before",
        { action: "refuse_window" }, { action: "proceed" });
    case "text":
      return boolGate(params, "empty",
        { action: "refuse_text", limit: TITLE_LIMIT },
        { action: "proceed", limit: TITLE_LIMIT });
    case "slice": {
      const error = probeError(params);
      return error ?? { action: "proceed", limit: SHORT_LIMIT };
    }
    case "kind": {
      const error = probeError(params);
      if (error) return error;
      if (params.kind_is_str === true) {
        return typeof params.kind === "string" && KINDS.has(params.kind)
          ? { action: "proceed" }
          : { action: "refuse_kind" };
      }
      return boolGate(params, "member",
        { action: "proceed" }, { action: "refuse_kind" });
    }
    case "money": {
      const error = probeError(params);
      if (error) return error;
      if (params.outcome === "invalid") {
        return { action: "refuse_money" };
      }
      if (params.outcome !== "ok" ||
          typeof params.negative !== "boolean" ||
          typeof params.zero !== "boolean" ||
          typeof params.allow_zero !== "boolean") return invalid();
      return params.negative ||
          (params.zero && !params.allow_zero)
        ? { action: "refuse_money" }
        : { action: "proceed" };
    }
    case "find":
      return boolGate(params, "found",
        { action: "proceed" }, { action: "refuse_find" });
    case "probe": {
      const error = probeError(params);
      return error ?? { action: "proceed" };
    }
    case "summary":
      return summaryVerdict(params);
    case "list": {
      const error = probeError(params);
      if (error) return error;
      const count = params.row_count;
      if (typeof count !== "number" ||
          !Number.isInteger(count) || count < 0) return invalid();
      return { action: "list", count, booking_placed: false };
    }
    default:
      return fail(
        "unknown_phase",
        `unknown life trips phase: ${String(params.phase)}`,
      );
  }
}

export interface LifeTripsRequest {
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
  "create_trip", "add_item", "trip_summary", "list_trips",
]);

export function dispatchLifeTrips(
  request: LifeTripsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.life_trips_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail(
      "unknown_method",
      `unknown life trips method: ${String(request.method)}`,
    );
  }
  return gate(params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as LifeTripsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchLifeTrips(request),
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
