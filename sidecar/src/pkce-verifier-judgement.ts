// Pkce-verifier judgement core: the deterministic
// verdict behind the RFC 7636 section 4.1 shape
// gate in code_challenge_s256 in
// src/common/pkce.py -- a code_verifier is a
// string of 43-128 unreserved characters
// (ALPHA / DIGIT / "-" / "." / "_" / "~");
// anything else is refused before any S256
// challenge is produced. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads
// nothing -- Python keeps the probes (isinstance
// kind first, then character-class counts over
// the underlying string storage) as the data
// plane, passing typed facts only (value kind,
// length, character-class counts,
// trailing-newline flag); the verifier itself
// never crosses IPC. Authlib S256 computation
// and secrets-based verifier generation stay
// local. A core outage fails closed: no verdict
// is fabricated and no challenge is produced on
// a fabricated accept. Cold path only:
// human-triggered OAuth authorization, never a
// render loop.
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
// judgement): the rule is JARVIS's own RFC 7636
// gate, moved here verbatim. pkce-check-c: the
// legacy "$" anchor trailing-newline quirk is
// removed -- it minted a challenge for a verifier
// the exchange face (verifier_or_none) refused,
// so mint and exchange disagreed; any newline
// anywhere is refused; non-string values refused,
// never coerced. Narrowing registered: evil
// str-subclass __len__ / __iter__ / __getitem__
// overrides keep no probe locally -- counts are
// read from the underlying string storage,
// exactly the buffer the legacy regex read, so
// a subclass lying about its length or content
// is not reproduced; the challenge computation
// itself stays local, so Authlib behaviour on
// the original object is preserved.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (OAuth client
// configuration is owner-global and no Space
// data crosses); a payload claiming a Space
// must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PkceVerifierCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "PkceVerifierCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new PkceVerifierCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const COUNT_KEYS = [
  "alpha",
  "digit",
  "dash",
  "dot",
  "underscore",
  "tilde",
  "other",
] as const;

function countFact(
  params: Record<string, unknown>,
  key: string,
): number {
  const value = params[key];
  if (
    typeof value !== "number" ||
    !Number.isInteger(value) ||
    value < 0
  ) {
    return fail(
      "bad_facts",
      `pkce verifier ${key} count is not a non-negative integer`,
    );
  }
  return value;
}

function pkceVerifier(params: Record<string, unknown>): Verdict {
  if (params.value_kind === "other") {
    return { action: "reject" };
  }
  if (params.value_kind !== "str") {
    return fail(
      "bad_facts",
      `unknown pkce verifier value kind: ${String(params.value_kind)}`,
    );
  }
  const length = countFact(params, "length");
  let counted = 0;
  let other = 0;
  for (const key of COUNT_KEYS) {
    const count = countFact(params, key);
    counted += count;
    if (key === "other") other = count;
  }
  if (counted !== length) {
    return fail(
      "bad_facts",
      "pkce verifier character-class counts do not sum to length",
    );
  }
  const trailingNewline = params.trailing_newline;
  if (typeof trailingNewline !== "boolean") {
    return fail(
      "bad_facts",
      "pkce verifier trailing_newline is not a boolean",
    );
  }
  if (trailingNewline && other < 1) {
    return fail(
      "bad_facts",
      "pkce verifier trailing newline without an other-class count",
    );
  }
  // pkce-check-d/e/h: strength facts -- a predictable verifier
  // ("a"*43, "ab"*22, long/truncated-period repeats, sequential,
  // interleaved, counting-block or mirrored runs) voids PKCE;
  // mint and exchange
  // (pkce_value.verifier_or_none) judge the same floor:
  // >=16 distinct chars, no repeated period, no
  // predictable run >=12.
  const distinct = countFact(params, "distinct");
  const period = countFact(params, "period");
  const predictable = countFact(params, "predictable");
  if (distinct > length || period > length || predictable > length) {
    return fail(
      "bad_facts",
      "pkce verifier strength facts are inconsistent",
    );
  }
  // pkce-check-c: no trailing-newline exemption --
  // mint and exchange judge the same verifier shape.
  const accepted =
    other === 0 && length >= 43 && length <= 128 &&
    distinct >= 16 && period === 0 && predictable < 12;
  return { action: accepted ? "accept" : "reject" };
}

export interface PkceVerifierRequest {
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

export function dispatchPkceVerifier(
  request: PkceVerifierRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.pkce_verifier_space_id);
  switch (request.method) {
    case "pkce_verifier_judgement":
      return pkceVerifier(params);
    default:
      return fail(
        "unknown_method",
        `unknown pkce verifier method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as PkceVerifierRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchPkceVerifier(request),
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
