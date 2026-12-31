// Registry field judgement core: the deterministic
// verdicts behind workbench Bot registry fields --
// the mascot avatar_id whitelist with the
// chief-only jarvis-family-00 gate, and the
// memory_scope whitelist with the private default.
// This core stores nothing and reads nothing --
// Python keeps the field values and passes typed
// facts only: empty/custom/mascot/chief and
// empty/known-scope equality probes, the
// allow_chief boolean, and conversion/probe error
// steps. The avatar_id and memory_scope values
// themselves never cross IPC; the cleaned value
// and the error message are refilled locally.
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
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/workbench/store.py validate_avatar_id and
// validate_memory_scope): the rules are JARVIS's
// own judgement, moved here verbatim so registry
// field validation has ONE authority; the Python
// copy is deleted. Quirks preserved: both fields
// coerce through str(value or "") then strip
// (memory_scope also lowercases), so 0/False/None
// read as empty; avatar_id is case-sensitive
// (CUSTOM is invalid) while memory_scope is not;
// jarvis-family-00 passes only with allow_chief;
// an empty memory_scope defaults to private
// instead of erroring; conversion and probe
// errors replay as the original Python exception
// in the old evaluation order, and an earlier
// pass wins over a later probe the old
// short-circuit never ran. Sidecar unavailable
// fails closed in Python: no registry verdict is
// fabricated and no Bot is created or patched.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: registry field validation is owner-global
// at this seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class RegistryFieldsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "RegistryFieldsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new RegistryFieldsCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asBool(value: unknown): boolean {
  return value === true;
}

function asInt(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value)
    ? Math.trunc(value)
    : -1;
}

function errorVerdict(fact: string): Obj {
  return { outcome: "error", fact };
}

// Probe steps in the deleted Python evaluation
// order; a step error only decides when no
// earlier probe already passed (the old
// short-circuit never ran the later probes).
const AVATAR_STEP_FACTS = [
  "convert", "empty", "custom", "mascot", "allow_chief", "chief",
];
const SCOPE_STEP_FACTS = ["convert", "empty", "scopes"];

function avatarPlan(params: Obj): Obj {
  const step = asInt(params.error_step);
  if (asBool(params.convert_error) || step === 0) {
    return errorVerdict("convert");
  }
  if (asBool(params.is_empty)) return { outcome: "ok" };
  if (step === 1) return errorVerdict(AVATAR_STEP_FACTS[1]);
  if (asBool(params.is_custom)) return { outcome: "ok" };
  if (step === 2) return errorVerdict(AVATAR_STEP_FACTS[2]);
  if (asBool(params.in_mascot)) return { outcome: "ok" };
  if (step === 3) return errorVerdict(AVATAR_STEP_FACTS[3]);
  if (step === 4) return errorVerdict(AVATAR_STEP_FACTS[4]);
  if (step === 5) return errorVerdict(AVATAR_STEP_FACTS[5]);
  if (asBool(params.allow_chief) && asBool(params.is_chief)) {
    return { outcome: "ok" };
  }
  return { outcome: "invalid" };
}

function memoryScopePlan(params: Obj): Obj {
  const step = asInt(params.error_step);
  if (asBool(params.convert_error) || step === 0) {
    return errorVerdict("convert");
  }
  if (asBool(params.is_empty)) return { outcome: "default" };
  if (step === 1) return errorVerdict(SCOPE_STEP_FACTS[1]);
  if (asBool(params.in_scopes)) return { outcome: "ok" };
  if (step === 2) return errorVerdict(SCOPE_STEP_FACTS[2]);
  return { outcome: "invalid" };
}

export interface RegistryFieldsRequest {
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

export function dispatchRegistryFields(
  request: RegistryFieldsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.registry_fields_space_id);
  switch (request.method) {
    case "avatar_id":
      return avatarPlan(params);
    case "memory_scope":
      return memoryScopePlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown registry field method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as RegistryFieldsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchRegistryFields(request),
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
