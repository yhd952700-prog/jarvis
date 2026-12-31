// Tick trigger judgement core: the deterministic
// verdicts behind the pure timing wake-up
// (src/tasks/timing_trigger.py) -- the interval
// finite-and-positive gate, the already-started
// guard, the APScheduler job defaults /
// replace-existing / immediate-first-tick start
// plan, the version-source fallback, the job
// error classification (cancelled tick ignored,
// missing exception synthesised, anything else
// reported), the shutdown plan, the running
// verdict, and the health status shape (engine
// name, job count, next-run selection: the last
// tick job carrying a next run time wins). This
// core stores nothing and reads nothing --
// Python keeps the float() / getattr / truthiness
// / isinstance / isoformat probes, APScheduler
// itself (the mature interval engine), the
// callback and the error sink (data plane),
// passing typed facts only (probe error
// presence, numeric facts, truthiness, per-job
// flags); version text, next-run text and error
// text never cross, they are refilled locally.
// A probe exception is re-raised locally from
// the source this core selects in the old
// evaluation order. Cold path (scheduler start /
// health reads); a core outage fails closed and
// no interval, plan or status is fabricated, so
// the scheduler stalls loudly instead of ticking
// on a guessed interval.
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
// in src/tasks/timing_trigger.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// tick-trigger judgement has ONE authority; the
// Python copy is deleted. Quirks preserved: the
// interval gate is float() first, then finite
// and > 0 (bool True is 1.0 and passes, NaN/inf
// refuse); a cancelled tick is shutdown noise
// and is ignored, but only when the exception
// object is truthy -- a falsy exception (None or
// a __bool__-False subclass) synthesises the
// generic RuntimeError instead; status counts
// every job, and next_run_time comes from the
// LAST tick job with a next run time; running
// requires a scheduler whose running flag is
// truthy. Non-standard operands keep their
// Python probes locally (float conversion,
// attribute access, truthiness, equality with
// the tick job id, isoformat); this core selects
// the error source and the verdict for their
// results. The tick job id string itself stays a
// Python-side identifier (data plane); the
// selection logic over it lives here.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the local scheduler is
// owner-global; no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class TickTriggerCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "TickTriggerCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new TickTriggerCoreError(reason, message, params);
}

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function hasError(params: Record<string, unknown>, key: string): boolean {
  return typeof params[key] === "string" && params[key] !== "";
}

function raiseSource(source: string): Record<string, unknown> {
  return { action: "raise", source };
}

// Numeric fact: {kind:"float", value:<number>} |
// {kind:"nan"} | {kind:"inf"} | {kind:"neg_inf"}.
function parseFloatFact(raw: unknown): number | null {
  const fact = asObj(raw);
  if (fact.kind === "float" && typeof fact.value === "number") {
    return fact.value;
  }
  if (fact.kind === "nan") return NaN;
  if (fact.kind === "inf") return Infinity;
  if (fact.kind === "neg_inf") return -Infinity;
  return null;
}

function intervalOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "float_error")) return raiseSource("float");
  const value = parseFloatFact(params.value);
  if (value === null) {
    return fail("bad_params", "interval numeric fact missing");
  }
  // cron-check-h: below timedelta resolution (1us) the
  // interval rounds to zero and the trigger busy-loops.
  if (!Number.isFinite(value) || value < 0.000001) {
    return { action: "raise_value" };
  }
  return { action: "accept", interval: value };
}

function startPlanOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (params.scheduler_present === true) {
    return { action: "raise_already_started" };
  }
  return {
    action: "start",
    job_defaults: {
      max_instances: 1,
      coalesce: true,
      misfire_grace_time: null,
    },
    replace_existing: true,
    next_run: "now_utc",
    listener_event: "job_error",
    trigger_kind: "interval",
  };
}

function versionSourceOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "version_error")) return raiseSource("version");
  return params.truthy === true
    ? { source: "version" }
    : { source: "empty" };
}

function jobErrorOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "exception_error")) {
    return raiseSource("exception");
  }
  if (params.truthy !== true) return { action: "synthesize" };
  if (params.is_cancelled === true) {
    return { action: "ignore_cancelled" };
  }
  return { action: "report" };
}

function shutdownPlanOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  return params.scheduler_present === true
    ? { action: "shutdown" }
    : { action: "noop" };
}

function runningVerdict(params: Record<string, unknown>): boolean {
  return (
    params.scheduler_present === true &&
    params.running_truthy === true
  );
}

function runningOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "running_error")) return raiseSource("running");
  return { running: runningVerdict(params) };
}

function statusOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "jobs_error")) return raiseSource("jobs");
  if (hasError(params, "job_probe_error")) {
    return raiseSource("job_probe");
  }
  if (hasError(params, "running_error")) return raiseSource("running");
  const jobs = Array.isArray(params.jobs) ? params.jobs : [];
  let nextRunIndex: number | null = null;
  jobs.forEach((raw, index) => {
    const job = asObj(raw);
    if (job.id_is_tick === true && job.next_run_present === true) {
      nextRunIndex = index;
    }
  });
  return {
    engine: "apscheduler",
    version_source: params.version_truthy === true ? "version" : "empty",
    running: runningVerdict(params),
    interval_seconds: params.interval,
    job_count: jobs.length,
    next_run_index: nextRunIndex,
  };
}

export interface TickTriggerRequest {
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

export function dispatchTickTrigger(
  request: TickTriggerRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.tick_trigger_space_id);
  switch (request.method) {
    case "interval":
      return intervalOp(params);
    case "start_plan":
      return startPlanOp(params);
    case "version_source":
      return versionSourceOp(params);
    case "job_error":
      return jobErrorOp(params);
    case "shutdown_plan":
      return shutdownPlanOp(params);
    case "running":
      return runningOp(params);
    case "status":
      return statusOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown tick trigger method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as TickTriggerRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchTickTrigger(request),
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
