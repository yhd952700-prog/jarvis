// ISO-time judgement core: the deterministic
// verdicts behind src/common/iso_time.py -- the
// parse gate (non-str TypeError form, empty-string
// ValueError form, parse-failure propagation), the
// order-key gate (non-str / empty / ValueError
// parse failure collapse to the oldest key, naive
// stamps as UTC), and the or-none gates (coerced
// empty / ValueError parse failure collapse to
// None, optional UTC stamping of naive values).
// The former Python judgement is deleted; this
// core is the ONE authority. It stores nothing and
// reads nothing -- Python keeps the probes
// (isinstance, strip emptiness, the dateutil
// isoparse attempt, tzinfo presence, truthiness /
// str() coercion, in the old order, staged so a
// failing gate never probes later operands) as the
// data plane, passing typed facts only (booleans
// and the probe error kind/source); the timestamp
// text, the parsed datetime, the epoch value and
// exception text never cross IPC and are refilled
// locally. A probe exception is re-raised locally
// from the source this core selects in the old
// evaluation order. A core outage fails closed
// and no ISO-time verdict is fabricated. Cold path
// only: a few judgements per timestamp read, never
// a per-byte loop.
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
// judgement): the rules are JARVIS's own ISO8601
// contract, moved here verbatim. Quirks
// preserved: naive input stays naive on the parse
// path (no timezone is stamped there); the order
// key treats naive as UTC and collapses every
// unparseable value to the oldest key; or-none
// coerces through str(value or "") so 0/False/[]
// are empty, while a truthy non-string is parsed
// from its str() form; only ValueError parse
// failures collapse -- other probe exceptions
// propagate. Narrowing registered: str subclass
// strip hooks and evil truthiness/str() probes
// keep their Python probes locally in the old
// order; this core selects the error source /
// verdict form for the extracted facts; dateutil
// isoparse stays the Python-side parsing probe.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (ISO-time rules are
// owner-global and no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class IsoTimeCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "IsoTimeCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new IsoTimeCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function raiseProbe(params: Record<string, unknown>): Verdict | null {
  if (params.error_source) {
    return { action: "raise", source: String(params.error_source) };
  }
  return null;
}

function parseGate(params: Record<string, unknown>): Verdict {
  const raised = raiseProbe(params);
  if (raised) return raised;
  if (params.is_str !== true) return { action: "error_type" };
  if (params.stripped_empty === true) {
    return { action: "error_empty" };
  }
  if (params.parse_error_kind && params.parse_error_kind !== "none") {
    return { action: "raise_parse" };
  }
  return { action: "parsed", stamp_utc: false };
}

function orderKeyGate(params: Record<string, unknown>): Verdict {
  const raised = raiseProbe(params);
  if (raised) return raised;
  if (params.is_str !== true) return { action: "oldest" };
  if (params.stripped_empty === true) return { action: "oldest" };
  if (params.parse_error_kind === "value") {
    return { action: "oldest" };
  }
  if (params.parse_error_kind && params.parse_error_kind !== "none") {
    return { action: "raise_parse" };
  }
  return {
    action: "epoch",
    stamp_utc: params.has_tz !== true,
  };
}

function orNoneGate(params: Record<string, unknown>): Verdict {
  const raised = raiseProbe(params);
  if (raised) return raised;
  if (params.coerced_empty === true) return { action: "none" };
  if (params.parse_error_kind === "value") {
    return { action: "none" };
  }
  if (params.parse_error_kind && params.parse_error_kind !== "none") {
    return { action: "raise_parse" };
  }
  return {
    action: "value",
    stamp_utc: params.want_utc === true && params.has_tz !== true,
  };
}

export interface IsoTimeRequest {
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

export function dispatchIsoTime(
  request: IsoTimeRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.iso_time_space_id);
  switch (request.method) {
    case "iso_time_judgement":
      switch (params.phase) {
        case "parse":
          return parseGate(params);
        case "order_key":
          return orderKeyGate(params);
        case "or_none":
          return orNoneGate(params);
        default:
          return fail(
            "bad_phase",
            `unknown iso time phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown iso time method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as IsoTimeRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchIsoTime(request),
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
