// Automation gate judgement core: the four-gate verdict that
// decides whether desktop-automation tools may be registered at
// all (assembly / backend / principal / Space), and the
// observation gate verdict (admin enable + human principal).
// Deterministic judgement only: this core reads no files and
// stores nothing -- Python keeps config/env reading, identity
// resolution, Space membership and the per-Space desktop switch
// as single truth, and gathers typed facts in the old
// short-circuit order (member check before desktop check; no
// Space, neither check runs). Only system facts cross IPC: env
// config values, backend names, principal presence + kind, Space
// presence + member/desktop booleans -- never a principal name,
// never a space_id, never user content, never credentials.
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
// the deleted Python judgement in src/automation/gate.py and
// src/automation/observe.py):
// - The guard rules are JARVIS's own judgement, moved here
//   verbatim so the gate verdict has ONE authority; the Python
//   copy is deleted. Quirks preserved: assembly truthy table is
//   exactly {1,true,yes,on} (trim + lower-case); the backend raw
//   value trims/lower-cases and must both be in the allowed
//   kinds and a known BackendKind (fake/native/browser/android)
//   or the backend gate closes with no kind; principal gate
//   needs a present principal whose kind is exactly "human";
//   Space gate needs presence + member + desktop, and the
//   reason distinguishes space_missing from space_closed;
//   reasons join in assembly/backend/principal/space order, or
//   "open"; observation reasons join
//   observation_disabled_by_config/principal_closed, or "open".
// - Fact consistency is pinned to the old short-circuit: member
//   fact exists iff a Space is present, desktop fact exists iff
//   member passed. Inconsistent facts fail closed here instead
//   of being silently judged.
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: non-string env
//   values (other than null), non-boolean facts, or a
//   non-string principal kind are refused, never silently
//   judged as an open gate.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls travel under the global_legacy
//   bucket, which grants nothing (the judged Space itself never
//   crosses IPC). Sidecar unavailable fails closed in Python:
//   allowed=false with reason core_unavailable, never a
//   fabricated open gate.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class AutomationGateCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "AutomationGateCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new AutomationGateCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function optString(params: Obj, key: string): string {
  const raw = params[key];
  if (raw === null || raw === undefined) return "";
  if (typeof raw !== "string") {
    return fail("automation_gate_invalid", `${key} must be a string or null`);
  }
  return raw;
}

function reqBool(params: Obj, key: string): boolean {
  const raw = params[key];
  if (typeof raw !== "boolean") {
    return fail("automation_gate_invalid", `${key} must be a boolean`);
  }
  return raw;
}

function optBool(params: Obj, key: string): boolean | null {
  const raw = params[key];
  if (raw === null || raw === undefined) return null;
  if (typeof raw !== "boolean") {
    return fail("automation_gate_invalid", `${key} must be a boolean or null`);
  }
  return raw;
}

function principalKind(params: Obj): string {
  const kind = optString(params, "principal_kind").trim().toLowerCase();
  return kind || "unknown";
}

const TRUTHY = new Set(["1", "true", "yes", "on"]);
const BACKEND_KINDS = new Set(["fake", "native", "browser", "android"]);

function evaluateGate(params: Obj): Record<string, unknown> {
  const assemblyOpen = TRUTHY.has(
    optString(params, "assembly_value").trim().toLowerCase(),
  );
  const rawBackend = optString(params, "backend_value").trim().toLowerCase();
  const rawKinds = params.backend_kinds;
  if (!Array.isArray(rawKinds) || rawKinds.some((k) => typeof k !== "string")) {
    return fail(
      "automation_gate_invalid",
      "backend_kinds must be an array of strings",
    );
  }
  const allowedKinds = new Set(
    (rawKinds as string[]).map((k) => k.trim().toLowerCase()),
  );
  const backendOpen = allowedKinds.has(rawBackend) && BACKEND_KINDS.has(rawBackend);
  const kind = principalKind(params);
  const principalOpen = reqBool(params, "principal_present") && kind === "human";
  const spacePresent = reqBool(params, "space_present");
  const memberOk = optBool(params, "member_ok");
  const desktopOpen = optBool(params, "desktop_open");
  if (spacePresent !== (memberOk !== null)) {
    return fail(
      "automation_gate_invalid",
      "member_ok fact must exist iff a Space is present",
    );
  }
  if ((memberOk === true) !== (desktopOpen !== null)) {
    return fail(
      "automation_gate_invalid",
      "desktop_open fact must exist iff the member check passed",
    );
  }
  const spaceOpen = spacePresent && memberOk === true && desktopOpen === true;
  const reasons: string[] = [];
  if (!assemblyOpen) reasons.push("assembly_closed");
  if (!backendOpen) reasons.push("backend_closed");
  if (!principalOpen) reasons.push("principal_closed");
  if (!spaceOpen) reasons.push(spacePresent ? "space_closed" : "space_missing");
  return {
    allowed: assemblyOpen && backendOpen && principalOpen && spaceOpen,
    reason: reasons.join(";") || "open",
    assembly_open: assemblyOpen,
    backend_open: backendOpen,
    principal_open: principalOpen,
    space_open: spaceOpen,
    backend_kind: backendOpen ? rawBackend : null,
    principal_kind: kind,
  };
}

function evaluateObservation(params: Obj): Record<string, unknown> {
  const enabled = reqBool(params, "enabled");
  const kind = principalKind(params);
  const principalOpen = reqBool(params, "principal_present") && kind === "human";
  const reasons: string[] = [];
  if (!enabled) reasons.push("observation_disabled_by_config");
  if (!principalOpen) reasons.push("principal_closed");
  return {
    allowed: enabled && principalOpen,
    reason: reasons.join(";") || "open",
    enabled,
    principal_open: principalOpen,
    principal_kind: kind,
  };
}

export interface AutomationGateRequest {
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

export function dispatchAutomationGate(
  request: AutomationGateRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.automation_gate_space_id);
  switch (request.method) {
    case "evaluate_gate":
      return evaluateGate(params);
    case "evaluate_observation":
      return evaluateObservation(params);
    default:
      return fail(
        "unknown_method",
        `unknown automation gate method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AutomationGateRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchAutomationGate(request),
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
