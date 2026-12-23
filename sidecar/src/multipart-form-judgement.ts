// Multipart-form judgement core: the deterministic
// verdict behind the fail-closed validation gate in
// src/common/multipart_form.py -- an empty field set
// refuses, then per field in legacy order: an empty
// field name or one carrying a quote / CR / LF / NUL
// refuses, a value that is neither str nor bytes
// refuses, a filename carrying NUL refuses, and a
// content_type that is not token/token with optional
// ;parameter segments refuses (the encoder writes
// content_type into the part header verbatim, so a
// CRLF there would inject forged headers). The
// top-level Content-Disposition filename NUL gate is
// judged here too. The former Python judgement (the
// _validate checks, the empty-set gate, the
// content-type shape regex and the disposition NUL
// check) is deleted; this core is the ONE authority.
// It stores nothing and reads nothing -- Python keeps
// the probes (attribute access, truthiness, the
// legacy containment scans, the strip() call, then a
// character-class skeleton of the stripped
// content_type) as the data plane, passing typed
// facts only (phase, presence/kind facts, skeleton,
// probe-error source); field names, filenames,
// values and content-type text themselves never
// cross IPC. requests-toolbelt encoding and the
// disposition percent-encoding stay local. A core
// outage fails closed: no verdict is fabricated and
// no form is encoded on a fabricated pass. Cold path
// only: outbound attachment uploads, never a render
// loop.
//
// Skeleton alphabet (one code per character of the
// stripped content_type, same-code runs compressed
// by the adapter past what the shape pattern can
// distinguish -- every quantifier is + or *):
// "T" an RFC token character (the legacy _TOKEN
// class), "/" ";" "=" as themselves, "Q" a double
// quote, " " Unicode whitespace other than CR/LF
// (the legacy regex \s), "R" a carriage return,
// "N" a newline, "X" anything else.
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
// judgement): the rule is JARVIS's own multipart
// validation gate, moved here verbatim, checks in
// legacy order with the first refusal winning.
// Quirks preserved: the legacy content-type regex
// was anchored with "$", which also matches before
// a single trailing newline, so a shape-valid
// content_type plus one trailing newline (reachable
// only through an evil strip() result, since the
// adapter strips first) still passes; two trailing
// newlines refuse; Unicode whitespace counts as \s
// exactly as the Python regex read it, including
// inside the parameter separators; a falsy field
// name refuses without the bad-character scan ever
// running. Probe errors captured by the adapter
// (attribute access, truthiness, containment scan,
// strip) raise only when every earlier check
// passes, exactly where the legacy code raised
// them. Narrowing registered: within one field the
// adapter probes later checks before this core
// returns an earlier refusal, so evil-property side
// effects of later probes may run where the legacy
// code raised first -- captured probe errors still
// lose to the earlier refusal, and field order plus
// the interleaved encoder-field building are
// preserved exactly; refusal messages are built
// locally from the probed values, not re-read
// through evil properties.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (a form shape carries no
// Space data); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MultipartFormCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "MultipartFormCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new MultipartFormCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

// Content-type shape, translated code-for-code from
// the deleted Python _CONTENT_TYPE pattern over the
// skeleton alphabet: token/token, then any number
// of ;parameter segments whose value is a token or
// a quoted string free of quote/CR/LF.
const CONTENT_TYPE =
  /^T+\/T+(?:[ RN]*;[ RN]*T+=(?:T+|Q[^QRN]*Q))*$/;
const SKELETON_CODES = /^[T\/;=Q RNX]*$/;

function matchesContentType(skeleton: string): boolean {
  if (CONTENT_TYPE.test(skeleton)) return true;
  // Legacy "$" anchor quirk: the pattern may also
  // end immediately before a single trailing
  // newline.
  return (
    skeleton.endsWith("N") &&
    CONTENT_TYPE.test(skeleton.slice(0, -1))
  );
}

const FIELD_ERROR_SOURCES = new Set([
  "name_access",
  "name_truthiness",
  "name_scan",
  "value_access",
  "filename_access",
  "filename_scan",
  "content_type_access",
  "content_type_strip",
]);

function boolOrNull(
  params: Record<string, unknown>,
  key: string,
): boolean | null {
  const value = params[key];
  if (value === true || value === false || value === null) {
    return value;
  }
  return fail(
    "bad_facts",
    `multipart form fact ${key} is not boolean or null`,
  );
}

function errorSource(
  params: Record<string, unknown>,
  allowed: Set<string>,
): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value === "string" && allowed.has(value)) {
    return value;
  }
  return fail(
    "bad_facts",
    `unknown multipart form error source: ${String(value)}`,
  );
}

function raiseProbe(source: string | null): Verdict {
  if (source === null) {
    return fail(
      "bad_facts",
      "multipart form facts stop without a probe error",
    );
  }
  return { action: "raise", source };
}

function formGate(params: Record<string, unknown>): Verdict {
  const count = params.field_count;
  if (
    typeof count !== "number" ||
    !Number.isInteger(count) ||
    count < 0
  ) {
    return fail(
      "bad_facts",
      "multipart form field count is not a non-negative integer",
    );
  }
  if (count === 0) return { action: "refuse", check: "empty" };
  return { action: "ok" };
}

function fieldGate(params: Record<string, unknown>): Verdict {
  const source = errorSource(params, FIELD_ERROR_SOURCES);
  const nameEmpty = boolOrNull(params, "name_empty");
  const nameHasBad = boolOrNull(params, "name_has_bad");
  // Legacy order: name gate first; a falsy name
  // refuses without the scan, a scan probe error
  // raises only for a truthy name.
  if (nameEmpty === true || nameHasBad === true) {
    return { action: "refuse", check: "name" };
  }
  if (nameEmpty === null || nameHasBad === null) {
    return raiseProbe(source);
  }
  const valueKind = params.value_kind;
  if (valueKind === null) return raiseProbe(source);
  if (valueKind === "other") {
    return { action: "refuse", check: "value" };
  }
  if (valueKind !== "str" && valueKind !== "bytes") {
    return fail(
      "bad_facts",
      `unknown multipart form value kind: ${String(valueKind)}`,
    );
  }
  const filenamePresent = boolOrNull(params, "filename_present");
  if (filenamePresent === null) return raiseProbe(source);
  if (filenamePresent) {
    const filenameHasNul = boolOrNull(params, "filename_has_nul");
    if (filenameHasNul === true) {
      return { action: "refuse", check: "filename" };
    }
    if (filenameHasNul === null) return raiseProbe(source);
  }
  const contentTypePresent = boolOrNull(
    params,
    "content_type_present",
  );
  if (contentTypePresent === null) return raiseProbe(source);
  if (contentTypePresent) {
    const skeleton = params.content_type_skeleton;
    if (skeleton === null) return raiseProbe(source);
    if (
      typeof skeleton !== "string" ||
      !SKELETON_CODES.test(skeleton)
    ) {
      return fail(
        "bad_facts",
        "multipart form content type skeleton is not a code string",
      );
    }
    if (!matchesContentType(skeleton)) {
      return { action: "refuse", check: "content_type" };
    }
  }
  if (source !== null) {
    return fail(
      "bad_facts",
      "multipart form probe error with complete facts",
    );
  }
  return { action: "ok" };
}

function dispositionGate(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(
    params,
    new Set(["disposition_scan"]),
  );
  const filenameHasNul = boolOrNull(params, "filename_has_nul");
  if (filenameHasNul === true) {
    return { action: "refuse", check: "disposition_filename" };
  }
  if (filenameHasNul === null) return raiseProbe(source);
  if (source !== null) {
    return fail(
      "bad_facts",
      "multipart form probe error with complete facts",
    );
  }
  return { action: "ok" };
}

function multipartForm(params: Record<string, unknown>): Verdict {
  switch (params.phase) {
    case "form_gate":
      return formGate(params);
    case "field_gate":
      return fieldGate(params);
    case "disposition_gate":
      return dispositionGate(params);
    default:
      return fail(
        "bad_facts",
        `unknown multipart form phase: ${String(params.phase)}`,
      );
  }
}

export interface MultipartFormRequest {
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

export function dispatchMultipartForm(
  request: MultipartFormRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.multipart_form_space_id);
  switch (request.method) {
    case "multipart_form_judgement":
      return multipartForm(params);
    default:
      return fail(
        "unknown_method",
        `unknown multipart form method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MultipartFormRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchMultipartForm(request),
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
