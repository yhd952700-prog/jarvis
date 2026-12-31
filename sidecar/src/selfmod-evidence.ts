// Selfmod evidence core: the self-evolution evidence
// document validation judgement (required fields present,
// schema/result/stage enums, edits non-empty with
// path/content per entry, gates exactly the fifteen
// G0-G14 in order with a legal status and a reason per
// gate, test exit_code present, test/promote approvals,
// rollback command usable, diff and content hashes
// matching) as deterministic problem codes in the old
// order, with the checked-field count. This core stores
// nothing and reads nothing -- Python keeps the hash
// computation, document build/write/read and every
// message text as single truth and passes typed facts
// only: missing-field name enums, enum kinds and
// presence/match booleans. Diff text, proposal id,
// approver, gate reasons, paths and timestamps never
// cross IPC; problem codes map back locally.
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
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/selfmod/evidence.py): the rules are JARVIS's own
// judgement, moved here verbatim so evidence validation
// has ONE authority; the Python copy is deleted. Quirks
// preserved: problems accumulate in the old fixed order
// (missing, schema, result, stage, edits, gates, test,
// approvals, rollback, diff hash, content hash); a
// non-object document short-circuits with zero checked
// fields; gate rows that are not objects are skipped in
// the per-gate status/reason checks; promote approval
// is required only at finalize stage; malformed
// approvals shapes that crashed the old Python with
// AttributeError (truthy non-object test/promote entry,
// non-object approvals at finalize) return crash codes
// the adapter re-raises locally. Sidecar unavailable
// fails closed in Python: G10/finalize refuse instead
// of fabricating a passing verdict.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// evidence judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SelfmodEvidenceCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SelfmodEvidenceCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SelfmodEvidenceCoreError(reason, message, params);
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

function strFact(params: Obj, key: string): string {
  return typeof params[key] === "string" ? (params[key] as string) : "";
}

const REQUIRED_COUNT = 20;

function validateVerdict(p: Obj): Record<string, unknown> {
  if (!boolFact(p, "is_dict")) {
    return {
      ok: false,
      problems: [{ code: "not_object" }],
      checked_fields: 0,
    };
  }
  const problems: Array<Record<string, unknown>> = [];
  const missing = Array.isArray(p.missing_fields)
    ? p.missing_fields.filter((x) => typeof x === "string")
    : [];
  if (missing.length > 0) problems.push({ code: "missing_fields" });
  if (!boolFact(p, "schema_ok")) problems.push({ code: "schema" });
  const result = strFact(p, "result_kind");
  if (result !== "pass" && result !== "fail") {
    problems.push({ code: "result" });
  }
  const stage = strFact(p, "stage_kind");
  if (stage !== "copy" && stage !== "finalize" && stage !== "post-apply") {
    problems.push({ code: "stage" });
  }
  if (strFact(p, "edits_shape") !== "list") {
    problems.push({ code: "edits_empty" });
  } else if (Array.isArray(p.edit_ok)) {
    p.edit_ok.forEach((ok, index) => {
      if (ok !== true) problems.push({ code: "edit_bad", index });
    });
  }
  if (strFact(p, "gates_shape") !== "list15") {
    problems.push({ code: "gates_shape" });
  } else {
    if (!boolFact(p, "gate_ids_match")) {
      problems.push({ code: "gates_order" });
    }
    if (Array.isArray(p.gate_rows)) {
      p.gate_rows.forEach((row, index) => {
        const gate = asObj(row);
        if (!boolFact(gate, "is_dict")) return;
        if (!boolFact(gate, "status_ok")) {
          problems.push({ code: "gate_status", index });
        }
        if (!boolFact(gate, "reason_present")) {
          problems.push({ code: "gate_reason", index });
        }
      });
    }
  }
  if (!boolFact(p, "test_ok")) problems.push({ code: "test_exit" });
  // Approvals: old Python short-circuits a non-object
  // approvals for the test check, crashes on a truthy
  // non-object test/promote entry, and crashes on
  // non-object approvals only when stage is finalize.
  if (strFact(p, "approvals_shape") !== "dict") {
    problems.push({ code: "approvals_test" });
    if (stage === "finalize") {
      problems.push({ code: "crash_approvals_not_dict" });
      return finish(problems, missing.length);
    }
  } else {
    if (strFact(p, "approvals_test_kind") === "truthy_non_dict") {
      problems.push({ code: "crash_approvals_test" });
      return finish(problems, missing.length);
    }
    if (!boolFact(p, "approvals_test_approver")) {
      problems.push({ code: "approvals_test" });
    }
    if (stage === "finalize") {
      if (strFact(p, "approvals_promote_kind") === "truthy_non_dict") {
        problems.push({ code: "crash_approvals_promote" });
        return finish(problems, missing.length);
      }
      if (!boolFact(p, "approvals_promote_approver")) {
        problems.push({ code: "approvals_promote" });
      }
    }
  }
  if (!boolFact(p, "rollback_ok")) problems.push({ code: "rollback" });
  if (strFact(p, "diff_hash") === "mismatch") {
    problems.push({ code: "diff_hash" });
  }
  if (strFact(p, "content_hash") === "mismatch") {
    problems.push({ code: "content_hash" });
  }
  return finish(problems, missing.length);
}

function finish(
  problems: Array<Record<string, unknown>>,
  missingCount: number,
): Record<string, unknown> {
  return {
    ok: problems.length === 0,
    problems,
    checked_fields: REQUIRED_COUNT - missingCount,
  };
}

export interface SelfmodEvidenceRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchSelfmodEvidence(
  request: SelfmodEvidenceRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.selfmod_evidence_space_id);
  switch (request.method) {
    case "validate":
      return validateVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown selfmod evidence method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SelfmodEvidenceRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSelfmodEvidence(request),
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
