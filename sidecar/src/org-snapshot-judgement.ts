// Org snapshot rollback validation judgement core:
// the deterministic verdicts behind restoring a
// historical org version snapshot -- snapshot
// structure, node id presence/duplicates, node
// kind set, name presence, numeric field
// conversion outcome, parent existence, hierarchy
// cycles, assignment id presence/duplicates, node
// reference, subject type set, subject presence,
// assignment numeric outcome and reports-to
// reference, in the deleted Python evaluation
// order. This core stores nothing and reads
// nothing -- Python keeps node names, descriptions,
// assignment labels/titles and subject ids and
// passes typed facts only (presence flags, capped
// enum candidates, numeric outcomes and equality
// tokens for ids); original text and ids never
// cross IPC, and the cleaned rows plus deny
// messages are refilled locally. Org data does
// not participate in RBAC judgement (module
// honesty boundary); rollback is a cold path.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths.
// See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. Upstream source
// was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/gateway/org.py _validate_snapshot): the
// rules are JARVIS's own judgement, moved here
// verbatim so snapshot validation has ONE
// authority; the Python copy is deleted. Quirks
// preserved: kind/subject_type are stripped but
// NOT lowercased (snapshot "Company" refuses),
// parent_id/reports_to are not stripped before
// the existence check, duplicate ids refuse at
// the second occurrence, parent existence for
// every node is judged before any cycle walk,
// numeric TypeError/ValueError refuse as the
// time/sort message while other conversion errors
// replay as the original Python exception, and
// the first invalid item in evaluation order
// decides. Sidecar unavailable fails closed in
// Python: no snapshot verdict is fabricated and
// no rollback runs.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: org snapshot validation is owner-global
// at this seam and travels under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class OrgSnapshotCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OrgSnapshotCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OrgSnapshotCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const ORG_KINDS = new Set([
  "company",
  "business_unit",
  "branch",
  "department",
  "team",
  "position",
]);
const SUBJECT_TYPES = new Set(["employee", "human"]);

function tokenOf(fact: Obj, key: string): number {
  const value = fact[key];
  return typeof value === "number" && Number.isInteger(value) ? value : 0;
}

function replayOrNull(fact: Obj, key: string): Obj | null {
  const ref = fact[key];
  return typeof ref === "number" && Number.isInteger(ref) && ref >= 0
    ? { outcome: "replay", ref }
    : null;
}

function numericVerdict(fact: Obj, caughtCode: string): Obj | null {
  if (fact.numeric === "caught") {
    return { outcome: "invalid", code: caughtCode };
  }
  if (fact.numeric === "replay") {
    return replayOrNull(fact, "numeric_ref")
      ?? { outcome: "invalid", code: caughtCode };
  }
  return null;
}

function validateNodes(params: Obj): Obj {
  if (params.structure_ok !== true) {
    return { outcome: "invalid", code: "structure_invalid" };
  }
  const nodes = Array.isArray(params.nodes) ? params.nodes : null;
  if (nodes === null) fail("nodes_missing", "unknown org snapshot nodes");
  const seen = new Set<number>();
  const facts: Obj[] = [];
  for (const raw of nodes) {
    const fact = asObj(raw);
    facts.push(fact);
    if (fact.is_dict !== true) {
      return { outcome: "invalid", code: "node_invalid" };
    }
    const extract = replayOrNull(fact, "extract_ref");
    if (extract) return extract;
    const token = tokenOf(fact, "token");
    if (
      token === 0 || seen.has(token)
      || typeof fact.kind !== "string" || !ORG_KINDS.has(fact.kind)
      || fact.name_present !== true
    ) {
      return { outcome: "invalid", code: "node_invalid" };
    }
    seen.add(token);
    const numeric = numericVerdict(fact, "node_numeric_invalid");
    if (numeric) return numeric;
    const cleaned = replayOrNull(fact, "cleaned_ref");
    if (cleaned) return cleaned;
  }
  for (const fact of facts) {
    const parent = tokenOf(fact, "parent_token");
    if (parent !== 0 && !seen.has(parent)) {
      return { outcome: "invalid", code: "parent_missing" };
    }
  }
  const parentOf = new Map<number, number>();
  for (const fact of facts) {
    parentOf.set(tokenOf(fact, "token"), tokenOf(fact, "parent_token"));
  }
  for (const fact of facts) {
    const walked = new Set<number>();
    let cursor = tokenOf(fact, "token");
    while (cursor !== 0) {
      if (walked.has(cursor)) {
        return { outcome: "invalid", code: "cycle" };
      }
      walked.add(cursor);
      cursor = parentOf.get(cursor) ?? 0;
    }
  }
  return { outcome: "ok" };
}

function validateAssignments(params: Obj): Obj {
  const nodeTokens = new Set<number>(
    (Array.isArray(params.node_tokens) ? params.node_tokens : [])
      .filter((v): v is number => typeof v === "number"),
  );
  const assignments = Array.isArray(params.assignments)
    ? params.assignments
    : null;
  if (assignments === null) {
    fail("assignments_missing", "unknown org snapshot assignments");
  }
  const seen = new Set<number>();
  const facts: Obj[] = [];
  for (const raw of assignments) {
    const fact = asObj(raw);
    facts.push(fact);
    if (fact.is_dict !== true) {
      return { outcome: "invalid", code: "assignment_invalid" };
    }
    const extract = replayOrNull(fact, "extract_ref");
    if (extract) return extract;
    const token = tokenOf(fact, "token");
    if (
      token === 0 || seen.has(token)
      || !nodeTokens.has(tokenOf(fact, "node_token"))
      || typeof fact.subject_type !== "string"
      || !SUBJECT_TYPES.has(fact.subject_type)
      || fact.subject_present !== true
    ) {
      return { outcome: "invalid", code: "assignment_invalid" };
    }
    seen.add(token);
    const numeric = numericVerdict(fact, "assignment_numeric_invalid");
    if (numeric) return numeric;
    const cleaned = replayOrNull(fact, "cleaned_ref");
    if (cleaned) return cleaned;
  }
  for (const fact of facts) {
    const target = tokenOf(fact, "reports_token");
    if (target !== 0 && !seen.has(target)) {
      return { outcome: "invalid", code: "reports_missing" };
    }
  }
  return { outcome: "ok" };
}

export interface OrgSnapshotRequest {
  space_id: string;
  method: string;
  params?: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchOrgSnapshot(
  request: OrgSnapshotRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.org_snapshot_space_id);
  switch (request.method) {
    case "validate_nodes":
      return validateNodes(params);
    case "validate_assignments":
      return validateAssignments(params);
    default:
      return fail(
        "unknown_method",
        `unknown org snapshot method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OrgSnapshotRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOrgSnapshot(request),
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
