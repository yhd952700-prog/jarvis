// MCP preset status judgement core: the status
// judgement of the MCP preset catalog (catalog
// lookup by stripped id with first-match wins,
// four-state status priority not_added >
// added_disabled > connected >
// enabled_undiscovered over the first same-name
// registered entry, discovered-tool selection of
// dict entries with a truthy name in order,
// credential_configured tri-state -- null when no
// credential is required or the vault entry list is
// unconfirmable, else reference membership --,
// command-line part order plan, and install env
// inclusion) as a deterministic unit plan. This
// core stores nothing and reads nothing -- Python
// keeps the catalog, server registry, discovery
// cache and vault entry names as single truth and
// passes typed facts only: same-name match and
// enabled truthiness booleans, per-tool dict/name
// presence booleans, credential requirement and
// reference-membership booleans, argument count,
// and catalog id-match booleans. Catalog text,
// server names, tool names and credential
// references never cross IPC; Python refills them
// locally. Store IO (registry/discovery/vault
// listing) stays Python.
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
// in src/mcp_client/presets.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// MCP preset status has ONE authority; the Python
// copy is deleted. Quirks preserved: the first
// same-name registered entry decides added/enabled
// even when a later entry differs; discovered
// tools are selected regardless of status (a
// not_added preset still reports cached tools);
// credential_configured is null, never a guess,
// when the vault cannot be confirmed. Sidecar
// unavailable fails closed in Python: no status
// is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: the preset catalog has no Space of its own
// (the gateway owns owner-only access) and travels
// under the global_legacy envelope; a payload
// claiming a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class McpPresetCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "McpPresetCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new McpPresetCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function boolList(value: unknown): boolean[] {
  return Array.isArray(value) ? value.map((item) => item === true) : [];
}

function statusPlan(params: Obj): Record<string, unknown> {
  const match = boolList(params.server_match);
  const enabledFlags = boolList(params.server_enabled);
  const entryIndex = match.indexOf(true);
  const added = entryIndex >= 0;
  const enabled = added && enabledFlags[entryIndex] === true;
  const toolFacts = Array.isArray(params.tools) ? params.tools : [];
  const toolIndices: number[] = [];
  toolFacts.forEach((raw, index) => {
    const tool = asObj(raw);
    if (tool.is_dict === true && tool.name_present === true) {
      toolIndices.push(index);
    }
  });
  let status: string;
  if (!added) {
    status = "not_added";
  } else if (!enabled) {
    status = "added_disabled";
  } else if (toolIndices.length > 0) {
    status = "connected";
  } else {
    status = "enabled_undiscovered";
  }
  const requires = params.requires_credential === true;
  let configured: boolean | null = null;
  if (requires && params.credential_refs_present === true) {
    configured = params.credential_member === true;
  }
  const argCount =
    typeof params.arg_count === "number" &&
    Number.isFinite(params.arg_count) &&
    params.arg_count > 0
      ? Math.floor(params.arg_count)
      : 0;
  const partIndices: number[] = [];
  for (let index = 0; index <= argCount; index += 1) {
    partIndices.push(index);
  }
  return {
    status,
    added,
    enabled,
    tool_indices: toolIndices,
    requires_credential: requires,
    credential_configured: configured,
    part_indices: partIndices,
  };
}

function listPlan(params: Obj): Record<string, unknown> {
  const presets = Array.isArray(params.presets) ? params.presets : [];
  return { plans: presets.map((raw) => statusPlan(asObj(raw))) };
}

function getPlan(params: Obj): Record<string, unknown> {
  return { index: boolList(params.id_match).indexOf(true) };
}

function installPlan(params: Obj): Record<string, unknown> {
  return { include_env: params.env_present === true };
}

export interface McpPresetRequest {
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

export function dispatchMcpPreset(
  request: McpPresetRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.mcp_preset_space_id);
  switch (request.method) {
    case "status":
      return statusPlan(params);
    case "list":
      return listPlan(params);
    case "get":
      return getPlan(params);
    case "install":
      return installPlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown mcp preset method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as McpPresetRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchMcpPreset(request),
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
