// Release record judgement core: version-step classification
// (MAJOR/MINOR/PATCH, no skipped or non-increasing steps) and
// release-record validation (commit/sha256 shape, required
// fields, change entries, pre-release acceptance 12 and the
// release eight-piece set completeness), as deterministic
// verdicts. This core stores nothing and reads nothing --
// Python keeps the record, the acceptance/eight-piece texts,
// strict semver parsing (packaging, the mature authority) and
// the CLI as single truth, and passes typed facts only: the
// old/new version strings with their parsed triples, the
// commit and sha256 strings, per-field empty booleans, the
// change-entry count and the acceptance/eight-piece boolean
// arrays in Python's registered order. Record field values,
// change texts, a file path and any credential never cross
// IPC; user-facing messages are refilled locally in Python
// from the refusal reason and its parameters.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in src/upgrade/release_record.py):
// - The release rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the Python copy
//   is deleted. Quirks preserved: validation order is commit,
//   sha256, required fields in registered order, changes, then
//   acceptance 12 before the eight pieces; a step is exactly
//   +1 in one component with lower components reset to zero;
//   and the Python regex "$" quirk is kept -- a single trailing
//   newline still matches the commit/sha256 shape.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls travel under the global_legacy
//   bucket, which grants nothing (release records are global).
//   Sidecar unavailable fails closed in Python: the call raises
//   and no record is fabricated valid.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class ReleaseRecordCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ReleaseRecordCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ReleaseRecordCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asTriple(value: unknown): [number, number, number] {
  const arr = Array.isArray(value) ? value : [];
  return [Number(arr[0] ?? 0), Number(arr[1] ?? 0), Number(arr[2] ?? 0)];
}

function bumpKind(params: Obj): Record<string, unknown> {
  const oldText = String(params.old ?? "");
  const newText = String(params.new ?? "");
  const o = asTriple(params.old_triple);
  const n = asTriple(params.new_triple);
  const cmp =
    n[0] !== o[0] ? n[0] - o[0] : n[1] !== o[1] ? n[1] - o[1] : n[2] - o[2];
  if (cmp <= 0) {
    return { error: `version must increase: ${oldText} -> ${newText}` };
  }
  if (n[0] !== o[0]) {
    if (n[1] !== 0 || n[2] !== 0 || n[0] !== o[0] + 1) {
      return { error: `MAJOR step must be ${o[0] + 1}.0.0, got ${newText}` };
    }
    return { kind: "MAJOR" };
  }
  if (n[1] !== o[1]) {
    if (n[2] !== 0 || n[1] !== o[1] + 1) {
      return {
        error: `MINOR step must be ${o[0]}.${o[1] + 1}.0, got ${newText}`,
      };
    }
    return { kind: "MINOR" };
  }
  if (n[2] !== o[2] + 1) {
    return {
      error: `PATCH step must be ${o[0]}.${o[1]}.${o[2] + 1}, got ${newText}`,
    };
  }
  return { kind: "PATCH" };
}

// Python re "$" also matches just before a single trailing
// newline; the deleted Python shapes kept that quirk.
const COMMIT_SHAPE = /^[0-9a-f]{7,40}\n?$/;
const SHA256_SHAPE = /^[0-9a-f]{64}\n?$/;
const REQUIRED_FIELDS = [
  "dependencies",
  "schema",
  "api",
  "compatibility",
  "build_time",
  "tests",
];

function validate(params: Obj): Record<string, unknown> {
  const commit = String(params.commit ?? "");
  if (!COMMIT_SHAPE.test(commit)) {
    return { valid: false, field: "commit" };
  }
  const sha256 = String(params.sha256 ?? "");
  if (!SHA256_SHAPE.test(sha256)) {
    return { valid: false, field: "sha256" };
  }
  const empty = asObj(params.field_empty);
  for (const name of REQUIRED_FIELDS) {
    if (empty[name] === true) {
      return { valid: false, field: name };
    }
  }
  if (Number(params.changes_count ?? 0) <= 0) {
    return { valid: false, field: "changes" };
  }
  if (params.require_acceptance === true) {
    const acceptance = Array.isArray(params.acceptance)
      ? params.acceptance
      : [];
    const missing = acceptance
      .map((done, index) => (done === true ? -1 : index))
      .filter((index) => index >= 0);
    if (missing.length > 0) {
      return {
        valid: false,
        field: "acceptance_12",
        missing_count: missing.length,
        first_missing: missing[0],
      };
    }
    const eight = Array.isArray(params.eight_pieces)
      ? params.eight_pieces
      : [];
    const missing8 = eight
      .map((done, index) => (done === true ? -1 : index))
      .filter((index) => index >= 0);
    if (missing8.length > 0) {
      return {
        valid: false,
        field: "eight_pieces",
        first_missing: missing8[0],
      };
    }
  }
  return { valid: true };
}

export interface ReleaseRecordRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchReleaseRecord(
  request: ReleaseRecordRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.release_record_space_id);
  switch (request.method) {
    case "bump_kind":
      return bumpKind(params);
    case "validate":
      return validate(params);
    default:
      return fail(
        "unknown_method",
        `unknown release record method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ReleaseRecordRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchReleaseRecord(request),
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
