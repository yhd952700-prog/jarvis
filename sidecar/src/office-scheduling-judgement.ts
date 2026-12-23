// Office-scheduling judgement core: the
// deterministic verdicts behind
// src/office/scheduling.py -- find_conflicts
// (candidate window plus buffer against same-Space
// events, cross-Space events invisible, overlap
// list sorted by event start) and find_free_slots
// (stepped candidate scan over a window, each
// candidate judged by the same conflict rule).
// The former Python judgement is deleted; this
// core is the ONE authority. It stores nothing and
// reads nothing -- Python keeps the probes as the
// data plane, staged in the legacy order (space
// gate, aware-datetime gates, window order, buffer
// gate, then per event owner/start/end/order/
// overlap probes; free-slot positivity, event
// materialisation, duration conversion, then per
// candidate slot gate and a full conflict pass)
// and extracting typed facts only: probe outcomes
// and exact instant microseconds (aware instants
// normalised by the adapter's utcoffset probe,
// naive-effective wall microseconds otherwise).
// Event ids/titles, owner strings and payload text
// never cross IPC; ids/titles and error text are
// rendered locally. A core outage fails closed:
// no verdict is fabricated either way. Cold path
// only: the office API scheduling endpoints, never
// a render or request loop.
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
// source was not checked out or copied. (The
// scheduling design references in the Python
// module header -- Cal.com AGPL/ee and
// Easy!Appointments GPL -- are design references
// only; no code from either is used here.)
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own office
// scheduling guard, moved here verbatim. Quirks
// preserved: cross-Space events are skipped
// before their start/end are probed; an event
// with no end is a zero-length instant at its
// start; overlap is strict on both sides after
// buffering (touching the buffered edge is not a
// conflict); the buffer is validated only when a
// conflict pass actually runs (a free-slot window
// too small for the duration never validates the
// buffer); a duration that rounds to a zero
// timedelta makes every candidate window invalid;
// probe errors captured by the adapter raise only
// where legacy raised them, in legacy order.
// Narrowing registered: each datetime's
// utcoffset is probed once per comparison phase
// by the adapter and reduced to exact instant
// microseconds, so a tzinfo whose utcoffset
// changes between legacy's repeated comparisons
// (or a datetime subclass overriding field access
// or arithmetic) is not reproduced; owner/space
// identity is the exact stored string value.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// caller's real Space envelope (an invalid Space
// claim travels under global_legacy so this core
// refuses it); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class OfficeSchedulingCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OfficeSchedulingCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OfficeSchedulingCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(params: Record<string, unknown>): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts",
      "office scheduling error_source is not a string",
    );
  }
  return value;
}

function boolFact(
  params: Record<string, unknown>,
  key: string,
): boolean | null {
  const value = params[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts",
      `office scheduling fact ${key} is not a boolean`,
    );
  }
  return value;
}

function needBool(
  params: Record<string, unknown>,
  key: string,
): boolean {
  const value = boolFact(params, key);
  if (value === null) {
    return fail(
      "bad_facts",
      `office scheduling fact ${key} is missing`,
    );
  }
  return value;
}

const INT = /^-?(0|[1-9][0-9]*)$/;

// An instant fact: effective awareness (utcoffset
// present) plus exact microseconds -- UTC instant
// when aware, wall microseconds when the tzinfo
// reports no offset (legacy then compares it as
// naive, and mixing the two is a TypeError).
interface Instant {
  aware: boolean;
  us: bigint;
}

function instantFact(
  params: Record<string, unknown>,
  key: string,
): Instant {
  const obj = asObj(params[key]);
  if (typeof obj.aware !== "boolean") {
    return fail(
      "bad_facts",
      `office scheduling fact ${key} has no awareness`,
    );
  }
  if (typeof obj.us !== "string" || !INT.test(obj.us)) {
    return fail(
      "bad_facts",
      `office scheduling fact ${key} is not microseconds`,
    );
  }
  return { aware: obj.aware, us: BigInt(obj.us) };
}

// Legacy aware/naive comparison: mixed awareness
// is a TypeError, otherwise exact microsecond
// order. Returns -1/0/1, or null for the mix.
function compareInstants(a: Instant, b: Instant): number | null {
  if (a.aware !== b.aware) return null;
  return a.us < b.us ? -1 : a.us > b.us ? 1 : 0;
}


// Same-object comparison: legacy compares a
// datetime with itself without probing utcoffset;
// the adapter reports identity and the order is
// exactly equal.
function sameObject(params: Record<string, unknown>): boolean {
  return boolFact(params, "same_object") === true;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

// Shared space gate: the adapter probed the
// legacy str/strip coercion; this core decides
// the refusal.
function spacePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const kind = params.space_kind;
  if (kind === "ok") return { action: "proceed" };
  if (kind === "blank") return { action: "refuse_space" };
  return fail(
    "bad_facts",
    `office scheduling space_kind is unknown: ${String(kind)}`,
  );
}

const AWARE_FIELDS = new Set([
  "start",
  "end",
  "event.start",
  "event.end",
]);

function awarePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const field = params.field;
  if (typeof field !== "string" || !AWARE_FIELDS.has(field)) {
    return fail(
      "bad_facts",
      `office scheduling aware field is unknown: ${String(field)}`,
    );
  }
  const kind = params.kind;
  if (kind === "aware") return { action: "proceed" };
  if (kind === "not_datetime" || kind === "tz_none") {
    return { action: "refuse_aware", field };
  }
  return fail(
    "bad_facts",
    `office scheduling aware kind is unknown: ${String(kind)}`,
  );
}

function judge(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  switch (phase) {
    case "space":
      return spacePhase(params);
    case "aware":
      return awarePhase(params);
    case "raise": {
      const source = errorSource(params);
      if (source === null) {
        return fail(
          "bad_facts",
          "office scheduling raise phase has no source",
        );
      }
      return raiseVerdict(source);
    }
    case "window_compare": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const cmp = sameObject(params)
        ? 0
        : compareInstants(
            instantFact(params, "start"),
            instantFact(params, "end"),
          );
      if (cmp === null) return { action: "type_error" };
      // Legacy: end <= start refuses.
      return cmp >= 0
        ? { action: "refuse_window" }
        : { action: "proceed" };
    }
    case "buffer_gate": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "neg")
        ? { action: "refuse_buffer" }
        : { action: "proceed" };
    }
    case "events_gate": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return { action: "proceed" };
    }
    case "owner_gate": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "matches")
        ? { action: "proceed" }
        : { action: "skip_event" };
    }
    case "event_order": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const cmp = sameObject(params)
        ? 0
        : compareInstants(
            instantFact(params, "end"),
            instantFact(params, "start"),
          );
      if (cmp === null) return { action: "type_error" };
      // Legacy: event end < start refuses; equal
      // (zero-length) passes.
      return cmp < 0
        ? { action: "refuse_event_order" }
        : { action: "proceed" };
    }
    case "overlap_first": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const cmp = sameObject(params)
        ? 0
        : compareInstants(
            instantFact(params, "ev_start"),
            instantFact(params, "end_plus_buf"),
          );
      if (cmp === null) return { action: "type_error" };
      // Legacy: ev_start < end + buf, strict.
      return cmp < 0
        ? { action: "overlap_first_true" }
        : { action: "no_conflict" };
    }
    case "overlap_second": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const cmp = sameObject(params)
        ? 0
        : compareInstants(
            instantFact(params, "start_minus_buf"),
            instantFact(params, "ev_end"),
          );
      if (cmp === null) return { action: "type_error" };
      // Legacy: start - buf < ev_end, strict.
      return cmp < 0
        ? { action: "conflict" }
        : { action: "no_conflict" };
    }
    case "sort_conflicts": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const raw = params.starts;
      if (!Array.isArray(raw)) {
        return fail(
          "bad_facts",
          "office scheduling fact starts is not a list",
        );
      }
      const starts = raw.map((_, i) =>
        instantFact({ [`s${i}`]: raw[i] }, `s${i}`),
      );
      // Legacy sorted() by event start, stable for
      // equal instants. All conflict starts share
      // the window's awareness (both overlap
      // comparisons passed), so no mix can reach
      // the sort; refuse a mixed fact set anyway.
      for (const item of starts) {
        if (item.aware !== starts[0].aware) {
          return { action: "type_error" };
        }
      }
      const order = starts
        .map((item, index) => ({ us: item.us, index }))
        .sort((a, b) =>
          a.us < b.us ? -1 : a.us > b.us ? 1 : a.index - b.index,
        )
        .map((item) => item.index);
      return { action: "sorted", order };
    }
    case "positivity": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const bad =
        boolFact(params, "duration_nonpos") === true ||
        boolFact(params, "step_nonpos") === true ||
        boolFact(params, "limit_nonpos") === true;
      return bad
        ? { action: "refuse_positive" }
        : { action: "proceed" };
    }
    case "slot_gate_first": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const cmp = sameObject(params)
        ? 0
        : compareInstants(
            instantFact(params, "cursor_end"),
            instantFact(params, "window_end"),
          );
      if (cmp === null) return { action: "type_error" };
      // Legacy: cursor + duration <= window_end.
      return cmp <= 0
        ? { action: "check_limit" }
        : { action: "stop" };
    }
    case "slot_gate_second": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "limit_ok")
        ? { action: "enter" }
        : { action: "stop" };
    }
    default:
      return fail(
        "bad_facts",
        `unknown office scheduling phase: ${String(phase)}`,
      );
  }
}

export interface OfficeSchedulingRequest {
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

export function dispatchOfficeScheduling(
  request: OfficeSchedulingRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.office_scheduling_space_id);
  switch (request.method) {
    case "find_conflicts":
    case "find_free_slots":
      return judge(params);
    default:
      return fail(
        "unknown_method",
        `unknown office scheduling method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OfficeSchedulingRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOfficeScheduling(request),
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
