// Shell CLI judgement core: the deterministic
// verdicts behind the interactive shell surface
// (src/cli/shell_commands.py) -- execute empty /
// record / unknown / call selection with handler
// exception wrapping, help target selection and
// category grouping (alias dedupe, sorted
// categories and names, total), history limit
// handling with Python slice semantics (limit 0
// keeps the whole history), set usage gate,
// agent/memory/health unimplemented help vs
// not_implemented selection, handle dispatch and
// exit-code selection, and the status / vars /
// exit / echo / clear / time / info / whoami /
// version result shapes. This core stores nothing
// and reads nothing -- Python keeps the command
// registry data, argparse registration, REPL
// input/output, brand/version/clock/id probes and
// the user's command text, arguments, variable
// values and history originals, passing typed
// facts only (probe outcomes, counts, equality
// tokens, sort ranks); originals never cross IPC
// and are refilled locally, and a probe exception
// is re-raised locally from the source this core
// selects in the old evaluation order. Cold path
// (user-triggered jarvis-cli shell); a core outage
// fails closed and no verdict is fabricated.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/cli/shell_commands.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// shell CLI judgement has ONE authority; the
// Python copy is deleted. Quirks preserved: an
// empty (whitespace-only) line records nothing;
// every non-empty line is recorded in history and
// counted before the unknown-command check, so
// unknown commands and handler failures still
// count; help dedupes aliases by command name
// and sorts categories and names; history with
// limit 0 returns the whole history (Python
// [-0:] slice) and a negative limit slices from
// that positive offset; agent/memory/health
// serve only help and report not_implemented
// otherwise; handle returns 1 for unknown and
// for ValueError, 0 otherwise.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the shell surface is
// owner-global at this seam); a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ShellCliCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ShellCliCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ShellCliCoreError(reason, message, params);
}

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function asBool(value: unknown): boolean {
  return value === true;
}

function asInt(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value)
    ? Math.trunc(value)
    : 0;
}

function errName(value: unknown): string | null {
  return typeof value === "string" && value ? value : null;
}

// --- execute ---------------------------------------------------------

function executePlanOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.strip_error)) {
    return { action: "raise", source: "strip", record: false };
  }
  if (errName(params.empty_error)) {
    return { action: "raise", source: "empty", record: false };
  }
  if (asBool(params.stripped_empty)) return { action: "empty" };
  // Recorded before split/lower/get in the old
  // order: every later failure still counts.
  if (errName(params.split_error)) {
    return { action: "raise", source: "split", record: true };
  }
  if (errName(params.parts0_error)) {
    return { action: "raise", source: "parts0", record: true };
  }
  if (errName(params.lower_error)) {
    return { action: "raise", source: "lower", record: true };
  }
  if (errName(params.args_slice_error)) {
    return { action: "raise", source: "args_slice", record: true };
  }
  if (errName(params.get_error)) {
    return { action: "raise", source: "get", record: true };
  }
  if (errName(params.cmd_truthy_error)) {
    return { action: "raise", source: "cmd_truthy", record: true };
  }
  if (!asBool(params.cmd_present)) {
    return { action: "unknown", record: true };
  }
  return { action: "call", record: true };
}

function executeWrapOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  // Handler outcome: a result passes through, an
  // exception is wrapped as a command error.
  if (asBool(params.handler_error)) return { action: "wrap_error" };
  return { action: "result" };
}

// --- help ------------------------------------------------------------

function helpOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.args_error)) {
    return { action: "raise", source: "args" };
  }
  if (asBool(params.args_truthy)) {
    if (errName(params.target_error)) {
      return { action: "raise", source: "target" };
    }
    if (errName(params.target_truthy_error)) {
      return { action: "raise", source: "target_truthy" };
    }
    const match = asInt(params.target_match);
    if (asBool(params.target_present) && match !== -1) {
      return { action: "detail", entry: match };
    }
    return { action: "unknown" };
  }
  if (errName(params.entries_error)) {
    return { action: "raise", source: "entries" };
  }
  if (errName(params.sort_error)) {
    return { action: "raise", source: "sort" };
  }
  const entries = asArr(params.entries).map(asObj);
  const seen = new Set<number>();
  const byCat = new Map<number, { catRank: number; names: { token: number; rank: number }[] }>();
  for (const entry of entries) {
    const nameToken = asInt(entry.name_token);
    if (seen.has(nameToken)) continue;
    seen.add(nameToken);
    const catToken = asInt(entry.cat_token);
    let group = byCat.get(catToken);
    if (!group) {
      group = { catRank: asInt(entry.cat_rank), names: [] };
      byCat.set(catToken, group);
    }
    group.names.push({ token: nameToken, rank: asInt(entry.name_rank) });
  }
  const groups = [...byCat.entries()]
    .sort((a, b) => a[1].catRank - b[1].catRank)
    .map(([catToken, group]) => ({
      cat_token: catToken,
      name_tokens: group.names
        .sort((a, b) => a.rank - b.rank)
        .map((name) => name.token),
    }));
  return { action: "list", total: seen.size, groups };
}

// --- history ---------------------------------------------------------

function historyOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.args_error)) {
    return { action: "raise", source: "args" };
  }
  const total = Math.max(0, asInt(params.history_len));
  let limit = 20n;
  if (asBool(params.args_truthy)) {
    if (errName(params.limit_error)) {
      return { action: "raise", source: "limit" };
    }
    try {
      limit = BigInt(String(params.limit_value ?? "20"));
    } catch {
      return { action: "raise", source: "limit" };
    }
  }
  if (errName(params.len_error)) {
    return { action: "raise", source: "len" };
  }
  // Python history[-limit:]: limit>0 keeps the
  // last limit entries; limit==0 is [-0:] which
  // is the whole list; limit<0 slices from the
  // positive offset -limit.
  const len = BigInt(total);
  let start: bigint;
  if (limit > 0n) {
    start = len > limit ? len - limit : 0n;
  } else if (limit === 0n) {
    start = 0n;
  } else {
    const offset = -limit;
    start = offset < len ? offset : len;
  }
  const startNum = Number(start);
  return {
    action: "slice",
    start: startNum,
    count: total - startNum,
    total,
  };
}

// --- set / unimplemented ----------------------------------------------

function setOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.args_len_error)) {
    return { action: "raise", source: "args_len" };
  }
  if (asInt(params.args_len) < 2) return { action: "usage" };
  return { action: "set" };
}

function unimplementedOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.args_error)) {
    return { action: "raise", source: "args" };
  }
  if (!asBool(params.args_truthy)) return { action: "help" };
  if (errName(params.first_error)) {
    return { action: "raise", source: "first" };
  }
  if (params.first_eq_help === true) return { action: "help" };
  return { action: "not_implemented" };
}

// --- assemble (simple handler shapes) ----------------------------------

const ASSEMBLE_KINDS = new Set([
  "exit", "status", "echo", "vars", "clear",
  "time", "info", "whoami", "version",
]);

function assembleOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const kind = String(params.kind || "");
  if (!ASSEMBLE_KINDS.has(kind)) {
    return fail("unknown_kind", `unknown shell assemble kind: ${kind}`);
  }
  if (kind === "status") {
    return {
      shape: "status",
      commands_executed: params.commands_executed ?? null,
      history_size: asInt(params.history_size),
      variables_count: asInt(params.variables_count),
      running: asBool(params.running),
    };
  }
  if (kind === "exit") {
    return {
      shape: "exit",
      running: false,
      commands_executed: params.commands_executed ?? null,
    };
  }
  if (kind === "vars") {
    return { shape: "vars", count: asInt(params.count) };
  }
  return { shape: kind };
}

// --- handle ------------------------------------------------------------

function handlePlanOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.truthy_error)) {
    return { action: "raise", source: "truthy" };
  }
  if (!asBool(params.truthy)) return { action: "interactive" };
  if (errName(params.eq_start_error)) {
    return { action: "raise", source: "eq_start" };
  }
  if (params.eq_start === true) return { action: "interactive" };
  if (errName(params.eq_exec_error)) {
    return { action: "raise", source: "eq_exec" };
  }
  if (params.eq_exec === true) return { action: "exec" };
  if (errName(params.eq_history_error)) {
    return { action: "raise", source: "eq_history" };
  }
  if (params.eq_history === true) return { action: "history" };
  if (errName(params.eq_help_error)) {
    return { action: "raise", source: "eq_help" };
  }
  if (params.eq_help === true) return { action: "help" };
  return { action: "unknown" };
}

function handleOutcomeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const outcome = String(params.outcome || "");
  if (outcome === "ok") return { exit_code: 0, print_kind: "result" };
  if (outcome === "value_error") {
    return { exit_code: 1, print_kind: "error" };
  }
  if (outcome === "unknown") {
    return { exit_code: 1, print_kind: "unknown" };
  }
  return fail("unknown_outcome", `unknown shell outcome: ${outcome}`);
}

// --- dispatch ----------------------------------------------------------

export interface ShellCliRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchShellCli(
  request: ShellCliRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.shell_cli_space_id);
  switch (request.method) {
    case "execute_plan":
      return executePlanOp(params);
    case "execute_wrap":
      return executeWrapOp(params);
    case "help":
      return helpOp(params);
    case "history":
      return historyOp(params);
    case "set":
      return setOp(params);
    case "unimplemented":
      return unimplementedOp(params);
    case "assemble":
      return assembleOp(params);
    case "handle_plan":
      return handlePlanOp(params);
    case "handle_outcome":
      return handleOutcomeOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown shell-cli method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ShellCliRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchShellCli(request),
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
