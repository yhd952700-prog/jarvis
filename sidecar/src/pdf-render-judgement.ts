// Pdf render judgement core: the deterministic
// verdicts behind the PDF page-image surface
// (src/common/pdf_render.py) -- scale conversion
// and 0.5..3.0 range gate including nan/inf
// outcomes evaluated before opening the document,
// type / empty / 20MB / %PDF- header gate order,
// engine unavailable tier, encrypted-password
// substring gate vs corrupt gate, page-count
// 0 / 300 gates, page-index conversion and range
// gate, render pixel int truncation and 40MP cap,
// status shape. This core stores nothing and
// reads nothing -- Python keeps the pypdfium2 /
// PIL / bytes probes, passing typed facts only
// (probe outcomes, counts, equality tokens); PDF
// bytes and error originals never cross IPC and
// are refilled locally, and a probe exception is
// re-raised locally from the source this core
// selects in the old evaluation order. Cold path
// (document preview / scanned-PDF OCR tool); a
// core outage fails closed and no verdict is
// fabricated.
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
// in src/common/pdf_render.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// pdf render judgement has ONE authority; the
// Python copy is deleted. Quirks preserved: the
// scale gate runs before the document is opened
// (a bad scale on an empty PDF reports the scale);
// nan scale fails the range gate; the header gate
// runs before the engine is even loaded; an
// unavailable-engine error from document opening
// is re-raised, never relabelled corrupt; the
// document is closed before the page-count
// refusals are raised.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the document surface is
// owner-global at this seam); a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PdfRenderCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "PdfRenderCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new PdfRenderCoreError(reason, message, params);
}

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asBool(value: unknown): boolean {
  return value === true;
}

function errName(value: unknown): string | null {
  return typeof value === "string" && value ? value : null;
}

function raiseSource(source: string): Record<string, unknown> {
  return { action: "raise", source };
}

const MAX_PDF_BYTES = 20 * 1024 * 1024;
const MAX_PAGES = 300;
const MIN_SCALE = 0.5;
const MAX_SCALE = 3.0;
const MAX_RENDER_PIXELS = 40_000_000;

function scaleGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const scale = asObj(params.scale);
  if (errName(scale.error)) return raiseSource("scale");
  // Python: not (0.5 <= nan <= 3.0) is true -- nan
  // and both infinities fail the range gate.
  const ok = scale.kind === "finite" &&
    typeof scale.value === "number" &&
    MIN_SCALE <= scale.value && scale.value <= MAX_SCALE;
  if (!ok) {
    return {
      action: "raise_scale",
      min_scale: MIN_SCALE,
      max_scale: MAX_SCALE,
    };
  }
  return { action: "proceed" };
}

function openGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.isinstance_error)) return raiseSource("isinstance");
  if (!asBool(params.is_bytes)) return { action: "raise_empty" };
  if (errName(params.truthy_error)) return raiseSource("truthy");
  if (!asBool(params.nonempty)) return { action: "raise_empty" };
  if (errName(params.len_error)) return raiseSource("len");
  const length = typeof params.length === "number" ? params.length : 0;
  if (length > MAX_PDF_BYTES) {
    return {
      action: "raise_too_big",
      size_mb: Math.floor(length / (1024 * 1024)),
      max_mb: Math.floor(MAX_PDF_BYTES / (1024 * 1024)),
    };
  }
  return { action: "proceed_header" };
}

function headerGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.header_error)) return raiseSource("header");
  if (!asBool(params.has_header)) return { action: "raise_header" };
  return { action: "proceed_load" };
}

function loadOutcomeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.import_error)) {
    // Python _load_engine catches ImportError only;
    // any other import failure propagates as-is.
    return asBool(params.is_import_error)
      ? { action: "raise_unavailable" }
      : raiseSource("import");
  }
  return { action: "proceed_open" };
}

function documentOutcomeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.open_error)) {
    if (asBool(params.is_unavailable)) {
      return { action: "raise_unavailable_passthrough" };
    }
    if (errName(params.message_error)) return raiseSource("message");
    if (asBool(params.password_in_message)) {
      return { action: "raise_encrypted" };
    }
    return { action: "raise_corrupt" };
  }
  if (errName(params.len_error)) return raiseSource("len");
  const pageCount = typeof params.page_count === "number"
    ? Math.trunc(params.page_count)
    : 0;
  if (pageCount === 0) return { action: "raise_no_pages" };
  if (pageCount > MAX_PAGES) {
    return {
      action: "raise_too_many_pages",
      page_count: pageCount,
      max_pages: MAX_PAGES,
    };
  }
  return { action: "accept", page_count: pageCount };
}

function infoPlanOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const pageCount = typeof params.page_count === "number"
    ? Math.trunc(params.page_count)
    : 0;
  return {
    action: "info",
    page_count: pageCount,
    indices: Array.from({ length: pageCount }, (_, i) => i),
  };
}

function pageGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const index = asObj(params.page_index);
  if (errName(index.error)) return raiseSource("page_index");
  const pageCount = typeof params.page_count === "number"
    ? Math.trunc(params.page_count)
    : 0;
  // Huge indices arrive as decimal strings; BigInt
  // keeps the range verdict exact past 2^53.
  const value = typeof index.value_str === "string" && index.value_str
    ? BigInt(index.value_str)
    : BigInt(typeof index.value === "number" ? Math.trunc(index.value) : 0);
  if (!(0n <= value && value < BigInt(pageCount))) {
    return { action: "raise_page_range", page_count: pageCount };
  }
  return { action: "proceed", page_count: pageCount };
}

function intFact(fact: Record<string, unknown>): bigint {
  if (typeof fact.value_str === "string" && fact.value_str) {
    return BigInt(fact.value_str);
  }
  return BigInt(typeof fact.value === "number" ? Math.trunc(fact.value) : 0);
}

function renderSizeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const width = asObj(params.width);
  if (errName(width.error)) return raiseSource("width");
  const height = asObj(params.height);
  if (errName(height.error)) return raiseSource("height");
  const pixels = intFact(width) * intFact(height);
  if (pixels > BigInt(MAX_RENDER_PIXELS)) {
    return {
      action: "raise_too_many_pixels",
      max_mp: Math.floor(MAX_RENDER_PIXELS / 1_000_000),
    };
  }
  return { action: "proceed" };
}

function statusShapeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.version_bool_error)) {
    return raiseSource("version_bool");
  }
  const enabled = !errName(params.import_error);
  return {
    action: "status",
    engine: "pypdfium2",
    enabled,
    version_source: enabled && asBool(params.version_nonempty)
      ? "version"
      : "none",
    max_pdf_mb: Math.floor(MAX_PDF_BYTES / (1024 * 1024)),
    max_pages: MAX_PAGES,
  };
}

export interface PdfRenderRequest {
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

export function dispatchPdfRender(
  request: PdfRenderRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.pdf_render_space_id);
  switch (request.method) {
    case "scale_gate":
      return scaleGateOp(params);
    case "open_gate":
      return openGateOp(params);
    case "header_gate":
      return headerGateOp(params);
    case "load_outcome":
      return loadOutcomeOp(params);
    case "document_outcome":
      return documentOutcomeOp(params);
    case "info_plan":
      return infoPlanOp(params);
    case "page_gate":
      return pageGateOp(params);
    case "render_size":
      return renderSizeOp(params);
    case "status_shape":
      return statusShapeOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown pdf-render method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as PdfRenderRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchPdfRender(request),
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
