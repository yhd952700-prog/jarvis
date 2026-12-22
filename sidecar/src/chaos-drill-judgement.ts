// Chaos drill judgement core: the deterministic
// verdict behind the fault self-healing drill
// surface (src/reliability/chaos_drill.py
// run_chaos_drill, run owner-triggered from the
// ops console POST /chaos-drill and recorded in
// the ops single ledger) -- stand-in child ready
// gate, persisted counter increments across a
// kill/restart, outage error present with the
// pending queue preserved, recovery payload ok,
// disk-full classification with the prior file
// intact, database lock busy with row count and
// integrity after release, per-scenario
// passed/failed with detail source, 300-char
// error truncation and Python round-half-even
// duration, and report counts with the
// ready/degraded tier. This core stores nothing
// and reads nothing -- Python keeps error text /
// detail text / paths / queue content and passes
// typed facts only (probe outcomes, numeric kind
// plus decimal string, status enums, elapsed
// milliseconds); original text never crosses IPC
// and is refilled locally. Chaos drill is a cold
// path (one owner-triggered drill on isolated
// temp-dir stand-ins, not the approval decision
// / RBAC / credential surface; owner gating by
// the gateway caller, disk/busy classification
// probes by the mature Python classifiers before
// this surface); a core outage fails closed and
// no drill verdict or report is fabricated.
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
// compliance/DUAL-ENGINE-SBOM.json. Upstream source
// was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/reliability/chaos_drill.py): the rules
// are JARVIS's own judgement, moved here verbatim
// so chaos drill judgement has ONE authority; the
// Python copy is deleted. Quirks preserved: check
// precedence follows the old raise order
// (reachable before queue-lost, not-classified
// before damaged, busy before rows/integrity);
// a non-numeric persisted count replays the old
// TypeError from ``before + 1``; bool counts as
// int and float/int equality is numeric; error
// text keeps at most 300 code points; duration
// is Python round-half-even of elapsed
// milliseconds; an empty scenario list tiers
// ready (passed == total). Narrowing registered:
// stand-in subprocess / loopback HTTP / temp
// file / SQLite IO, uuid and timestamps, and ops
// ledger persistence stay Python data plane; only
// drill judgement moved. A contract failure is
// never swallowed as a failed scenario.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: judgement travels under the global_legacy
// envelope (the chaos drill surface is
// owner-global at this seam); a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ChaosDrillCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ChaosDrillCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ChaosDrillCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function verdict(ok: boolean, failure: string | null): Obj {
  return { error: null, code: null, ok, failure, error_kind: null };
}

interface NumFact {
  kind: string;
  num: string;
}

function numFact(value: unknown): NumFact {
  const obj = asObj(value);
  return {
    kind: typeof obj.kind === "string" ? obj.kind : "",
    num: typeof obj.num === "string" ? obj.num : "",
  };
}

function isIntKind(kind: string): boolean {
  return kind === "int" || kind === "bool";
}

// Python ``after != before + 1`` over JSON-shaped counts:
// int/bool arithmetic is exact (BigInt), float mixes are
// numeric, a non-numeric ``before`` replays TypeError, a
// non-numeric ``after`` simply never equals the sum.
function processCountOp(params: Obj): Obj {
  const before = numFact(params.before);
  const after = numFact(params.after);
  if (!isIntKind(before.kind) && before.kind !== "float") {
    return { error: null, code: null, ok: false, failure: null,
      error_kind: "TypeError", error_before_kind: before.kind };
  }
  let equal = false;
  if (isIntKind(before.kind) && isIntKind(after.kind)) {
    equal = BigInt(after.num || "0") === BigInt(before.num || "0") + 1n;
  } else if (isIntKind(after.kind) || after.kind === "float") {
    equal = Number(after.num) === Number(before.num) + 1;
  }
  return verdict(equal, equal ? null : "count");
}

function dbRecoveredOp(params: Obj): Obj {
  const rows = numFact(params.rows);
  const rowsOk = isIntKind(rows.kind)
    ? BigInt(rows.num || "0") === 2n
    : rows.kind === "float" && Number(rows.num) === 2;
  const ok = rowsOk && params.integrity_ok === true;
  return verdict(ok, ok ? null : "rows_integrity");
}

// Python round() on a float: half-even on the exact
// binary value. Elapsed milliseconds are non-negative
// in production; the sign handling keeps the helper
// total for differential probes.
function roundHalfEven(value: number): number {
  if (!Number.isFinite(value)) return value;
  const floor = Math.floor(value);
  const diff = value - floor;
  if (diff < 0.5) return floor;
  if (diff > 0.5) return floor + 1;
  return floor % 2 === 0 ? floor : floor + 1;
}

function scenarioOp(params: Obj): Obj {
  const failed = params.failed === true;
  const errorLen = typeof params.error_len === "number"
    ? params.error_len : 0;
  const elapsed = Number(params.elapsed_ms);
  return {
    error: null, code: null,
    status: failed ? "failed" : "passed",
    detail_source: failed
      ? "failed"
      : params.detail_present === true ? "evidence" : "default",
    error_keep: Math.min(Math.max(errorLen, 0), 300),
    duration_ms: roundHalfEven(elapsed),
  };
}

function reportOp(params: Obj): Obj {
  const statuses = Array.isArray(params.statuses)
    ? params.statuses : [];
  const passed = statuses.filter((s) => s === "passed").length;
  const total = statuses.length;
  return {
    error: null, code: null,
    counts: { total, passed, failed: total - passed },
    tier: passed === total ? "ready" : "degraded",
  };
}

// --- dispatch -------------------------------------------------------

export interface ChaosDrillRequest {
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

export function dispatchChaosDrill(
  request: ChaosDrillRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.chaos_drill_space_id);
  switch (request.method) {
    case "spawn_ready": {
      const ok = params.ready_present === true;
      return verdict(ok, ok ? null : "not_ready");
    }
    case "process_count":
      return processCountOp(params);
    case "network_outage":
      if (params.error_present !== true) {
        return verdict(false, "reachable");
      }
      if (params.queue_preserved !== true) {
        return verdict(false, "queue_lost");
      }
      return verdict(true, null);
    case "network_recovered": {
      const ok = params.ok_is_true === true;
      return verdict(ok, ok ? null : "not_recovered");
    }
    case "disk":
      if (params.classified !== true) {
        return verdict(false, "not_classified");
      }
      if (params.intact !== true) return verdict(false, "damaged");
      return verdict(true, null);
    case "db_busy": {
      const ok = params.busy === true;
      return verdict(ok, ok ? null : "not_busy");
    }
    case "db_recovered":
      return dbRecoveredOp(params);
    case "scenario":
      return scenarioOp(params);
    case "report":
      return reportOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown chaos drill method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ChaosDrillRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchChaosDrill(request),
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
