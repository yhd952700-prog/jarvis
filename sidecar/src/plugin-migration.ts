// Legacy-plugin migratability judgement core: the blocker
// order (declared-network credential gate, module-level
// third-party hard dependency, subprocess, fixed-path write,
// cross-call stateful data) and the migratable notes
// selection (network declaration, guarded optional imports,
// caller-parameter writes, cache/derived/config state) as a
// deterministic verdict. This core stores nothing and reads
// nothing -- Python keeps the AST analysis, inventory and
// conversion as single truth, and passes presence booleans
// only. Plugin names, import/call/attribute names, source
// texts, file paths and credentials never cross IPC;
// user-facing reason texts are refilled locally in Python
// from the verdict kind.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT",
// covered by the repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/gateway/plugin_migration.py):
// - The migratability rules are JARVIS's own judgement,
//   moved here verbatim so the verdict has ONE authority;
//   the Python copy is deleted. Quirks preserved:
//   needs_network is reported on every verdict (blocked
//   included), the credential gate only blocks when network
//   is declared (real network calls alone never block),
//   notes accumulate in network/optional/write/soft-state
//   order and surface only on the migratable verdict, and
//   the first blocker in order wins.
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a Space
//   must claim the envelope Space. Calls travel under the
//   global_legacy bucket, which grants nothing (the legacy
//   plugin tree is global). Sidecar unavailable fails
//   closed in Python: the call raises and no migratability
//   verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class PluginMigrationCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "PluginMigrationCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new PluginMigrationCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function classify(params: Obj): Record<string, unknown> {
  const declared = params.requires_internet === true;
  const needsNetwork = declared || params.has_network_calls === true;
  const notes: string[] = [];
  if (needsNetwork) {
    if (declared && params.credential_gated === true) {
      return {
        status: "blocked_network",
        needs_network: true,
        reason_kind: "blocked_network",
        notes,
      };
    }
    notes.push("network");
  }
  if (params.has_third_party === true) {
    return {
      status: "blocked_third_party_deps",
      needs_network: needsNetwork,
      reason_kind: "blocked_third_party_deps",
      notes,
    };
  }
  if (params.has_optional === true) notes.push("optional");
  if (params.subprocess === true) {
    return {
      status: "blocked_file_io",
      needs_network: needsNetwork,
      reason_kind: "blocked_subprocess",
      notes,
    };
  }
  if (params.has_fixed_write === true) {
    return {
      status: "blocked_file_io",
      needs_network: needsNetwork,
      reason_kind: "blocked_fixed_write",
      notes,
    };
  }
  if (params.has_param_write === true) notes.push("param_write");
  if (params.has_data_state === true) {
    return {
      status: "blocked_stateful",
      needs_network: needsNetwork,
      reason_kind: "blocked_stateful",
      notes,
    };
  }
  if (params.has_soft_state === true) notes.push("soft_state");
  return {
    status: "migratable",
    needs_network: needsNetwork,
    reason_kind: "migratable",
    notes,
  };
}

export interface PluginMigrationRequest {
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

export function dispatchPluginMigration(
  request: PluginMigrationRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.plugin_migration_space_id);
  switch (request.method) {
    case "classify":
      return classify(params);
    default:
      return fail(
        "unknown_method",
        `unknown plugin migration method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as PluginMigrationRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchPluginMigration(request),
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
