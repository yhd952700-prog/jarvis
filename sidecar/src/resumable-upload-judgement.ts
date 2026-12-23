// Resumable upload judgement core: the deterministic
// verdicts behind src/common/resumable_upload.py --
// space/total/filename create gates, session/Space
// match, already-complete, exact-offset,
// chunk-exceeds and incomplete-complete gates, and
// the new offset arithmetic. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python keeps the probes staged in the old order
// and extracts typed facts only:
// truthiness/equality booleans and
// offset/total/chunk-length decimal text. Chunk
// bytes, file names, session ids, Space text
// (beyond the envelope) and exception text never
// cross IPC and are refilled locally. Session
// storage, id minting and SHA-256 hashing stay
// Python probe/executor work. A core outage fails
// closed: no verdict is fabricated.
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
// Python truthiness/equality/length probes and
// exception formatting stay Python; only their
// typed facts enter IPC. Quirks preserved: gate
// order space -> total -> filename on create (bool
// total refused before any comparison, a negative
// total refused before the cap comparison, filename
// probes short-circuit slash -> backslash -> dot
// names), session/Space mismatch and a missing
// session share one refusal, append checks
// complete before offset before exceeds, the chunk
// length is probed again after hashing for the
// committed offset, and complete is idempotent
// once the offset reaches the total.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: calls are Space-scoped under the caller
// true Space envelope; a blank or non-text Space
// claim travels under global_legacy for the legacy
// verdict; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ResumableUploadCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ResumableUploadCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ResumableUploadCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `resumable upload fact ${key} is not boolean`);
  }
  return value;
}

function nullableBoolFact(
  fact: Record<string, unknown>, key: string,
): boolean | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `resumable upload fact ${key} is not boolean`);
  }
  return value;
}

function requiredBool(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = nullableBoolFact(fact, key);
  if (value === null) {
    return fail(
      "bad_facts", `resumable upload ${key} fact missing`);
  }
  return value;
}

function decimalFact(
  fact: Record<string, unknown>, key: string,
): bigint {
  const value = fact[key];
  if (typeof value !== "string" || !/^-?\d+$/.test(value)) {
    return fail(
      "bad_facts",
      `resumable upload fact ${key} is not decimal text`);
  }
  return BigInt(value);
}

// Create gates in legacy order; later facts may be
// null when staging stopped at an earlier refusal,
// and are only required once their gate is reached.
function createPhase(
  params: Record<string, unknown>,
): Verdict {
  if (!boolFact(params, "space_truthy")) {
    return { action: "refuse_space" };
  }
  if (!requiredBool(params, "total_is_int")
      || requiredBool(params, "total_is_bool")) {
    return { action: "refuse_total" };
  }
  if (requiredBool(params, "total_lt_zero")) {
    return { action: "refuse_total" };
  }
  if (requiredBool(params, "total_gt_max")) {
    return { action: "refuse_total" };
  }
  if (!requiredBool(params, "filename_truthy")) {
    return { action: "refuse_filename" };
  }
  if (requiredBool(params, "filename_has_slash")) {
    return { action: "refuse_filename" };
  }
  if (requiredBool(params, "filename_has_backslash")) {
    return { action: "refuse_filename" };
  }
  if (requiredBool(params, "filename_is_dot")) {
    return { action: "refuse_filename" };
  }
  return { action: "create_ok" };
}

// Shared session gate: a missing session and a
// Space mismatch are the same refusal. Returns
// null when the session gate passes.
function sessionRefusal(
  params: Record<string, unknown>,
): Verdict | null {
  if (!boolFact(params, "session_found")) {
    return { action: "refuse_not_found" };
  }
  if (requiredBool(params, "space_mismatch")) {
    return { action: "refuse_not_found" };
  }
  return null;
}

function appendPhase(
  params: Record<string, unknown>,
): Verdict {
  const refusal = sessionRefusal(params);
  if (refusal) return refusal;
  if (requiredBool(params, "already_complete")) {
    return { action: "refuse_complete" };
  }
  if (requiredBool(params, "offset_mismatch")) {
    return { action: "refuse_offset" };
  }
  // Decimal texts validate the staged facts; the
  // comparison outcome itself is a probed fact (an
  // int-subclass total may answer the legacy ``>``
  // probe itself, and that answer is authoritative).
  decimalFact(params, "offset_text");
  decimalFact(params, "total_text");
  decimalFact(params, "chunk_length_text");
  if (requiredBool(params, "exceeds_total")) {
    return { action: "refuse_exceeds" };
  }
  return { action: "append_ok" };
}

// The chunk length is probed a second time after
// hashing (legacy ``offset += len(chunk)``); this
// phase owns the committed offset arithmetic.
function appendCommitPhase(
  params: Record<string, unknown>,
): Verdict {
  const offset = decimalFact(params, "offset_text");
  const chunkLength = decimalFact(params, "chunk_length_text");
  return {
    action: "append_commit",
    new_offset_text: (offset + chunkLength).toString(),
  };
}

function completePhase(
  params: Record<string, unknown>,
): Verdict {
  const refusal = sessionRefusal(params);
  if (refusal) return refusal;
  if (requiredBool(params, "offset_mismatch_total")) {
    return { action: "refuse_incomplete" };
  }
  return { action: "complete_ok" };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "resumable_upload") {
    return fail(
      "unknown_method",
      `unknown resumable upload method: ${method}`);
  }
  switch (params.phase) {
    case "create":
      return createPhase(params);
    case "append":
      return appendPhase(params);
    case "append_commit":
      return appendCommitPhase(params);
    case "complete":
      return completePhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown resumable upload phase: ${String(params.phase)}`,
      );
  }
}

export interface ResumableUploadRequest {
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

export function dispatchResumableUpload(
  request: ResumableUploadRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.resumable_upload_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ResumableUploadRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchResumableUpload(request),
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
