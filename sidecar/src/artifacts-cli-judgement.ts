// Artifacts-CLI judgement core: the deterministic
// verdicts behind src/artifacts/cli.py -- byte-size
// dash fallback, workspace existence gate, by-key
// (execution/goal) lookup/output selection, file /
// usage / cleanup output-branch selection, row
// field-shape selection, and main() missing-db /
// open-error / command-dispatch / handler-outcome
// selection, in old short-circuit order. The former
// Python judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python probes staged in the old order (argparse,
// index/report calls, filesystem existence, truthiness
// and counts), extracting typed facts only: booleans,
// counts, equality flags and probe error sources.
// Paths, ids, row text, exception text/reprs and
// display strings never cross IPC and are refilled
// locally; argparse, SQLite index access, report
// aggregation, table rendering and printing stay
// Python probe/execution work. A core outage fails
// closed: no verdict is fabricated.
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
// Python probes stay Python; only their typed
// facts enter IPC. Quirks preserved: missing index
// db is exit 0 (json or text), open DatabaseError
// is exit 1, unknown command and caught handler
// errors (ValueError / DatabaseError /
// SidecarUnavailableError) are exit 2, cleanup is
// suggestions only, file history shows one row
// unless --history. Narrowing registered: command
// equality and container counts are exact probes
// (str/container subclass hooks not honoured beyond
// the probed truthiness/count facts; counts are
// probed up front where the legacy code tested
// container truthiness lazily).
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: artifacts-CLI calls carry no Space claim
// (the legacy API has none) and travel under the
// global_legacy envelope. A payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ArtifactsCliCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ArtifactsCliCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ArtifactsCliCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(
  params: Record<string, unknown>,
): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts", "artifacts_cli error_source is not a name");
  }
  return value;
}

function boolFact(
  params: Record<string, unknown>, name: string,
): boolean {
  const value = params[name];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `artifacts_cli ${name} is not boolean`);
  }
  return value;
}

function countFact(
  params: Record<string, unknown>, name: string,
): number {
  const value = params[name];
  if (typeof value !== "number"
      || !Number.isInteger(value) || value < 0) {
    return fail(
      "bad_facts", `artifacts_cli ${name} is not a count`);
  }
  return value;
}

function judgePhase(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return { action: "raise", source };
  switch (params.phase) {
    case "fmt_bytes": {
      if (boolFact(params, "is_none")) return { action: "dash" };
      if (params.outcome === "ok") return { action: "value" };
      if (params.outcome === "byte_error") return { action: "dash" };
      if (params.outcome === "other") return { action: "raise", source: "format" };
      return fail("bad_facts", "artifacts_cli fmt outcome unknown");
    }
    case "resolve_workspace":
      return boolFact(params, "is_dir")
        ? { action: "ok" } : { action: "raise_workspace" };
    case "by_key_kind":
      if (params.kind === "execution") {
        return { action: "kind", command: "execution",
          key_attr: "execution_id", lookup: "artifacts_for_execution",
          empty_id: "execution_empty", title_id: "execution_title" };
      }
      if (params.kind === "goal") {
        return { action: "kind", command: "goal",
          key_attr: "goal_id", lookup: "artifacts_for_goal",
          empty_id: "goal_empty", title_id: "goal_title" };
      }
      return fail("bad_facts", "artifacts_cli by_key kind unknown");
    case "by_key_lookup":
      return { action: "lookup",
        latest_only: !boolFact(params, "all_versions") };
    case "by_key_output": {
      if (boolFact(params, "as_json")) return { action: "json" };
      return countFact(params, "count") === 0
        ? { action: "empty" } : { action: "table" };
    }
    case "file_output": {
      const count = countFact(params, "count");
      const history = params.history === null || params.history === undefined
      ? null : boolFact(params, "history");
      const executions = countFact(params, "executions_count");
      if (boolFact(params, "as_json")) return { action: "json" };
      if (count === 0) return { action: "empty" };
      return { action: "table",
        history_count: history === null ? null : history ? count : Math.min(count, 1),
        executions_branch: executions > 0 };
    }
    case "file_history": {
      const history = boolFact(params, "history");
      const count = countFact(params, "count");
      return { history_count: history ? count : Math.min(count, 1) };
    }
    case "usage_output": {
      if (boolFact(params, "as_json")) return { action: "json" };
      if (countFact(params, "directories_count") === 0) {
        return { action: "no_directories" };
      }
      return countFact(params, "largest_count") > 0
        ? { action: "directories_largest" }
        : { action: "directories" };
    }
    case "cleanup_output": {
      const journal = boolFact(params, "journal_present");
      if (boolFact(params, "as_json")) return { action: "json" };
      if (countFact(params, "count") === 0) {
        return { action: "empty", journal_note: !journal };
      }
      return { action: "list", journal_note: !journal };
    }
    case "row_fields": {
      const fields: Record<string, string[]> = {
        state: ["path", "version", "size", "recorded_at", "status", "task"],
        history: ["path", "version", "size", "recorded_at", "status",
          "execution", "task"],
        execution: ["execution_id", "goal_id", "first_seen", "last_seen",
          "max_version", "task_names"],
        directory: ["directory", "files", "bytes"],
        largest: ["path", "size", "version", "recorded_at", "status"],
      };
      const chosen = fields[String(params.kind)];
      if (!chosen) {
        return fail("bad_facts", "artifacts_cli row kind unknown");
      }
      return { action: "fields", fields: chosen };
    }
    case "main_db":
      return boolFact(params, "exists")
        ? { action: "open" } : { action: "missing" };
    case "main_missing":
      return boolFact(params, "as_json")
        ? { action: "missing_json" } : { action: "missing_text" };
    case "main_open":
      if (params.outcome === "ok") return { action: "dispatch" };
      if (params.outcome === "database_error") {
        return { action: "return_one" };
      }
      if (params.outcome === "other") {
        return { action: "raise", source: "open" };
      }
      return fail("bad_facts", "artifacts_cli open outcome unknown");
    case "main_dispatch": {
      for (const name of ["execution", "file", "goal", "usage", "cleanup"]) {
        if (boolFact(params, `eq_${name}`)) {
          return { action: "handler", handler: name };
        }
      }
      return { action: "return_two" };
    }
    case "main_outcome": {
      if (!boolFact(params, "has_exc")) return { action: "pass" };
      const caught = boolFact(params, "is_value")
        || boolFact(params, "is_database")
        || boolFact(params, "is_sidecar");
      return caught ? { action: "return_two" }
        : { action: "raise", source: "handler" };
    }
    default:
      return fail(
        "unknown_phase",
        `unknown artifacts_cli phase: ${String(params.phase)}`);
  }
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "cli") {
    return fail(
      "unknown_method",
      `unknown artifacts_cli method: ${method}`);
  }
  return judgePhase(params);
}

export interface ArtifactsCliRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchArtifactsCli(
  request: ArtifactsCliRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.artifacts_cli_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ArtifactsCliRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchArtifactsCli(request),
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
