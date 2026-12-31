// Agent CLI judgement core: the deterministic
// verdicts behind AgentManager in
// src/cli/agent_commands.py -- list role/status
// truthiness filtering with total counted
// before offset/limit pagination slicing,
// create config truthiness fallback and initial
// idle status, get/delete/status/metrics/logs
// existence gates, run/stop unconditional
// status transitions (any current state may run
// or stop) with run total_tasks increment, and
// the metrics/logs unavailable verdicts (null
// fields / empty entries, never fabricated).
// The former Python judgement is deleted; this
// core is the ONE authority. It stores nothing
// and reads nothing -- Python probes staged in
// the old order, extracting typed facts only:
// role/status equality booleans, existence and
// config-truthiness booleans, the total_tasks
// integer and the transition kind code. Name,
// role, description, config, id, task and level
// text never cross IPC and are refilled
// locally; uuid, clock and argparse stay Python
// executor work. A core outage fails closed:
// no verdict is fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python equality/truthiness probes stay Python;
// only their typed facts enter IPC. Narrowing
// registered: bounded plain records with integer
// total_tasks and bounded integer limit/offset.
// Quirks preserved: empty role/status filters
// disable filtering; list total is counted
// before pagination slicing; run/stop ignore
// the current status; metrics/logs report
// unavailable instead of invented values.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: agent CLI records are not bound
// to a Space, so calls travel under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class AgentCliCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "AgentCliCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new AgentCliCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `agent cli fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `agent cli fact ${key} is not an integer`);
  }
  return value;
}

// Python slice indices for seq[start:stop] with
// either bound possibly negative / out of range.
function sliceIndices(
  length: number, start: number | null, stop: number | null,
): number[] {
  const clamp = (value: number): number => {
    const adjusted = value < 0 ? value + length : value;
    return Math.min(Math.max(adjusted, 0), length);
  };
  const from = start === null ? 0 : clamp(start);
  const to = stop === null ? length : clamp(stop);
  const out: number[] = [];
  for (let index = from; index < to; index += 1) out.push(index);
  return out;
}

function judgeList(params: Record<string, unknown>): Verdict {
  const hasRole = boolFact(params, "has_role_filter");
  const hasStatus = boolFact(params, "has_status_filter");
  const limitIsInt = boolFact(params, "limit_is_int");
  const offsetIsInt = boolFact(params, "offset_is_int");
  const limit = intFact(params, "limit");
  const offset = intFact(params, "offset");
  const matched = asArr(params.entries)
    .map((raw, index) => ({ entry: asObj(raw), index }))
    .filter(({ entry }) =>
      (!hasRole || boolFact(entry, "role_eq"))
      && (!hasStatus || boolFact(entry, "status_eq")));
  if (!limitIsInt || !offsetIsInt) {
    return { action: "raise_slice" };
  }
  const page = sliceIndices(
    matched.length, offset, offset + limit);
  return {
    action: "ok",
    total: matched.length,
    order: page.map((position) => matched[position].index),
  };
}

function judgeCreate(params: Record<string, unknown>): Verdict {
  return {
    action: "create",
    use_config: boolFact(params, "config_truthy"),
    status: "idle",
  };
}

function judgeExists(params: Record<string, unknown>): Verdict {
  return { found: boolFact(params, "exists") };
}

function judgeTransition(
  params: Record<string, unknown>,
): Verdict {
  const exists = boolFact(params, "exists");
  const kind = intFact(params, "kind");
  const totalTasks = intFact(params, "total_tasks");
  if (!exists) return { found: false };
  if (kind === 0) {
    // run: unconditional, increments total_tasks.
    return {
      found: true, status: "running",
      total_tasks: totalTasks + 1,
    };
  }
  if (kind === 1) {
    // stop: unconditional, count unchanged.
    return {
      found: true, status: "stopped",
      total_tasks: totalTasks,
    };
  }
  return fail(
    "bad_facts", `agent cli transition kind ${kind} unknown`);
}

function judgeUnavailable(
  params: Record<string, unknown>,
): Verdict {
  return {
    found: boolFact(params, "exists"),
    unavailable: true,
  };
}

function judge(
  method: string, params: Record<string, unknown>,
): Verdict {
  if (method !== "agent_cli") {
    return fail(
      "unknown_method", `unknown agent cli method: ${method}`);
  }
  switch (params.phase) {
    case "list": return judgeList(params);
    case "create": return judgeCreate(params);
    case "exists": return judgeExists(params);
    case "transition": return judgeTransition(params);
    case "metrics": return judgeUnavailable(params);
    case "logs": return judgeUnavailable(params);
    default:
      return fail(
        "unknown_phase",
        `unknown agent cli phase: ${String(params.phase)}`);
  }
}

export interface AgentCliRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail(
      "space_mismatch",
      "payload space does not match envelope space");
  }
}

export function dispatchAgentCli(
  request: AgentCliRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.agent_cli_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AgentCliRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchAgentCli(request),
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
