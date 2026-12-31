// Deletion proof core: the deletion-receipt judgement
// (residual tiering -- residual unknown when the residual
// map is absent or any category is unmeasured, residual
// present when any measured category is positive, residual
// zero otherwise, with the irrecoverable claim allowed only
// on residual zero; proof verification reason aggregation
// in fixed order -- schema, digest, Space binding,
// principal binding, audit event presence/lookup/digest/
// proof-id/hash; and status aggregation over audit events
// -- proof filtering, per-tier counts, latest tier) as
// deterministic verdicts. This core stores nothing and
// reads nothing -- Python keeps proof construction (ids,
// source/actor/principal/Space text, counts, retained
// notes), canonical-JSON digesting, the audit ledger
// write/lookup/query and all return shaping as single
// truth and passes typed facts only: the schema string,
// residual value facts, digest/binding/audit match
// booleans, and audit action/tier enum strings. Proof ids,
// digests, audit event ids/hashes, Space ids, principals,
// actor/source text, counts and retained notes never cross
// IPC.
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
// src/reliability/deletion_proof.py): the rules are
// JARVIS's own judgement, moved here verbatim so deletion
// receipts have ONE authority; the Python copy is deleted.
// Honesty fix (2026-12-24 closeout probe): an empty
// residual map measured nothing and a negative or
// non-integer residual value is a corrupt measurement,
// so both tier residual_unknown -- neither may carry the
// irrecoverable claim (the earlier verbatim quirk tiered
// both residual_zero). Residual values otherwise keep
// Python int() semantics (bool counts 1/0, integer text
// parses, non-integer text and nan/inf refuse instead
// of tiering); verification
// reasons aggregate in the deleted Python order and a
// schema mismatch short-circuits every other reason; an
// unchecked Space/principal binding adds no reason; the
// audit hash only mismatches when both hashes are present
// and differ (the adapter encodes that as one state
// fact); status counts keep first-seen tier order, a
// missing/empty tier counts as "unknown", and the latest
// tier is the first proof event's raw tier (empty when
// there are none). Sidecar unavailable fails closed in
// Python: no proof is issued, verification reports
// not-ok, and status raises instead of fabricating zero
// counts. Residual-semantics fix (2026-12-25): verify also
// re-derives the tier/claim from the residual facts and
// refuses a proof whose stated tier/claim disagrees, or
// whose residual map does not cover every deleted category
// (uncovered count fact; category names never cross IPC) --
// a digest/audit-consistent but semantically false claim
// must not verify.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// deletion-proof judgement is process-global judgement
// over already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DeletionProofCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DeletionProofCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DeletionProofCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

const SCHEMA = "jarvis.deletion-proof/v1";
const PROOF_ACTION = "data.deletion_proof";

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function boolFact(params: Obj, key: string): boolean {
  return params[key] === true;
}

function stringFact(params: Obj, key: string): string {
  const value = params[key];
  return typeof value === "string" ? value : "";
}

// Residual value fact: null (unmeasured), {value: finite
// number}, {special: "nan" | "inf" | "-inf"}, {bool: bool}
// or {text: string}. Python int() semantics apply: bool
// is 1/0, floats cut toward zero, integer text
// (optional sign, surrounding whitespace) parses; anything
// else refuses (fail closed), never a guessed tier.
function intFact(raw: unknown): number {
  const fact = asObj(raw);
  if (typeof fact.value === "number" && Number.isFinite(fact.value)) {
    return Math.trunc(fact.value);
  }
  if (typeof fact.bool === "boolean") return fact.bool ? 1 : 0;
  if (typeof fact.text === "string") {
    const text = fact.text.trim();
    if (/^[+-]?\d(?:_?\d)*$/.test(text)) {
      return Number.parseInt(text.replaceAll("_", ""), 10);
    }
  }
  return fail("invalid_fact", "residual value fact is malformed");
}

function tierVerdict(params: Obj): Record<string, unknown> {
  if (!boolFact(params, "residual_present")) {
    return { tier: "residual_unknown", irrecoverable_claim: false };
  }
  const values = Array.isArray(params.residual_values)
    ? params.residual_values
    : [];
  // Nothing measured (empty map) or any category unmeasured:
  // unknown, never an irrecoverable claim on no evidence.
  if (values.length === 0 || values.some((value) => value === null)) {
    return { tier: "residual_unknown", irrecoverable_claim: false };
  }
  const measured = values.map((value) => {
    const fact = asObj(value);
    // A fractional count is a corrupt measurement, not a
    // truncatable zero (0.9 residual must not claim zero).
    if (
      typeof fact.value === "number" &&
      Number.isFinite(fact.value) &&
      !Number.isInteger(fact.value)
    ) {
      return -1;
    }
    return intFact(value);
  });
  // A negative count is likewise corrupt, not zero.
  if (measured.some((value) => value < 0)) {
    return { tier: "residual_unknown", irrecoverable_claim: false };
  }
  const present = measured.some((value) => value > 0);
  return present
    ? { tier: "residual_present", irrecoverable_claim: false }
    : { tier: "residual_zero", irrecoverable_claim: true };
}

function verifyVerdict(params: Obj): Record<string, unknown> {
  if (stringFact(params, "schema") !== SCHEMA) {
    return { ok: false, reasons: ["schema_mismatch"] };
  }
  const reasons: string[] = [];
  if (!boolFact(params, "digest_match")) reasons.push("digest_mismatch");
  if (typeof params.residual_present === "boolean") {
    const derived = tierVerdict(params);
    if (
      stringFact(params, "tier") !== derived.tier ||
      boolFact(params, "irrecoverable_claim") !==
        derived.irrecoverable_claim
    ) {
      reasons.push("tier_claim_mismatch");
    }
    const uncovered = params.uncovered_categories;
    if (
      typeof uncovered === "number" &&
      Number.isInteger(uncovered) &&
      uncovered > 0
    ) {
      reasons.push("residual_coverage_mismatch");
    }
  }
  if (boolFact(params, "space_checked") && !boolFact(params, "space_match")) {
    reasons.push("space_mismatch");
  }
  if (
    boolFact(params, "principal_checked") &&
    !boolFact(params, "principal_match")
  ) {
    reasons.push("principal_mismatch");
  }
  if (!boolFact(params, "audit_event_present")) {
    reasons.push("audit_event_missing");
  } else if (!boolFact(params, "audit_found")) {
    reasons.push("audit_event_not_found");
  } else {
    if (!boolFact(params, "audit_digest_match")) {
      reasons.push("audit_digest_mismatch");
    }
    if (!boolFact(params, "audit_proof_match")) {
      reasons.push("audit_proof_id_mismatch");
    }
    if (stringFact(params, "audit_hash_state") === "mismatch") {
      reasons.push("audit_event_hash_mismatch");
    }
  }
  return { ok: reasons.length === 0, reasons };
}

function statusVerdict(params: Obj): Record<string, unknown> {
  const events = Array.isArray(params.events) ? params.events : [];
  const tierCounts = new Map<string, number>();
  let proofCount = 0;
  let lastTier = "";
  for (const raw of events) {
    const event = asObj(raw);
    if (stringFact(event, "action") !== PROOF_ACTION) continue;
    const tier = stringFact(event, "tier");
    if (proofCount === 0) lastTier = tier;
    proofCount += 1;
    const key = tier || "unknown";
    tierCounts.set(key, (tierCounts.get(key) ?? 0) + 1);
  }
  // The adapter may pass the ledger-wide proof total as a
  // typed fact (counted in SQL, not by scanning a window);
  // the windowed count is only the fallback when no total
  // was measured. Tiers/last tier stay window facts.
  const total = params.total_count;
  return {
    proof_count:
      typeof total === "number" &&
      Number.isInteger(total) &&
      total >= 0
        ? total
        : proofCount,
    tiers: Object.fromEntries(tierCounts),
    last_tier: lastTier,
    scanned_events: events.length,
  };
}

export interface DeletionProofRequest {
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

export function dispatchDeletionProof(
  request: DeletionProofRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.deletion_proof_space_id);
  switch (request.method) {
    case "tier":
      return tierVerdict(params);
    case "verify":
      return verifyVerdict(params);
    case "status":
      return statusVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown deletion proof method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DeletionProofRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDeletionProof(request),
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
