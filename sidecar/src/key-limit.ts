// Key limit judgement core: whether a model-config Key may be
// used right now -- revoked, model out of the allowed scope, or
// period spend at/over the cap. Deterministic judgement only:
// this core reads no files and stores nothing -- Python keeps the
// limit store, the spend ledger read, the limit_exceeded status
// write + audit, and the detail wording as single truth. Only
// system facts cross IPC: status enum, allowed model ids, the
// requested model id, cap/cost numbers and period days -- never
// a config id, never Key material (the Python side never holds
// it in this module either), never user content.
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
// the deleted Python judgement in src/ai/key_limits.py):
// - The guard rules are JARVIS's own judgement, moved here
//   verbatim so the block verdict has ONE authority; the Python
//   copy is deleted. Quirks preserved: revoked is judged before
//   scope and spend; an empty allowed-models list restricts
//   nothing; an empty requested model skips the scope check; a
//   null cap skips the spend check; an unknown (null) cost --
//   unpriced model -- never blocks on spend (the budget-guard
//   calibre: unknown is labelled, never read as zero); spend
//   blocks at cost >= cap, equality included; a status other
//   than revoked (active / limit_exceeded) never blocks by
//   itself.
// - Two-phase spend: when a cap exists but no cost fact was
//   supplied yet, the verdict is "need_spend" and Python reads
//   the ledger and calls again with the cost. This preserves
//   the deleted Python order exactly -- a revoked or
//   out-of-scope Key is refused without touching the ledger,
//   so a broken ledger can never mask a revocation.
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: non-string
//   status/model, non-list allowed models, and non-finite or
//   negative cap/cost numbers are refused, never silently
//   judged as an allowed Key.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls have no single Space and travel
//   under the global_legacy bucket, which grants nothing.
//   Sidecar unavailable fails closed in Python: a Key WITH a
//   limit row is blocked with KEY_LIMIT_EVALUATION_UNAVAILABLE
//   (both Python callers allow on exception, so the block must
//   be a returned verdict, not a raise); a Key with no limit
//   row never reaches this core and stays unrestricted exactly
//   as before.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class KeyLimitCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "KeyLimitCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new KeyLimitCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function stringList(value: unknown, name: string): string[] {
  if (!Array.isArray(value)) {
    return fail("key_limit_invalid", `${name} must be a list`);
  }
  for (const item of value) {
    if (typeof item !== "string") {
      return fail("key_limit_invalid", `${name} must contain only strings`);
    }
  }
  return value as string[];
}

function moneyOrNull(value: unknown, name: string): number | null {
  if (value === null || value === undefined) return null;
  if (typeof value !== "number" || !Number.isFinite(value) || value < 0) {
    return fail(
      "key_limit_invalid",
      `${name} must be a finite non-negative number or null`,
    );
  }
  return value;
}

function evaluate(params: Obj): Record<string, unknown> {
  const status = params.status;
  if (typeof status !== "string" || !status) {
    return fail("key_limit_invalid", "status must be a non-empty string");
  }
  const model = params.model;
  if (typeof model !== "string") {
    return fail("key_limit_invalid", "model must be a string");
  }
  const allowed = params.allowed_models === null ||
      params.allowed_models === undefined
    ? []
    : stringList(params.allowed_models, "allowed_models");
  const cap = moneyOrNull(params.spend_cap, "spend_cap");
  const periodDays = params.period_days;
  if (
    typeof periodDays !== "number" || !Number.isInteger(periodDays) ||
    periodDays <= 0
  ) {
    return fail("key_limit_invalid", "period_days must be a positive integer");
  }
  // Revoked first, verbatim: a revoked Key is refused for every
  // model, whatever the scope or spend says.
  if (status === "revoked") {
    return { status: "block", code: "KEY_REVOKED" };
  }
  if (allowed.length > 0 && model && !allowed.includes(model)) {
    return { status: "block", code: "KEY_MODEL_OUT_OF_SCOPE" };
  }
  if (cap !== null) {
    if (!("cost" in params)) {
      // Phase one: Python reads the ledger only now, after the
      // revoked/scope verdicts above, exactly as the deleted
      // Python judgement ordered it.
      return { status: "need_spend" };
    }
    const cost = moneyOrNull(params.cost, "cost");
    // Unknown cost (unpriced model) never blocks on spend and is
    // never read as zero; equality with the cap blocks.
    if (cost !== null && cost >= cap) {
      return {
        status: "block",
        code: "KEY_SPEND_LIMIT_EXCEEDED",
        cost,
        spend_cap: cap,
        period_days: periodDays,
        // Python persists limit_exceeded + audit only on the
        // transition, exactly as before.
        transition: status !== "limit_exceeded",
      };
    }
  }
  return { status: "allow" };
}

export interface KeyLimitRequest {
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

export function dispatchKeyLimit(
  request: KeyLimitRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.key_limit_space_id);
  switch (request.method) {
    case "evaluate":
      return evaluate(params);
    default:
      return fail(
        "unknown_method",
        `unknown key limit method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as KeyLimitRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchKeyLimit(request),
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
