// Retention policy judgement core: the three HD-06 retention
// policies (no-delete, archive-only, configurable dispatch on
// the configured mode) as one deterministic verdict -- legal
// hold first, immutable originals never deleted, derivative
// copies purged only past a configured horizon. This core
// stores nothing and deletes nothing -- Python keeps the
// record registry, legal-hold registry, archival target,
// metrics and the manager's hard guard as single truth, and
// passes typed facts only: policy kind, under-hold boolean,
// lifecycle state, configured mode, record class, record age
// in days and the delete horizon. A record id, a hold id, a
// timestamp, a path and record content never cross IPC.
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
// the deleted Python judgement in
// src/kernels/retention/policy.py):
// - The policy rules are JARVIS's own judgement, moved here
//   verbatim so the retention verdict has ONE authority; the
//   Python copy is deleted. Quirks preserved: the hold
//   rationale differs per policy ("suspends all action" for
//   no-delete and configurable, "suspends archival" for
//   archive-only); configurable dispatch re-checks the hold
//   with its own rationale before delegating, so an
//   archive-only mode under hold reports the configurable
//   wording, not the archive-only wording; DELETE_AFTER_DAYS
//   keeps an immutable original with next_state forced ACTIVE
//   (not the record's current state); a derivative is purged
//   only when the horizon is truthy (non-null, non-zero) and
//   age_days >= horizon, otherwise kept with the horizon
//   interpolated into the rationale (null renders "None",
//   exactly as the Python f-string did); an unknown mode
//   keeps, never guesses a destructive action.
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: a non-boolean
//   hold fact, a non-finite age, a non-integer horizon, an
//   unknown policy kind, or non-string state/mode/record
//   class facts are refused, never silently judged. Unknown
//   state/mode/record-class strings keep the old comparison
//   shape (they simply match nothing), which is the
//   keep-everything direction.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls travel under the global_legacy
//   bucket, which grants nothing (retention is global).
//   Sidecar unavailable fails closed in Python: keep with
//   reason core_unavailable, never a fabricated archive or
//   delete verdict.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class RetentionPolicyCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "RetentionPolicyCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new RetentionPolicyCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

interface Verdict {
  action: string;
  rationale: string;
  next_state: string;
  deletable_target: boolean;
}

function verdict(
  action: string,
  rationale: string,
  nextState: string,
  deletable = false,
): Verdict {
  return {
    action,
    rationale,
    next_state: nextState,
    deletable_target: deletable,
  };
}

function reqString(params: Obj, key: string): string {
  const raw = params[key];
  if (typeof raw !== "string") {
    return fail("retention_policy_invalid", `${key} must be a string`);
  }
  return raw;
}

interface Facts {
  underHold: boolean;
  state: string;
  mode: string;
  recordClass: string;
  ageDays: number;
  deleteAfterDays: number | null;
}

function facts(params: Obj): Facts {
  const underHold = params.under_hold;
  if (typeof underHold !== "boolean") {
    return fail(
      "retention_policy_invalid",
      "under_hold must be a boolean",
    );
  }
  const ageDays = params.age_days;
  if (typeof ageDays !== "number" || !Number.isFinite(ageDays)) {
    return fail(
      "retention_policy_invalid",
      "age_days must be a finite number",
    );
  }
  const horizon = params.delete_after_days;
  if (
    horizon !== null &&
    horizon !== undefined &&
    (typeof horizon !== "number" || !Number.isInteger(horizon))
  ) {
    return fail(
      "retention_policy_invalid",
      "delete_after_days must be an integer or null",
    );
  }
  return {
    underHold,
    state: reqString(params, "state"),
    mode: reqString(params, "mode"),
    recordClass: reqString(params, "record_class"),
    ageDays,
    deleteAfterDays: horizon === undefined ? null : horizon,
  };
}

function noDelete(f: Facts): Verdict {
  if (f.underHold) {
    return verdict(
      "blocked_by_hold",
      "active legal hold suspends all action",
      "HELD",
    );
  }
  return verdict(
    "keep",
    "NO_DELETE policy: originals and derivatives retained",
    f.state,
  );
}

function archiveOnly(f: Facts): Verdict {
  if (f.underHold) {
    return verdict(
      "blocked_by_hold",
      "active legal hold suspends archival",
      "HELD",
    );
  }
  if (f.state === "ACTIVE") {
    return verdict(
      "archive",
      "ARCHIVE_ONLY: copy to cold storage, retain original",
      "ARCHIVED",
    );
  }
  return verdict("keep", "already archived / retained", f.state);
}

function configurable(f: Facts): Verdict {
  if (f.underHold) {
    return verdict(
      "blocked_by_hold",
      "active legal hold suspends all action",
      "HELD",
    );
  }
  if (f.mode === "NO_DELETE") return noDelete(f);
  if (f.mode === "ARCHIVE_ONLY") return archiveOnly(f);
  if (f.mode === "DELETE_AFTER_DAYS") {
    if (f.recordClass === "IMMUTABLE_ORIGINAL") {
      return verdict(
        "keep",
        "DELETE_AFTER_DAYS never touches IMMUTABLE_ORIGINAL",
        "ACTIVE",
      );
    }
    const horizon = f.deleteAfterDays;
    if (horizon && f.ageDays >= horizon) {
      return verdict(
        "delete_derivative",
        `derivative past ${horizon}d horizon`,
        "PURGED",
        true,
      );
    }
    return verdict(
      "keep",
      `within ${horizon === null ? "None" : horizon}d retention horizon`,
      f.state,
    );
  }
  return verdict("keep", "unknown mode -> keep", f.state);
}

function decide(params: Obj): Record<string, unknown> {
  const kind = params.policy_kind;
  const f = facts(params);
  switch (kind) {
    case "no_delete":
      return { ...noDelete(f) };
    case "archive_only":
      return { ...archiveOnly(f) };
    case "configurable":
      return { ...configurable(f) };
    default:
      return fail(
        "retention_policy_invalid",
        "policy_kind must be no_delete, archive_only or configurable",
      );
  }
}

export interface RetentionPolicyRequest {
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

export function dispatchRetentionPolicy(
  request: RetentionPolicyRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.retention_policy_space_id);
  switch (request.method) {
    case "decide":
      return decide(params);
    default:
      return fail(
        "unknown_method",
        `unknown retention policy method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as RetentionPolicyRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchRetentionPolicy(request),
      }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
