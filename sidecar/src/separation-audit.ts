// Separation audit core: the program/data separation
// judgement (data dir equal to the program dir, or
// containing it, is invalid; data inside the program dir
// is portable only when protected_paths covers it,
// otherwise invalid; data outside the program dir is
// separated; state dir / backup root inside the program
// dir likewise need protected coverage, outside is fine
// and absent is skipped; layout comes from the data
// check only while ok requires every check; check order
// data_dir, state_dir, backup_root) as deterministic
// verdicts. This core stores nothing and reads nothing --
// Python keeps path resolution, relative-path facts, the
// protected-glob match (wcmatch sole authority) and the
// detail texts as single truth and passes typed facts
// only: equality / containment / presence / protected
// booleans. Paths, relative paths and protected patterns
// never cross IPC; verdicts return layout and check
// codes mapped back locally.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/upgrade/separation.py): the rules are JARVIS's own
// judgement, moved here verbatim so program/data
// separation has ONE authority; the Python copy is
// deleted. Quirks preserved: equality is judged before
// app-within-data (both facts hold when equal); the
// protected fact is consulted only for a dir inside the
// program dir (a state/backup dir equal to the program
// dir is inside with relative "." and needs coverage);
// state/backup failures flip ok but never the layout.
// Sidecar unavailable fails closed in Python: the audit
// reports not-ok / invalid instead of fabricating a
// separated verdict, so the upgrade apply gate refuses.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// separation judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SeparationAuditCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SeparationAuditCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SeparationAuditCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function boolFact(params: Obj, key: string): boolean {
  return params[key] === true;
}

interface Check {
  name: string;
  ok: boolean;
  code: string;
}

function auditVerdict(params: Obj): Record<string, unknown> {
  const checks: Check[] = [];
  let layout: string;
  if (boolFact(params, "data_eq_app")) {
    checks.push({ name: "data_dir", ok: false, code: "same" });
    layout = "invalid";
  } else if (boolFact(params, "app_within_data")) {
    checks.push({ name: "data_dir", ok: false, code: "app_inside_data" });
    layout = "invalid";
  } else if (!boolFact(params, "data_within_app")) {
    checks.push({ name: "data_dir", ok: true, code: "outside" });
    layout = "separated";
  } else if (boolFact(params, "data_protected")) {
    checks.push({ name: "data_dir", ok: true, code: "portable_protected" });
    layout = "portable";
  } else {
    checks.push({ name: "data_dir", ok: false, code: "inside_unprotected" });
    layout = "invalid";
  }
  for (const name of ["state_dir", "backup_root"] as const) {
    const prefix = name === "state_dir" ? "state" : "backup";
    if (!boolFact(params, `${prefix}_present`)) continue;
    if (!boolFact(params, `${prefix}_within_app`)) {
      checks.push({ name, ok: true, code: "outside" });
    } else if (boolFact(params, `${prefix}_protected`)) {
      checks.push({ name, ok: true, code: "inside_protected" });
    } else {
      checks.push({ name, ok: false, code: "inside_unprotected" });
    }
  }
  return { ok: checks.every((check) => check.ok), layout, checks };
}

export interface SeparationAuditRequest {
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

export function dispatchSeparationAudit(
  request: SeparationAuditRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.separation_audit_space_id);
  switch (request.method) {
    case "audit":
      return auditVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown separation audit method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SeparationAuditRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSeparationAudit(request),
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
