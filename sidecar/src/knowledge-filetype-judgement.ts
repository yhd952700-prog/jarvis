// Knowledge-filetype judgement core: the deterministic
// verdicts behind the enterprise knowledge file-type
// gate in src/ai/knowledge/text.py (mime_for suffix to
// MIME mapping with unknown fallback, validate_suffix
// supported-set gate and error selection,
// extract_content delegated/image/defensive branch
// selection) and the same bundle in service.py (upload
// suffix gate, supported_types list). The former Python
// judgement is deleted; this core is the ONE authority.
// It stores nothing and reads nothing -- Python keeps
// the suffix probe (Path(filename).suffix.lower()) and
// the extraction/image-size/tokenising execution as the
// data plane, passing the suffix only as a typed fact;
// the filename itself never crosses, and the error text
// is refilled locally from the verdict returned here. A
// core outage fails closed and no file-type verdict is
// fabricated. Cold path only: one judgement per upload
// or status query, never a per-row loop.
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
// judgement): the rules are JARVIS's own knowledge
// file-type contract, moved here verbatim. Quirks
// preserved: .gif is an image suffix here even
// though the general extractor image set omits it,
// so gif uploads take the image-metadata branch and
// never OCR; .htm and .html both delegate with
// text/html; an unknown or empty suffix is
// unsupported with the octet-stream MIME fallback,
// and mime_for never raises for it. Narrowing
// registered: suffix extraction and lower-casing
// stay Python probes locally (Path semantics for
// evil filename operands keep their old exceptions
// in the old order); this core matches the probed
// suffix exactly, so an unlowered ".PDF" reaching
// it directly is unsupported.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (file-type rules are
// owner-global and no Space data crosses);
// a payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class KnowledgeFiletypeCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "KnowledgeFiletypeCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new KnowledgeFiletypeCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const MIME_BY_SUFFIX: Record<string, string> = {
  ".pdf": "application/pdf",
  ".docx":
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  ".xlsx":
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  ".pptx":
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
  ".odt": "application/vnd.oasis.opendocument.text",
  ".ods": "application/vnd.oasis.opendocument.spreadsheet",
  ".odp": "application/vnd.oasis.opendocument.presentation",
  ".eml": "message/rfc822",
  ".msg": "application/vnd.ms-outlook",
  ".txt": "text/plain",
  ".md": "text/markdown",
  ".csv": "text/csv",
  ".html": "text/html",
  ".htm": "text/html",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".gif": "image/gif",
  ".webp": "image/webp",
  ".bmp": "image/bmp",
};

const DELEGATED = new Set([
  ".txt",
  ".md",
  ".pdf",
  ".docx",
  ".html",
  ".htm",
  ".xlsx",
  ".pptx",
  ".odt",
  ".ods",
  ".odp",
  ".csv",
  ".eml",
  ".msg",
]);

const IMAGE = new Set([".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"]);

const SUPPORTED = [...DELEGATED, ...IMAGE].sort();
const SUPPORTED_TYPES = SUPPORTED.map((suffix) => suffix.slice(1)).sort();

function classifyOp(params: Record<string, unknown>): Verdict {
  const suffix = typeof params.suffix === "string" ? params.suffix : "";
  const action = DELEGATED.has(suffix)
    ? "delegated"
    : IMAGE.has(suffix)
      ? "image"
      : "unsupported";
  return {
    action,
    mime: MIME_BY_SUFFIX[suffix] ?? "application/octet-stream",
    supported: SUPPORTED,
    supported_types: SUPPORTED_TYPES,
  };
}

function supportedOp(): Verdict {
  return { supported: SUPPORTED, supported_types: SUPPORTED_TYPES };
}

export interface KnowledgeFiletypeRequest {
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

export function dispatchKnowledgeFiletype(
  request: KnowledgeFiletypeRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.knowledge_filetype_space_id);
  switch (request.method) {
    case "knowledge_filetype_judgement":
      switch (params.phase) {
        case "classify":
          return classifyOp(params);
        case "supported":
          return supportedOp();
        default:
          return fail(
            "bad_phase",
            `unknown knowledge filetype phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown knowledge filetype method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as KnowledgeFiletypeRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchKnowledgeFiletype(request),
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
