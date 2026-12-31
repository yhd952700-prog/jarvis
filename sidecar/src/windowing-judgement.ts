// Sliding window judgement core: the deterministic
// verdicts behind src/common/windowing.py --
// window size and step must be positive integers
// (bool/float/string/zero/negative refused at the
// call site, never deferred to iteration), the
// input must be an iterable sequence (None/bytes/
// bytearray/mapping/non-iterable refused, strings
// window by character), and only complete windows
// are produced (a short tail is never padded or
// guessed; None elements in a complete window pass
// through). The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// probes staged in the old order, extracting typed
// facts only: kind tags, less-than-one booleans,
// probe error sources and the size/step integer
// strings. Elements, text and records never cross
// IPC and are refilled locally; the more-itertools
// windowed execution stays Python probe/executor
// work. A core outage fails closed: no verdict is
// fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python probes and the windowed execution stay
// Python; only their typed facts enter IPC.
// Quirks preserved: validation is immediate at
// the call site in size, step, input-kind,
// iterability order (an invalid size never probes
// step or the input, an invalid input kind never
// probes iterability), generator inputs stream
// lazily, and the complete-window plan suppresses
// fillvalue-padded tail windows.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: sliding window calls carry no Space of
// their own and travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class WindowingCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "WindowingCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new WindowingCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(
  params: Record<string, unknown>,
): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts", "sliding window error_source is not a name");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function judgePositiveInt(
  phase: string,
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const kind = params.kind;
  if (kind !== "bool" && kind !== "int" && kind !== "other") {
    return fail(
      "bad_facts", `sliding window ${phase} kind fact missing`);
  }
  if (kind !== "int") {
    return { action: `raise_${phase}` };
  }
  const ltOne = params.lt_one;
  if (typeof ltOne !== "boolean") {
    return fail(
      "bad_facts", `sliding window ${phase} lt_one is not boolean`);
  }
  if (ltOne) {
    return { action: `raise_${phase}` };
  }
  return { action: "continue" };
}

function judgeItems(
  params: Record<string, unknown>,
): Verdict {
  const kind = params.kind;
  if (kind !== "none" && kind !== "bytes" && kind !== "bytearray"
      && kind !== "dict" && kind !== "other") {
    return fail(
      "bad_facts", "sliding window items kind fact missing");
  }
  if (kind !== "other") {
    return { action: "raise_items" };
  }
  return { action: "continue" };
}

function judgeIter(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const outcome = params.outcome;
  if (outcome === "type_error") {
    return { action: "raise_not_iterable" };
  }
  if (outcome !== "ok") {
    return fail(
      "bad_facts", "sliding window iter outcome fact missing");
  }
  return { action: "continue" };
}

function judgePlan(
  params: Record<string, unknown>,
): Verdict {
  for (const key of ["size", "step"]) {
    const text = params[key];
    // The positive-integer gate already decided in
    // the size/step phases via the less-than-one
    // probe; the plan only checks the integer shape
    // so a lying comparison keeps the executor's
    // legacy iteration-time error.
    if (typeof text !== "string" || !/^-?\d+$/.test(text)) {
      return fail(
        "bad_facts",
        `sliding window ${key} fact is not an integer`);
    }
  }
  // Complete windows only: the executor suppresses
  // every fillvalue-padded tail window; element
  // values (including None) never decide this.
  return {
    action: "plan",
    size: params.size,
    step: params.step,
    complete_only: true,
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "windowing") {
    return fail(
      "unknown_method",
      `unknown sliding window method: ${method}`);
  }
  switch (params.phase) {
    case "size":
    case "step":
      return judgePositiveInt(String(params.phase), params);
    case "items":
      return judgeItems(params);
    case "iter":
      return judgeIter(params);
    case "plan":
      return judgePlan(params);
    default:
      return fail(
        "unknown_phase",
        `unknown sliding window phase: ${String(params.phase)}`);
  }
}

export interface WindowingRequest {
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

export function dispatchWindowing(
  request: WindowingRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.windowing_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as WindowingRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchWindowing(request),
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
