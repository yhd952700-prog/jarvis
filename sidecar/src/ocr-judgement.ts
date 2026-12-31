// OCR judgement core: the deterministic verdicts
// behind src/ocr/__init__.py -- status engine /
// install-hint / note selection, image empty /
// size / probe / pixel gate order, engine-absent
// gate, decode-failure gate, per-line empty skip,
// privacy-count accumulation, phone_available
// short-circuit source, box bounding-rect index
// selection, confidence error source, and the
// result engine / needs_review constants. The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python keeps the RapidOCR
// engine, probe_image (Pillow true parse), screen
// privacy masking and all data, passing typed
// facts only (gate booleans, privacy counts as
// decimal strings, box coordinate reprs, probe
// outcomes); image bytes, recognised text, masked
// text and file names never cross, they are
// refilled locally. A probe exception is re-raised
// locally from the source this core selects in the
// old evaluation order (the adapter probes in the
// old order and stops probing where the old code
// short-circuited, so later probes never run after
// an earlier rejection). Cold path (POST
// /v1/ocr/recognize and status, user-triggered);
// a core outage fails closed and no OCR verdict
// is fabricated.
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
// (carried over from the deleted Python judgement):
// the rules are JARVIS's own judgement, moved here
// verbatim. Quirks preserved: gates run in the old
// order (empty, size, probe format, pixels, engine
// presence, decode, engine call, privacy import,
// result truthiness, then per line unpack, text,
// mask, totals, phone, box, confidence); the size
// message still says 20MB even when the byte limit
// fact is monkeypatched smaller (adapter refills
// that text); a falsy engine result yields an
// empty result, never an error; empty-text lines
// are skipped before masking; phone_available
// keeps the report value itself (not a coerced
// bool) when the running value is truthy, and the
// report attribute is not probed at all when the
// running value is falsy; a bad box yields a null
// rect, never an error; needs_review is always
// true. Narrowing registered: non-standard
// operands (evil __bool__/__len__/comparison,
// width/height, text strip, report attributes,
// box points, score probes) keep their Python
// probes locally and this core selects the error
// source / verdict for the extracted facts; the
// byte/pixel limits cross as typed facts so the
// module-global monkeypatch surface keeps working,
// while the comparison verdict is this core's;
// privacy counts cross as decimal strings and are
// accumulated with BigInt so huge counts stay
// exact; box coordinates cross as float reprs and
// this core returns first-occurrence min/max
// indices so the adapter refills the exact Python
// floats (inf/nan included).
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (OCR gates are
// owner-global; no Space data crosses); a payload
// claiming a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class OcrCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OcrCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OcrCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const INSTALL_HINT =
  "拍照识字还没装好：先装 rapidocr-onnxruntime" +
  "（pip install rapidocr-onnxruntime），首次识别会自动下载 OCR 模型" +
  "（需联网一次，之后离线可用）。";
const STATUS_NOTE = "离线本机识别，图片不送上云；识别结果请核对。";
// ocr-check 2026-12-26: count keys expanded to the full
// screen-privacy report (id_card/passport/address/email were
// masked but never counted in the OCR privacy totals).
const COUNT_KEYS = [
  "phone", "card", "iban", "password_field",
  "id_card", "passport", "address", "email",
] as const;

function raiseSource(source: string): Verdict {
  return { action: "raise", source };
}

function statusOp(params: Record<string, unknown>): Verdict {
  if (params.privacy_import_error) return raiseSource("privacy_import");
  if (params.available_error) return raiseSource("available");
  if (params.privacy_error) return raiseSource("privacy");
  const available = params.available === true;
  return {
    action: "done",
    available,
    engine: available ? "rapidocr" : null,
    install_hint: available ? "" : INSTALL_HINT,
    note: STATUS_NOTE,
  };
}

function checkOp(params: Record<string, unknown>): Verdict {
  if (params.data_error) return raiseSource("data");
  if (params.data_empty === true) return { action: "raise_empty" };
  if (params.too_big === true) return { action: "raise_too_big" };
  if (params.probe_error) return raiseSource("probe");
  if (params.probe_none === true) return { action: "raise_bad_format" };
  if (params.width_error) return raiseSource("width");
  if (params.height_error) return raiseSource("height");
  if (params.mul_error) return raiseSource("mul");
  if (params.gt_error) return raiseSource("gt");
  if (params.gt_bool_error) return raiseSource("gt_bool");
  if (params.too_many_pixels === true) {
    return { action: "raise_too_many_pixels" };
  }
  return { action: "ok" };
}

function recognizeOp(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  if (phase === "available") {
    if (params.available_error) return raiseSource("available");
    if (params.available !== true) {
      return { action: "raise_unavailable", install_hint: INSTALL_HINT };
    }
    return { action: "probe_decode" };
  }
  if (phase === "decode") {
    if (params.decode_error) return { action: "raise_bad_image" };
    return { action: "probe_engine" };
  }
  if (phase === "engine") {
    if (params.engine_error) return raiseSource("engine");
    if (params.privacy_import_error) return raiseSource("privacy_import");
    if (params.result_error) return raiseSource("result");
    if (params.result_garbage === true) {
      return { action: "raise_bad_result" };
    }
    if (params.result_truthy !== true) return { action: "done_empty" };
    return { action: "iterate" };
  }
  return fail("bad_phase", `unknown recognize phase: ${String(phase)}`);
}

function addCounts(
  totals: Record<string, unknown>,
  report: Record<string, unknown>,
): Record<string, string> {
  const out: Record<string, string> = {};
  for (const key of COUNT_KEYS) {
    out[key] = (BigInt(String(totals[key] ?? "0")) +
      BigInt(String(report[key] ?? "0"))).toString();
  }
  return out;
}

function rectIndices(
  params: Record<string, unknown>,
): [number, number, number, number] | null {
  if (params.box_error) return null;
  const xs = Array.isArray(params.xs) ? params.xs : [];
  const ys = Array.isArray(params.ys) ? params.ys : [];
  if (xs.length === 0 || ys.length === 0) return null;
  // Python min/max return the first extreme element;
  // nan comparisons are all false, so a leading nan
  // stays the extreme exactly as in Python.
  const extreme = (values: unknown[], wantMin: boolean): number => {
    let best = 0;
    let bestValue = Number(values[0]);
    for (let i = 1; i < values.length; i += 1) {
      const value = Number(values[i]);
      if (wantMin ? value < bestValue : value > bestValue) {
        best = i;
        bestValue = value;
      }
    }
    return best;
  };
  return [
    extreme(xs, true),
    extreme(ys, true),
    extreme(xs, false),
    extreme(ys, false),
  ];
}

function lineOp(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  if (phase === "text") {
    // ocr-check: malformed engine rows / non-text lines are
    // skipped (good lines kept), never crash the whole OCR.
    if (params.item_garbage === true) return { action: "skip" };
    if (params.text_garbage === true) return { action: "skip" };
    if (params.unpack_error) return raiseSource("unpack");
    if (params.text_error) return raiseSource("text");
    if (params.text_empty === true) return { action: "skip" };
    return { action: "probe_mask" };
  }
  if (phase === "finish") {
    if (params.mask_error) return raiseSource("mask");
    if (params.totals_error) return raiseSource("totals");
    if (params.phone_error) return raiseSource("phone");
    if (params.confidence_error) return raiseSource("confidence");
    // Evil (non-int) counts were accumulated by the
    // adapter probe locally; totals stay local then.
    const totals = params.totals_local === true
      ? null
      : addCounts(asObj(params.totals), asObj(params.report));
    return {
      // ocr-check: a line fully consumed by cross-line masking
      // (continuation of a split sensitive string) is skipped,
      // totals still accumulate.
      action: params.masked_empty === true ? "skip" : "append",
      totals,
      phone_source: params.phone_current_truthy === true &&
          params.report_phone_present === true
        ? "report"
        : "current",
      rect_indices: rectIndices(params),
    };
  }
  return fail("bad_phase", `unknown line phase: ${String(phase)}`);
}

function finalOp(params: Record<string, unknown>): Verdict {
  return {
    action: "done",
    engine: "rapidocr",
    needs_review: true,
    totals: asObj(params.totals),
  };
}

export interface OcrRequest {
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

export function dispatchOcr(
  request: OcrRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.ocr_space_id);
  switch (request.method) {
    case "status":
      return statusOp(params);
    case "check":
      return checkOp(params);
    case "recognize":
      return recognizeOp(params);
    case "line":
      return lineOp(params);
    case "final":
      return finalOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown ocr method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OcrRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchOcr(request) }),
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
