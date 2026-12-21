// Skill manifest core: the skill permission-manifest
// judgement (canonical permission vocabulary check,
// files/accounts/network access-alias mapping, file-path
// and network-host rejection order, dedupe + sort,
// high-risk requires_approval subset, stored declared
// legacy ordering, install-time approval gate) as a
// deterministic unit plan. This core stores nothing and
// reads nothing -- Python keeps the declaration document,
// file paths, account providers and network hosts as
// single truth and passes typed facts only: declared
// permission vocabulary strings, access categories,
// path absolute/dotdot facts, host scheme/slash/at/space
// facts, declared-row identity indices and sort ranks,
// requires count and confirmed boolean. Detail rows,
// labels and error messages refill locally in Python.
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
// src/gateway/skill_manifest.py): the rules are JARVIS's
// own judgement, moved here verbatim so the permission
// manifest has ONE authority; the Python copy is deleted.
// The permission vocabulary below mirrors
// src/permission_center/service.py CATEGORIES (the
// permission-name single truth) and is pinned equal by
// tests/test_dual_engine_skill_manifest.py (contract
// mirror, member-policy precedent). Structural schema
// validation stays with the mature jsonschema library in
// the Python adapter (declaration shape and schema error
// wording unchanged); this core judges everything after
// the schema. Quirks preserved: unknown action beats a
// bad file path beats a bad network host; access aliases
// write->edit, use_account->use_authorized_account and
// network->scoped_network; a missing account/network
// access defaults to use_authorized_account /
// scoped_network; declared legacy rows dedupe and sort
// with permissions == requires_approval == labels.
// Sidecar unavailable fails closed in Python: normalize
// refuses with RuntimeError instead of fabricating a
// manifest or the unverified-legacy fallback.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// manifest judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SkillManifestCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SkillManifestCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SkillManifestCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asArr(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map((v) => asObj(v)) : [];
}

function asStrArr(value: unknown): string[] {
  return Array.isArray(value)
    ? value.map((v) => (typeof v === "string" ? v : ""))
    : [];
}

function asStr(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function asBool(value: unknown): boolean {
  return value === true;
}

function asInt(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value)
    ? Math.trunc(value)
    : -1;
}

// Mirror of src/permission_center/service.py CATEGORIES,
// pinned equal by tests (contract mirror).
export const PERMISSION_VOCAB = [
  "filesystem.read",
  "filesystem.create",
  "filesystem.edit",
  "filesystem.move",
  "filesystem.delete",
  "filesystem.scoped_dirs",
  "filesystem.workspace_wide",
  "computer_terminal.exec_command",
  "computer_terminal.run_script",
  "computer_terminal.install_software",
  "computer_terminal.process_manage",
  "computer_terminal.dev_env",
  "computer_terminal.computer_control",
  "browser_network.browse",
  "browser_network.search",
  "browser_network.download",
  "browser_network.upload",
  "browser_network.login_authorized",
  "browser_network.interact",
  "browser_network.scoped_network",
  "development.git",
  "development.code_edit",
  "development.build",
  "development.test",
  "development.publish",
  "development.deploy",
  "external_mcp.connect_tool",
  "external_mcp.call_tool",
  "external_mcp.manage_tool_config",
  "external_mcp.use_authorized_account",
  "agent_collaboration.call_agent",
  "agent_collaboration.dispatch_task",
  "agent_collaboration.receive_task",
  "agent_collaboration.share_files",
  "agent_collaboration.share_results",
  "agent_collaboration.manage_department",
  "communication.read_email",
  "communication.draft_email",
  "communication.send_email",
  "communication.read_message",
  "communication.send_message",
  "communication.use_channel",
  "data_management.read",
  "data_management.modify",
  "data_management.export",
  "data_management.delete",
  "data_management.manage_scoped_dirs",
] as const;

const VOCAB = new Set<string>(PERMISSION_VOCAB);

// High-risk actions: declaring one requires explicit
// install-time confirmation (deleted Python _HIGH_RISK).
const HIGH_RISK = new Set<string>([
  "filesystem.delete",
  "filesystem.workspace_wide",
  "computer_terminal.exec_command",
  "computer_terminal.run_script",
  "computer_terminal.install_software",
  "computer_terminal.computer_control",
  "browser_network.upload",
  "browser_network.login_authorized",
  "development.publish",
  "development.deploy",
  "external_mcp.use_authorized_account",
  "external_mcp.manage_tool_config",
  "communication.send_email",
  "communication.send_message",
  "data_management.delete",
  "data_management.export",
]);

const FILE_ACCESS: Record<string, string> = {
  read: "filesystem.read",
  create: "filesystem.create",
  edit: "filesystem.edit",
  write: "filesystem.edit",
  move: "filesystem.move",
  delete: "filesystem.delete",
};

const ACCOUNT_ACCESS: Record<string, string> = {
  connect_tool: "external_mcp.connect_tool",
  call_tool: "external_mcp.call_tool",
  manage_tool_config: "external_mcp.manage_tool_config",
  use_authorized_account: "external_mcp.use_authorized_account",
  use_account: "external_mcp.use_authorized_account",
};

const NETWORK_ACCESS: Record<string, string> = {
  browse: "browser_network.browse",
  search: "browser_network.search",
  download: "browser_network.download",
  upload: "browser_network.upload",
  login_authorized: "browser_network.login_authorized",
  interact: "browser_network.interact",
  scoped_network: "browser_network.scoped_network",
  network: "browser_network.scoped_network",
};

function normalizeVerdict(p: Obj): Record<string, unknown> {
  const permissions = new Set<string>();
  const actions = asStrArr(p.actions);
  for (let index = 0; index < actions.length; index++) {
    const text = actions[index].trim().toLowerCase();
    if (!VOCAB.has(text)) {
      return { error: { code: "unknown_permission", index } };
    }
    permissions.add(text);
  }
  const files = asArr(p.files);
  for (let index = 0; index < files.length; index++) {
    const mapped = FILE_ACCESS[asStr(files[index].access)];
    if (mapped) permissions.add(mapped);
    const paths = asArr(files[index].paths);
    if (paths.some((path) => asBool(path.absolute) || asBool(path.dotdot))) {
      return { error: { code: "file_path", index } };
    }
  }
  for (const row of asArr(p.accounts)) {
    const access = asStr(row.access) || "use_authorized_account";
    const mapped = ACCOUNT_ACCESS[access];
    if (mapped) permissions.add(mapped);
  }
  const network = asArr(p.network);
  for (let index = 0; index < network.length; index++) {
    const row = network[index];
    if (
      asBool(row.host_scheme) || asBool(row.host_slash) ||
      asBool(row.host_at) || asBool(row.host_space)
    ) {
      return { error: { code: "network_host", index } };
    }
    const access = asStr(row.access) || "scoped_network";
    const mapped = NETWORK_ACCESS[access];
    if (mapped) permissions.add(mapped);
  }
  const ordered = [...permissions].sort();
  return {
    permissions: ordered,
    requires_approval: ordered.filter((perm) => HIGH_RISK.has(perm)),
  };
}

function declaredVerdict(p: Obj): Record<string, unknown> {
  const seen = new Map<number, number>();
  for (const row of asArr(p.rows)) {
    const identity = asInt(row.identity);
    if (identity < 0 || seen.has(identity)) continue;
    seen.set(identity, asInt(row.rank));
  }
  const ordered = [...seen.entries()]
    .sort((a, b) => a[1] - b[1])
    .map(([identity]) => identity);
  return { ordered };
}

function approvalVerdict(p: Obj): Record<string, unknown> {
  return {
    problem: asInt(p.requires_count) > 0 && !asBool(p.confirmed),
  };
}

export interface SkillManifestRequest {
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

export function dispatchSkillManifest(
  request: SkillManifestRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.skill_manifest_space_id);
  switch (request.method) {
    case "normalize":
      return normalizeVerdict(params);
    case "declared":
      return declaredVerdict(params);
    case "approval":
      return approvalVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown skill manifest method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SkillManifestRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSkillManifest(request),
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
