// Delegation registry core: the delegation admission
// judgement (missing parent/child attribution, parent/child
// Space mismatch even when the declared Space is empty,
// declared-Space mismatch checked parent before child,
// Space derivation declared -> parent -> child -> unbound
// global_legacy bucket, cycle when the child is the parent
// or already in the delegation chain, depth cap
// chain_length + 1 > max_depth, spawn-paused last) as a
// deterministic verdict. This core stores nothing and reads
// nothing -- Python keeps the active/recent tables, the
// lock, the chain contextvar, ids, goal/task text,
// timestamps and error-message rendering as single truth
// and passes typed facts only: presence booleans, Space
// equality booleans, cycle booleans, chain length, depth
// cap and the spawn-paused flag. Agent ids, Space ids, the
// goal, the task id and credentials never cross IPC.
//
// Upstream provenance: registry model after Hermes Agent
// (MIT, commit f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785,
// agent/subagents/registry.py +
// agent/delegation_registry.py -- active table, bounded
// FIFO recent table, spawn pause, ancestor depth cap;
// covered by the repository root LICENSE, no
// enterprise/ee/AGPL/BSL/SSPL paths). See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/ai/delegation_registry.py): the admission rules are
// JARVIS's own judgement, moved here verbatim so
// delegation admission has ONE authority; the Python copy
// is deleted. Quirks preserved: parent/child Space
// mismatch rejects even when the declared Space is empty
// (an empty declared Space cannot bypass it); the declared
// Space mismatch loop checks the parent before the child;
// an omitted declared Space is derived from the parent,
// then the child, and only both-empty lands in the unbound
// bucket; cycle is checked before the depth cap, and the
// spawn pause is checked last, under the registry lock in
// Python so a pause landing mid-admission still rejects.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// admission judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space. Sidecar unavailable fails closed
// in Python: register raises DelegationRejected, no
// delegation is admitted on a fabricated verdict.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DelegationRegistryCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DelegationRegistryCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DelegationRegistryCoreError(reason, message, params);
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

function numberFact(params: Obj, key: string): number {
  const value = params[key];
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}

function registerVerdict(params: Obj): Record<string, unknown> {
  const parentPresent = boolFact(params, "parent_present");
  const childPresent = boolFact(params, "child_present");
  const parentSpacePresent = boolFact(params, "parent_space_present");
  const childSpacePresent = boolFact(params, "child_space_present");
  const declaredSpacePresent = boolFact(params, "declared_space_present");
  const chainLength = numberFact(params, "chain_length");
  const maxDepth = numberFact(params, "max_depth");

  const spaceSource = declaredSpacePresent
    ? "declared"
    : parentSpacePresent
      ? "parent"
      : childSpacePresent
        ? "child"
        : "none";
  const depth = chainLength + 1;

  let reason: string | null = null;
  if (!parentPresent || !childPresent) {
    reason = "missing_attribution";
  } else if (
    parentSpacePresent &&
    childSpacePresent &&
    !boolFact(params, "parent_child_space_equal")
  ) {
    reason = "parent_child_space_mismatch";
  } else if (
    declaredSpacePresent &&
    parentSpacePresent &&
    !boolFact(params, "parent_declared_space_equal")
  ) {
    reason = "parent_space_mismatch";
  } else if (
    declaredSpacePresent &&
    childSpacePresent &&
    !boolFact(params, "child_declared_space_equal")
  ) {
    reason = "child_space_mismatch";
  } else if (
    boolFact(params, "child_equals_parent") ||
    boolFact(params, "child_in_chain")
  ) {
    reason = "cycle";
  } else if (depth > maxDepth) {
    reason = "depth_exceeded";
  } else if (boolFact(params, "spawn_paused")) {
    reason = "spawn_paused";
  }

  return {
    decision: reason === null ? "accept" : "reject",
    reason,
    space_source: spaceSource,
    depth,
  };
}

export interface DelegationRegistryRequest {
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

export function dispatchDelegationRegistry(
  request: DelegationRegistryRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.delegation_registry_space_id);
  switch (request.method) {
    case "register":
      return registerVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown delegation registry method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DelegationRegistryRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDelegationRegistry(request),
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
