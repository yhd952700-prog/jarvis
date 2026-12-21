// Plugin list visibility judgement core: the
// enable-list judgement of the plugins face
// (activatable, active or builtin entries are
// visible in registry order; historical
// placeholder rows with no module entry point,
// not builtin and not active, are hidden;
// total counts visible entries, active counts
// visible active entries, hidden counts the
// rest) as a deterministic plan. This core
// stores nothing and reads nothing -- Python
// keeps the plugin registry as single truth and
// passes typed facts only: one
// activatable/active/builtin boolean triple per
// registry entry. Plugin ids, names, versions,
// capabilities and errors never cross IPC;
// Python refills serialized plugin dicts locally
// by index.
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
// in src/gateway/plugins.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// plugin-list visibility has ONE authority; the
// Python copy is deleted. Registry order is kept:
// visible indices ascend in registry order.
// Sidecar unavailable fails closed in Python: no
// plugin list verdict is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: kernel plugins are system-global (the
// gateway owns the human gate and space_guard
// membership check) and travel under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PluginListCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "PluginListCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new PluginListCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function resolvePlan(params: Obj): Record<string, unknown> {
  const facts = Array.isArray(params.plugin_facts)
    ? params.plugin_facts
    : [];
  const visibleIndices: number[] = [];
  let active = 0;
  for (let index = 0; index < facts.length; index += 1) {
    const fact = asObj(facts[index]);
    const activatable = fact.activatable === true;
    const isActive = fact.active === true;
    const builtin = fact.builtin === true;
    if (activatable || isActive || builtin) {
      visibleIndices.push(index);
      if (isActive) active += 1;
    }
  }
  return {
    visible_indices: visibleIndices,
    total: visibleIndices.length,
    active,
    hidden: facts.length - visibleIndices.length,
  };
}

export interface PluginListRequest {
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

export function dispatchPluginList(
  request: PluginListRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.plugin_list_space_id);
  switch (request.method) {
    case "resolve":
      return resolvePlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown plugin list method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as PluginListRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchPluginList(request),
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
