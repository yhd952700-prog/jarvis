// Text decode judgement core: the deterministic
// verdicts behind src/common/text_decode.py --
// empty input returns empty, a UTF-16 BOM forces
// strict utf-16, strict utf-8-sig wins next,
// charset-normalizer detection is trusted only
// for samples of at least 32 bytes whose chaos
// is at most 0.1, GB18030 is the legacy fallback,
// and anything else fails closed. The former
// Python judgement is deleted; this core is the
// ONE authority. It stores nothing and reads
// nothing -- Python probes staged in the old
// order, extracting typed facts only:
// truthiness/startswith booleans, decode
// success/error-kind facts, sample length and
// the chaos comparison boolean. Raw bytes,
// decoded text and the detected encoding name
// never cross IPC and are refilled locally;
// charset-normalizer detection and every codec
// decode stay Python probe/executor work. A core
// outage fails closed: no verdict is fabricated.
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
// Python truthiness/startswith/comparison probes
// and codec/detector execution stay Python; only
// their typed facts enter IPC. Quirks preserved:
// falsy input (None included) returns empty
// before any type gate; the UTF-16LE BOM probe
// short-circuits the BE probe; a BOM decode
// failure refuses instead of falling through to
// detection; only UnicodeDecodeError falls
// through the utf-8-sig and GB18030 stages, and
// only UnicodeDecodeError/LookupError fall
// through the detected-encoding stage; short
// samples never reach detection.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: text decode calls carry no Space of their
// own and travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class TextDecodeCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "TextDecodeCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new TextDecodeCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function nullableBoolFact(
  fact: Record<string, unknown>, key: string,
): boolean | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `text decode fact ${key} is not boolean`);
  }
  return value;
}

function errorSource(
  params: Record<string, unknown>,
): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts", "text decode error_source is not a name");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function judgeEmpty(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const empty = nullableBoolFact(params, "empty");
  if (empty === null) {
    return fail("bad_facts", "text decode empty fact missing");
  }
  return { action: empty ? "return_empty" : "next_bom" };
}

function judgeBom(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const le = nullableBoolFact(params, "bom_le");
  if (le === null) {
    return fail("bad_facts", "text decode bom_le fact missing");
  }
  if (le) return { action: "bom_decode" };
  const be = nullableBoolFact(params, "bom_be");
  if (be === null) {
    return fail("bad_facts", "text decode bom_be fact missing");
  }
  return { action: be ? "bom_decode" : "next_utf8" };
}

function judgeDecode(
  phase: string,
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  const ok = nullableBoolFact(params, "ok");
  if (ok === null) {
    return fail("bad_facts", "text decode ok fact missing");
  }
  if (ok) return { action: "return_text" };
  const kind = params.error_kind;
  if (kind !== "unicode" && kind !== "lookup"
      && kind !== "other") {
    return fail(
      "bad_facts", "text decode error_kind fact missing");
  }
  if (!source) {
    return fail(
      "bad_facts", "text decode error_source fact missing");
  }
  switch (phase) {
    case "bom_decode":
      return kind === "unicode"
        ? { action: "refuse_utf16", source }
        : raiseVerdict(source);
    case "utf8":
      return kind === "unicode"
        ? { action: "next_detect_gate" }
        : raiseVerdict(source);
    case "detect_decode":
      return kind === "unicode" || kind === "lookup"
        ? { action: "next_gb18030" }
        : raiseVerdict(source);
    case "gb18030":
      return kind === "unicode"
        ? { action: "refuse_unrecognized", source }
        : raiseVerdict(source);
    default:
      return fail(
        "unknown_phase", `unknown text decode phase: ${phase}`);
  }
}

const MIN_DETECT_BYTES = 32;

function judgeDetectGate(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const length = params.length;
  if (typeof length !== "number" || !Number.isInteger(length)
      || length < 0) {
    return fail(
      "bad_facts", "text decode length fact is not a count");
  }
  return {
    action: length >= MIN_DETECT_BYTES ? "detect" : "next_gb18030",
  };
}

function judgeDetect(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const present = nullableBoolFact(params, "present");
  if (present === null) {
    return fail("bad_facts", "text decode present fact missing");
  }
  if (!present) return { action: "next_gb18030" };
  const chaosLe = nullableBoolFact(params, "chaos_le");
  if (chaosLe === null) {
    return fail("bad_facts", "text decode chaos fact missing");
  }
  return {
    action: chaosLe ? "detect_decode" : "next_gb18030",
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "text_decode") {
    return fail(
      "unknown_method",
      `unknown text decode method: ${method}`);
  }
  switch (params.phase) {
    case "empty":
      return judgeEmpty(params);
    case "bom":
      return judgeBom(params);
    case "bom_decode":
    case "utf8":
    case "detect_decode":
    case "gb18030":
      return judgeDecode(String(params.phase), params);
    case "detect_gate":
      return judgeDetectGate(params);
    case "detect":
      return judgeDetect(params);
    default:
      return fail(
        "unknown_phase",
        `unknown text decode phase: ${String(params.phase)}`);
  }
}

export interface TextDecodeRequest {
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

export function dispatchTextDecode(
  request: TextDecodeRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.text_decode_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as TextDecodeRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchTextDecode(request),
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
