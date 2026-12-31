// Required-name clean judgement core: the
// deterministic verdicts behind
// src/common/name_clean.py -- the empty-after-
// strip decision, the length-limit decision,
// the control-character gate, and the error-
// text selection with its precedence (empty
// beats too-long beats control). The former
// Python judgement is deleted; this core is
// the ONE authority. It stores nothing and
// reads nothing -- Python keeps the text
// probes (str coercion, strip, iteration) as
// the data plane, passing typed facts only
// (empty boolean, stripped length, limit
// numeric encoding, minimum codepoint, probe
// error sources); the name text and the label
// never cross, the error text is refilled
// locally from the verdict returned here. A
// probe exception is re-raised locally from
// the source this core selects in the old
// evaluation order. A core outage fails
// closed and no name verdict is fabricated.
// Cold path only: employee/binding create and
// rename, never a per-row or per-request loop.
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
// judgement): the rules are JARVIS's own
// required-name contract, moved here verbatim.
// Quirks preserved: the value is coerced with
// str(value or "") before stripping, so None /
// 0 / False / "" are empty while 123 cleans to
// "123"; the limit comparison is strict
// greater-than, so a name exactly at the limit
// passes; a float limit keeps Python semantics
// (NaN never too long, -inf always too long);
// the control gate only runs when the caller
// binds reject_control, and only codepoints
// below 32 count (DEL 127 passes); empty beats
// too-long beats control. Narrowing registered:
// non-standard operands (evil bool/str/strip/
// len/iteration probes, str subclasses, non-
// numeric limit objects) keep their Python
// probes locally in the old order and this core
// selects the error source / verdict for the
// extracted facts -- a non-numeric limit's
// comparison result crosses as a probed boolean
// fact because only Python can evaluate it; the
// control scan reads the whole stripped text to
// extract the minimum codepoint where the old
// any() stopped at the first control character,
// so evil-iterator side effects after a control
// character may differ, but a control character
// seen before a scan error still wins over that
// error exactly as any() returning True did.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (name-cleaning rules
// are owner-global; Space binding lives in the
// gateway/employees layer and no Space data
// crosses); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class NameCleanCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "NameCleanCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new NameCleanCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function raiseSource(source: unknown): Verdict {
  return { action: "raise", source: String(source) };
}

function gateOp(params: Record<string, unknown>): Verdict {
  const errorSource = params.error_source;
  if (errorSource === "text_probe" || errorSource === "empty_probe") {
    return raiseSource(errorSource);
  }
  if (params.is_empty === true) return { action: "empty" };
  if (errorSource) return raiseSource(errorSource);
  let overLimit: boolean;
  if (typeof params.over_limit_fact === "boolean") {
    overLimit = params.over_limit_fact;
  } else if (params.limit_kind === "float") {
    const limitValue = String(params.limit_value);
    if (limitValue === "nan" || limitValue === "inf") {
      overLimit = false;
    } else if (limitValue === "-inf") {
      overLimit = true;
    } else {
      overLimit = Number(params.length) > Number(limitValue);
    }
  } else {
    // Int limits cross as decimal strings so a limit
    // beyond float precision still compares exactly.
    overLimit =
      BigInt(Math.trunc(Number(params.length))) >
      BigInt(String(params.limit_value ?? "0"));
  }
  return overLimit ? { action: "too_long" } : { action: "proceed" };
}

function controlOp(params: Record<string, unknown>): Verdict {
  const errorSource = params.error_source;
  if (errorSource === "reject_probe") return raiseSource(errorSource);
  if (params.reject_control !== true) return { action: "ok" };
  const minOrd = params.min_ord;
  if (typeof minOrd === "number" && minOrd < 32) {
    return { action: "control" };
  }
  if (errorSource) return raiseSource(errorSource);
  return { action: "ok" };
}

export interface NameCleanRequest {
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

export function dispatchNameClean(
  request: NameCleanRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.name_clean_space_id);
  switch (request.method) {
    case "name_clean_judgement":
      switch (params.phase) {
        case "gate":
          return gateOp(params);
        case "control":
          return controlOp(params);
        default:
          return fail(
            "bad_phase",
            `unknown name clean phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown name clean method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as NameCleanRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchNameClean(request) }),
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
