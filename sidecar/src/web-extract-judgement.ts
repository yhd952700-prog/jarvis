// Web-extract judgement core: the deterministic
// verdicts behind src/common/web_extract.py --
// the type/empty gates, sanitize-error
// translation, input-too-large /
// trafilatura-unavailable / trafilatura-error /
// article-too-short fallback selection with its
// reasons, the 200-char article minimum,
// metadata clean-to-None selection, and the
// status dict skeleton. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads
// nothing -- Python keeps the probes
// (isinstance, strip, the nh3 sanitize probe,
// length, the trafilatura import/extraction
// probes, metadata clean probes, the lxml
// fallback probe, in the old order) as the data
// plane, passing typed facts only (booleans and
// lengths); the HTML, cleaned HTML, article
// text, title/author/date values, version
// string and exception text never cross IPC and
// are refilled locally by identity. A core
// outage fails closed and no web-extract verdict
// is fabricated (not even the empty-input
// fallback). Cold path only: knowledge ingest /
// evidence-chain article extraction.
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
// web-extract contract, moved here verbatim.
// Quirks preserved: non-str raises the type
// error; blank input returns the empty
// lxml-fulltext article with empty_input and
// never sanitizes; a sanitize failure is
// translated, never falls back to unsanitized
// HTML; oversized input, a missing trafilatura
// (ImportError only), an extraction Exception
// and a missing/short article each fall back to
// lxml-fulltext with their fixed reason; the
// article minimum is 200 stripped chars;
// metadata cleans to None when blank; the
// fallback probe's HtmlTextError is translated.
// Narrowing registered: evil strip/truthiness/
// str()/comparison hooks and the sanitize /
// trafilatura / lxml probes themselves keep
// their Python probes locally in the old order;
// a non-numeric max_input_chars comparison is
// probed locally and only its boolean crosses;
// this core selects the verdict form for the
// extracted facts. The MIN_ARTICLE_CHARS Python
// export is retained for compatibility only and
// is no longer read; the 200 minimum lives
// here.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: web-extract judgement carries no
// Space, so it travels under the global_legacy
// envelope; a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class WebExtractCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "WebExtractCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new WebExtractCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const MIN_ARTICLE_CHARS = 200;

function fallbackVerdict(
  params: Record<string, unknown>,
  reason: string,
): Verdict {
  if (params.fallback_error === true) {
    return { action: "error_fallback", fallback_reason: reason };
  }
  return {
    action: "fallback",
    method: "lxml-fulltext",
    fallback_reason: reason,
  };
}

function extractGate(params: Record<string, unknown>): Verdict {
  if (params.is_str !== true) return { action: "error_type" };
  if (params.strip_error === true) return { action: "raise_probe" };
  if (params.stripped_empty === true) {
    return {
      action: "empty",
      method: "lxml-fulltext",
      fallback_reason: "empty_input",
    };
  }
  if (params.sanitize_error_kind === "sanitize") {
    return { action: "error_sanitize" };
  }
  if (params.sanitize_error_kind === "other") {
    return { action: "raise_probe" };
  }
  const tooLarge =
    typeof params.cleaned_len === "number" &&
    typeof params.max_input_chars === "number"
      ? params.cleaned_len > params.max_input_chars
      : params.too_large === true;
  if (tooLarge) return fallbackVerdict(params, "input_too_large");
  if (params.import_error_kind === "import") {
    return fallbackVerdict(params, "trafilatura_unavailable");
  }
  if (params.import_error_kind === "other") {
    return { action: "raise_probe" };
  }
  if (params.extraction_error === true) {
    return fallbackVerdict(params, "trafilatura_error");
  }
  if (params.text_error === true) return { action: "raise_probe" };
  const textLen =
    typeof params.text_len === "number" ? params.text_len : 0;
  if (params.document_is_none === true || textLen < MIN_ARTICLE_CHARS) {
    return fallbackVerdict(params, "article_too_short");
  }
  if (params.clean_error === true) return { action: "raise_probe" };
  return {
    action: "article",
    method: "trafilatura",
    fallback_reason: null,
    title_present: params.title_empty !== true,
    author_present: params.author_empty !== true,
    date_present: params.date_empty !== true,
  };
}

function statusGate(params: Record<string, unknown>): Verdict {
  if (params.import_error_kind === "other") {
    return { action: "raise_probe" };
  }
  if (params.version_error === true) return { action: "raise_probe" };
  const enabled = params.import_error_kind !== "import";
  return {
    action: "status_dict",
    engine: "trafilatura",
    enabled,
    version_present: enabled && params.version_empty !== true,
    fallback: "lxml-fulltext",
    keys: ["engine", "enabled", "version", "fallback"],
  };
}

export interface WebExtractRequest {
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

export function dispatchWebExtract(
  request: WebExtractRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.web_extract_space_id);
  switch (request.method) {
    case "web_extract_judgement":
      switch (params.phase) {
        case "extract":
          return extractGate(params);
        case "status":
          return statusGate(params);
        default:
          return fail(
            "bad_phase",
            `unknown web extract phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown web extract method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as WebExtractRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchWebExtract(request),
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
