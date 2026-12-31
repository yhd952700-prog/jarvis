// Barcode judgement core: the deterministic
// verdicts behind the barcode/QR decode surface
// (src/common/barcode_decode.py) -- input
// type/empty gate, 10MB size gate with MB floor
// message values, true-format whitelist probe
// gate, 40MP pixel gate, engine-missing
// classification, decode failure wrapping,
// per-result empty-text skip / 4096-char
// truncation / unknown-format fallback /
// 32-result cap, and the status shape. This core
// stores nothing and reads nothing -- Python
// keeps the zxing-cpp decode, Pillow parsing,
// image_format probe and importlib version probe
// (mature library authorities, unchanged),
// passing typed facts only (type/length, probe
// presence and comparison outcome, engine/decode
// outcomes, result text/format truthiness,
// version presence); image bytes and decoded
// text/format never cross IPC and are refilled
// locally, and a probe exception is re-raised
// locally from the source this core selects in
// the old evaluation order. Cold path
// (user-triggered upload decode / ops status
// read); a core outage fails closed and no
// verdict or result is fabricated.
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
// (carried over from the deleted Python judgement
// in src/common/barcode_decode.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// barcode judgement has ONE authority; the
// Python copy is deleted. Quirks preserved: the
// empty gate runs before the size gate and the
// truthiness probe is skipped for non-bytes
// input (old `or` short-circuit); the format
// whitelist is handed to the probe from this
// core; the pixel gate runs before the engine
// load; a PIL import failure propagates
// unwrapped while decode failures wrap, except
// an unavailable error raised inside decode
// which passes through; empty decoded text is
// skipped before the format is probed; the text
// slice is probed before the format (old kwarg
// evaluation order); the 32-result cap breaks
// after appending, so later items are never
// probed; status stays enabled with a null
// version when the version string is empty.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the decode surface is
// owner-global at this seam; the gateway
// owner+Space gate stays Python); a payload
// claiming a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class BarcodeCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "BarcodeCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new BarcodeCoreError(reason, message, params);
}

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asBool(value: unknown): boolean {
  return value === true;
}

function hasError(params: Record<string, unknown>, key: string): boolean {
  return typeof params[key] === "string" && params[key] !== "";
}

function raiseSource(source: string): Record<string, unknown> {
  return { action: "raise", source };
}

const MAX_IMAGE_BYTES = 10 * 1024 * 1024;
const MAX_IMAGE_MB = 10;
const MAX_PIXELS_MP = 40;
const MAX_RESULTS = 32;
const MAX_TEXT_CHARS = 4096;
const ALLOWED_FORMATS = ["PNG", "JPEG", "WEBP", "BMP", "GIF"];

function openGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "isinstance_error")) {
    return raiseSource("isinstance");
  }
  if (!asBool(params.is_bytes)) return { action: "raise_empty" };
  if (hasError(params, "truthy_error")) return raiseSource("truthy");
  if (!asBool(params.nonempty)) return { action: "raise_empty" };
  if (hasError(params, "len_error")) return raiseSource("len");
  const length = params.length;
  if (typeof length !== "number" || !Number.isInteger(length)) {
    return fail("bad_length", "length must be an integer");
  }
  if (length > MAX_IMAGE_BYTES) {
    return {
      action: "raise_too_big",
      size_mb: Math.floor(length / (1024 * 1024)),
      max_mb: MAX_IMAGE_MB,
    };
  }
  return { action: "probe", allowed_formats: [...ALLOWED_FORMATS] };
}

function tooBigMessageOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  // Old message re-probed len(data); the second length
  // (which an evil __len__ may change) sizes the message.
  if (hasError(params, "len_error")) return raiseSource("len2");
  const length = params.length;
  if (typeof length !== "number" || !Number.isInteger(length)) {
    return fail("bad_length", "length must be an integer");
  }
  return {
    action: "raise_too_big",
    size_mb: Math.floor(length / (1024 * 1024)),
    max_mb: MAX_IMAGE_MB,
  };
}

function probeGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "bytes_error")) return raiseSource("bytes");
  if (hasError(params, "probe_error")) return raiseSource("probe");
  if (asBool(params.probe_is_none)) return { action: "raise_format" };
  if (hasError(params, "width_error")) return raiseSource("width");
  if (hasError(params, "height_error")) return raiseSource("height");
  if (hasError(params, "mul_error")) return raiseSource("mul");
  if (hasError(params, "gt_error")) return raiseSource("gt");
  if (hasError(params, "gt_bool_error")) return raiseSource("gt_bool");
  if (asBool(params.gt)) {
    return { action: "raise_too_many_pixels", max_mp: MAX_PIXELS_MP };
  }
  return { action: "load_engine" };
}

function loadOutcomeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "import_error")) {
    if (asBool(params.is_import_error)) {
      return { action: "raise_unavailable" };
    }
    return raiseSource("import");
  }
  return { action: "decode" };
}

function decodeOutcomeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "pil_import_error")) {
    return raiseSource("pil_import");
  }
  if (hasError(params, "decode_error")) {
    if (asBool(params.is_unavailable)) {
      return { action: "raise_unavailable_passthrough" };
    }
    if (hasError(params, "exc_str_error")) {
      return raiseSource("exc_str");
    }
    return { action: "raise_decode_failed" };
  }
  if (hasError(params, "found_bool_error")) {
    return raiseSource("found_bool");
  }
  if (!asBool(params.found_truthy)) return { action: "empty_results" };
  return { action: "iterate" };
}

function itemGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "iter_error")) return raiseSource("iter");
  if (hasError(params, "text_attr_error")) {
    return raiseSource("text_attr");
  }
  if (hasError(params, "text_bool_error")) {
    return raiseSource("text_bool");
  }
  if (!asBool(params.text_truthy)) return { action: "skip" };
  if (hasError(params, "text_str_error")) return raiseSource("text_str");
  if (hasError(params, "text_len_error")) return raiseSource("text_len");
  if (!asBool(params.text_nonempty)) return { action: "skip" };
  return { action: "slice", keep_chars: MAX_TEXT_CHARS };
}

function sliceOutcomeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "slice_error")) return raiseSource("slice");
  return { action: "probe_format" };
}

function itemFormatOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "format_attr_error")) {
    return raiseSource("format_attr");
  }
  if (hasError(params, "format_bool_error")) {
    return raiseSource("format_bool");
  }
  if (asBool(params.format_truthy) &&
      hasError(params, "format_str_error")) {
    return raiseSource("format_str");
  }
  const kept = params.kept_count;
  if (typeof kept !== "number" || !Number.isInteger(kept) || kept < 0) {
    return fail("bad_kept_count", "kept_count must be a non-negative int");
  }
  return {
    action: "append",
    format_source: asBool(params.format_truthy) ? "value" : "fallback",
    break_after: kept + 1 >= MAX_RESULTS,
  };
}

function statusShapeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "version_bool_error")) {
    return raiseSource("version_bool");
  }
  const enabled = !hasError(params, "version_error");
  return {
    action: "shape",
    engine: "zxing-cpp",
    enabled,
    version_source: enabled && asBool(params.version_truthy)
      ? "version"
      : "none",
    max_image_mb: MAX_IMAGE_MB,
  };
}

export interface BarcodeRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchBarcode(
  request: BarcodeRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.barcode_space_id);
  switch (request.method) {
    case "open_gate":
      return openGateOp(params);
    case "too_big_message":
      return tooBigMessageOp(params);
    case "probe_gate":
      return probeGateOp(params);
    case "load_outcome":
      return loadOutcomeOp(params);
    case "decode_outcome":
      return decodeOutcomeOp(params);
    case "item_gate":
      return itemGateOp(params);
    case "slice_outcome":
      return sliceOutcomeOp(params);
    case "item_format":
      return itemFormatOp(params);
    case "status_shape":
      return statusShapeOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown barcode method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as BarcodeRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchBarcode(request),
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
