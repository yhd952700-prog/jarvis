// Governance dispatch judgement core: which channel a data
// classification level may travel on (sensitive work is local
// only, never cloud fallback), and which risk category a tool
// name falls into for the per-Bot whitelist default (high-risk
// categories denied until the Owner grants them one by one).
// Deterministic judgement only: this core reads no files and
// stores nothing -- Python keeps the persisted governance state
// (pause / emergency stop / whitelists / claims), the audit
// chain, and the credential scrubbing as single truth. Only
// system facts cross IPC: the level string and the tool name --
// never user content, never credentials, never a Bot key.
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
// the deleted Python judgement in src/ai/governance_control.py):
// - The guard rules are JARVIS's own judgement, moved here
//   verbatim so the dispatch/category verdict has ONE authority;
//   the Python copy is deleted. Quirks preserved: an unknown or
//   empty level is judged "internal" (conservative, never
//   public); level matching trims and lower-cases; tool category
//   rules match in external_send, file_delete, computer_control
//   order (first match wins, so a name matching several rules
//   takes the earliest category); credentials_in_context is
//   false at every level.
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: a non-string
//   level/tool_name (other than null/absent level, which the
//   deleted Python read as internal) is refused, never silently
//   judged as a public dispatch or a general tool.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls have no single Space and travel
//   under the global_legacy bucket, which grants nothing.
//   Sidecar unavailable fails closed in Python: classify and
//   tool-category raise a 503 GovernanceError (no fabricated
//   cloud fallback, no fabricated general category), the
//   whitelist default check denies, and an explicit whitelist
//   or the emergency stop never reaches this core.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class GovernanceDispatchCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "GovernanceDispatchCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new GovernanceDispatchCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const DATA_LEVELS = ["public", "internal", "sensitive"];

function classifyDispatch(params: Obj): Record<string, unknown> {
  const raw = params.level;
  if (raw !== null && raw !== undefined && typeof raw !== "string") {
    return fail(
      "governance_dispatch_invalid",
      "level must be a string or null",
    );
  }
  let lvl = String(raw || "internal").trim().toLowerCase();
  if (!DATA_LEVELS.includes(lvl)) {
    lvl = "internal";
  }
  if (lvl === "sensitive") {
    return {
      level: lvl,
      channel: "trusted_local_only",
      model_policy: "local_ollama_only",
      cloud_fallback: false,
      credentials_in_context: false,
    };
  }
  if (lvl === "public") {
    return {
      level: lvl,
      channel: "any",
      model_policy: "any_routed_model",
      cloud_fallback: true,
      credentials_in_context: false,
    };
  }
  return {
    level: lvl,
    channel: "trusted",
    model_policy: "routed_model",
    cloud_fallback: true,
    credentials_in_context: false,
  };
}

const HIGH_RISK_CATEGORIES = [
  "external_send",
  "file_delete",
  "computer_control",
];

const TOOL_CATEGORY_RULES: Array<[string, RegExp]> = [
  [
    "external_send",
    /(send|publish|post|forward|email|message|notify|webhook)/i,
  ],
  ["file_delete", /(delete|remove|unlink|rmdir|trash|purge)/i],
  [
    "computer_control",
    /(computer|desktop|mouse|keyboard|click|type_text|screenshot|host_command|shell|exec|gui)/i,
  ],
];

function toolCategory(params: Obj): Record<string, unknown> {
  const raw = params.tool_name;
  if (typeof raw !== "string") {
    return fail(
      "governance_dispatch_invalid",
      "tool_name must be a string",
    );
  }
  for (const [category, pattern] of TOOL_CATEGORY_RULES) {
    if (pattern.test(raw)) {
      return {
        category,
        high_risk: HIGH_RISK_CATEGORIES.includes(category),
      };
    }
  }
  return { category: "general", high_risk: false };
}

export interface GovernanceDispatchRequest {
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

export function dispatchGovernanceDispatch(
  request: GovernanceDispatchRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.governance_dispatch_space_id);
  switch (request.method) {
    case "classify_dispatch":
      return classifyDispatch(params);
    case "tool_category":
      return toolCategory(params);
    default:
      return fail(
        "unknown_method",
        `unknown governance dispatch method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as GovernanceDispatchRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchGovernanceDispatch(request),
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
