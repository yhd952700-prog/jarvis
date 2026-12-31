// Link-header judgement core: the deterministic
// verdicts behind src/common/link_header.py --
// the type/length/control-char/empty gates,
// no-entries and entry-URL rejection selection,
// rel-token selection and query-param
// first-value selection. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads
// nothing -- Python keeps the probes (rel
// strip/lower, isinstance, length, control scan,
// strip, the httpx import/parse probe, per-entry
// URL validation, rel-token and query probes, in
// the old order) as the data plane, passing
// typed facts only (booleans, lengths and
// token/key hashes); the header value, entry
// URLs, rel tokens, query keys/values and
// exception text never cross IPC and are
// refilled locally by identity. A core outage
// fails closed and no link-header verdict is
// fabricated (not even the empty-header result).
// Cold path only: paginated API Link headers.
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
// link-header contract, moved here verbatim.
// Quirks preserved: rel is stripped/lowered
// before the header gates; non-str, over-length
// (8192), control-char and empty headers are
// judged in that order; httpx entry splitting
// (duplicate rel folds to the last entry) and
// per-entry http/https URL validation stay
// Python probes, the first invalid entry
// rejects; rel matches whitespace-separated
// tokens case-insensitively, first match wins;
// query param takes the first value or None.
// Narrowing registered: evil strip/lower/iter/
// truthiness/get/lower/split/membership hooks
// and the httpx/url/parse_qs probes themselves
// keep their Python probes locally in the old
// order; the control scan is probed locally and
// only its boolean crosses; rel tokens and
// query keys cross only as hashes; this core
// selects the verdict form for the extracted
// facts. The _MAX_HEADER_LENGTH Python export
// is retained for compatibility and probe-order
// mirroring; the 8192 gate lives here.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: link-header judgement carries no
// Space, so it travels under the global_legacy
// envelope; a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class LinkHeaderCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "LinkHeaderCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new LinkHeaderCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

const MAX_HEADER_LENGTH = 8192;

function gate(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  if (params.wanted_error === true) return { action: "raise_probe" };
  if (params.is_str !== true) return { action: "error_type" };
  if (params.probe_error === "len") return { action: "raise_probe" };
  const length =
    typeof params.length === "number" ? params.length : 0;
  if (length > MAX_HEADER_LENGTH) {
    return { action: "error_too_long" };
  }
  if (params.probe_error === "control") {
    return { action: "raise_probe" };
  }
  if (params.has_control === true) {
    return { action: "error_control" };
  }
  if (params.probe_error === "strip") {
    return { action: "raise_probe" };
  }
  if (params.strip_empty === true) {
    return phase === "parse"
      ? { action: "empty" }
      : { action: "none" };
  }
  if (params.httpx_error === true) return { action: "raise_probe" };
  const statuses = asArr(params.entry_status);
  const count =
    typeof params.entries_count === "number"
      ? params.entries_count
      : 0;
  if (count === 0) return { action: "error_no_entries" };
  for (let i = 0; i < statuses.length; i++) {
    if (statuses[i] === "invalid") {
      return { action: "error_entry_url", index: i };
    }
    if (statuses[i] === "probe_error") {
      return { action: "raise_probe" };
    }
  }
  if (phase === "parse") return { action: "entries" };
  const hashes = asArr(params.rel_token_hashes);
  const fallback = asArr(params.rel_match_fallback);
  const wantedHash = params.wanted_hash;
  let selected = -1;
  for (let i = 0; i < count; i++) {
    if (params.rel_probe_error_index === i) {
      return { action: "raise_probe" };
    }
    const tokens = asArr(hashes[i]);
    const matched =
      fallback[i] === true ||
      (typeof wantedHash === "string" &&
        tokens.includes(wantedHash));
    if (matched) {
      selected = i;
      break;
    }
    if (i >= hashes.length && i >= fallback.length) break;
  }
  if (selected < 0) return { action: "none" };
  if (params.selected_url_error === true) {
    return { action: "raise_probe" };
  }
  if (phase === "rel") return { action: "url", index: selected };
  if (params.selected_url_none === true) {
    return { action: "none" };
  }
  if (params.query_probe_error === true) {
    return { action: "raise_probe" };
  }
  if (params.query_has_value === true) {
    return { action: "query_value", index: selected };
  }
  if (params.query_has_value === false) {
    return { action: "none" };
  }
  const keys = asArr(params.query_keys);
  for (const key of keys) {
    const entry = asObj(key);
    if (
      typeof params.param_hash === "string" &&
      entry.hash === params.param_hash &&
      typeof entry.count === "number" &&
      entry.count > 0
    ) {
      return { action: "query_value", index: selected };
    }
  }
  return { action: "none" };
}

export interface LinkHeaderRequest {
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

export function dispatchLinkHeader(
  request: LinkHeaderRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.link_header_space_id);
  switch (request.method) {
    case "link_header_judgement":
      switch (params.phase) {
        case "parse":
        case "rel":
        case "query":
          return gate(params);
        default:
          return fail(
            "bad_phase",
            `unknown link header phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown link header method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as LinkHeaderRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchLinkHeader(request),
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
