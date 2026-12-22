// Intel weekly judgement core: the deterministic
// verdicts behind the intel weekly scan
// scheduling surface (src/intel/scheduling.py) --
// the +7 day next run, the ISO-week job key, the
// seed/execute now-source choice, the scheduler
// clock branch, the allow-network gate (explicit
// value vs environment allow-set), the report
// stamp filename derivation, and the
// no-tracked-repos skipped summary shape. This
// core stores nothing and reads nothing -- Python
// keeps the datetime probes (isocalendar / year /
// week attributes, timedelta addition), the
// scheduler, the scan body, budget, store and
// report rendering counts (data plane), passing
// typed facts only (probe error presence, year /
// week numeric facts, truthiness, the normalized
// allow-network flag value); a probe exception is
// re-raised locally from the source this core
// selects in the old evaluation order. Cold path
// (weekly seed / weekly handler self-renewal); a
// core outage fails closed and no run_at, job
// key or allow-network verdict is fabricated, so
// the chain stalls loudly instead of
// double-seeding or scanning with a guessed
// network gate.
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
// in src/intel/scheduling.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// intel weekly scheduling judgement has ONE
// authority; the Python copy is deleted. Quirks
// preserved: the next run is exactly 7 days
// after the chosen now (not next ISO week
// boundary); the job key pins the ISO year/week
// of the run_at (2026-W46) so a restart inside
// the same week re-seeds idempotently; a falsy
// given now falls back to the scheduler clock
// (``now or scheduler_now``); a scheduler without
// a callable ``_now`` falls back to utc_now; an
// explicit allow_network value (any non-None
// object) wins verbatim over the environment,
// whose normalized value must be in
// {1,true,yes,on}; the report stamp strips
// colons and dashes then keeps 15 chars;
// no tracked repos skips the scan but still
// chains next week. Non-standard year/week
// operands (subclasses, Decimal, evil objects)
// keep their Python format probes locally; this
// core selects the error source and formats the
// exact int/bool/float facts with Python format
// semantics. Unicode strip/lower normalization
// of the flag value and non-exact-str timestamp
// replace/slice probes stay Python data plane.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (intel weekly jobs are
// owner-global, space_id=NULL rows; no Space data
// crosses); a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class IntelWeeklyCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "IntelWeeklyCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new IntelWeeklyCoreError(reason, message, params);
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

function raiseError(
  errorType: string,
  message: string,
): Record<string, unknown> {
  return { action: "raise_error", error_type: errorType, message };
}

// Python repr(float) / format(float, "") semantics:
// shortest round-trip digits, exponential when the
// decimal exponent is < -4 or >= 16 (mantissa with
// a point only when more digits follow, exponent
// signed and at least two digits), otherwise fixed
// with a trailing .0 for integral values.
function pyFloatText(value: number): string {
  if (Number.isNaN(value)) return "nan";
  if (value === Infinity) return "inf";
  if (value === -Infinity) return "-inf";
  if (value === 0) return Object.is(value, -0) ? "-0.0" : "0.0";
  const sign = value < 0 ? "-" : "";
  const exp = Math.abs(value).toExponential();
  const match = /^(\d)(?:\.(\d+))?e([+-]\d+)$/.exec(exp);
  if (!match) return String(value);
  const digits = match[1] + (match[2] ?? "");
  const exponent = Number(match[3]);
  if (exponent < -4 || exponent >= 16) {
    const mantissa =
      digits.length > 1 ? `${digits[0]}.${digits.slice(1)}` : digits;
    const expSign = exponent < 0 ? "-" : "+";
    const expText = String(Math.abs(exponent)).padStart(2, "0");
    return `${sign}${mantissa}e${expSign}${expText}`;
  }
  if (exponent >= digits.length - 1) {
    return `${sign}${digits}${"0".repeat(exponent - digits.length + 1)}.0`;
  }
  if (exponent >= 0) {
    return `${sign}${digits.slice(0, exponent + 1)}.${digits.slice(exponent + 1)}`;
  }
  return `${sign}0.${"0".repeat(-exponent - 1)}${digits}`;
}

// Year fact: exact int/bool/float formatted here
// with Python plain-format semantics, or a probed
// format result from the Python data plane.
function yearText(raw: unknown): string | null {
  const fact = asObj(raw);
  if (fact.kind === "int" && typeof fact.value === "string") {
    return fact.value;
  }
  if (fact.kind === "bool") return fact.value === true ? "True" : "False";
  if (fact.kind === "float" && typeof fact.value === "number") {
    return pyFloatText(fact.value);
  }
  if (fact.kind === "nan") return "nan";
  if (fact.kind === "inf") return "inf";
  if (fact.kind === "neg_inf") return "-inf";
  if (fact.kind === "probed" && typeof fact.text === "string") {
    return fact.text;
  }
  return null;
}

// Week fact under Python format(week, "02d"):
// exact int/bool zero-padded to width 2 (sign
// counts in the width), exact float refuses with
// the old ValueError shape, probed results pass.
function weekText(
  raw: unknown,
): { text: string } | Record<string, unknown> | null {
  const fact = asObj(raw);
  if (fact.kind === "int" && typeof fact.value === "string") {
    let value: bigint;
    try {
      value = BigInt(fact.value);
    } catch {
      return null;
    }
    const digits = (value < 0n ? -value : value).toString();
    const sign = value < 0n ? "-" : "";
    const width = sign.length + digits.length;
    return {
      text: sign + "0".repeat(Math.max(0, 2 - width)) + digits,
    };
  }
  if (fact.kind === "bool") {
    return { text: fact.value === true ? "01" : "00" };
  }
  if (
    fact.kind === "float" ||
    fact.kind === "nan" ||
    fact.kind === "inf" ||
    fact.kind === "neg_inf"
  ) {
    return raiseError(
      "ValueError",
      "Unknown format code 'd' for object of type 'float'",
    );
  }
  if (fact.kind === "probed" && typeof fact.text === "string") {
    return { text: fact.text };
  }
  return null;
}

const WEEKLY_JOB_KEY_PREFIX = "jarvis.intel.weekly_scan";
const NEXT_RUN_DAYS = 7;
const ALLOW_NETWORK_VALUES = new Set(["1", "true", "yes", "on"]);

function nextRunOp(): Record<string, unknown> {
  return { days: NEXT_RUN_DAYS };
}

function jobKeyOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "iso_error")) return raiseSource("iso");
  if (hasError(params, "year_error")) return raiseSource("year");
  if (hasError(params, "week_error")) return raiseSource("week");
  const year = yearText(params.year);
  if (year === null) return fail("bad_params", "year fact missing");
  const week = weekText(params.week);
  if (week === null) return fail("bad_params", "week fact missing");
  if (!("text" in week)) return week;
  return {
    job_key: `${WEEKLY_JOB_KEY_PREFIX}:${year}-W${week.text}`,
  };
}

function nowSourceOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "bool_error")) return raiseSource("bool");
  return params.now_truthy === true
    ? { action: "given" }
    : { action: "clock" };
}

function schedulerNowOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "getattr_error")) {
    return raiseSource("getattr");
  }
  if (hasError(params, "callable_error")) {
    return raiseSource("callable");
  }
  return params.now_fn_callable === true
    ? { action: "call" }
    : { action: "utc" };
}

function allowNetworkOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (params.explicit_present === true) {
    return { action: "explicit" };
  }
  const normalized =
    typeof params.env_normalized === "string"
      ? params.env_normalized
      : "";
  return {
    action: "env",
    allow: ALLOW_NETWORK_VALUES.has(normalized),
  };
}

function reportStampOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "bool_error")) return raiseSource("bool");
  if (params.report_dir_truthy !== true) return { action: "none" };
  if (hasError(params, "stamp_error")) return raiseSource("stamp");
  if (typeof params.probed_filename === "string") {
    return { action: "path", filename: params.probed_filename };
  }
  if (typeof params.timestamp !== "string") {
    return fail("bad_params", "timestamp fact missing");
  }
  const stamp = [...params.timestamp.replaceAll(":", "").replaceAll("-", "")]
    .slice(0, 15)
    .join("");
  return { action: "path", filename: `osi-weekly-${stamp}.md` };
}

function summaryBranchOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (typeof params.tracked_count !== "number") {
    return fail("bad_params", "tracked_count missing");
  }
  if (params.tracked_count === 0) {
    return {
      action: "skipped",
      patch: {
        skipped: "no_tracked_repos",
        repos_requested: 0,
        repos_reserved: 0,
        tokens_used: 0,
        report_path: null,
      },
    };
  }
  return { action: "scan" };
}

export interface IntelWeeklyRequest {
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

export function dispatchIntelWeekly(
  request: IntelWeeklyRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.intel_weekly_space_id);
  switch (request.method) {
    case "next_run":
      return nextRunOp();
    case "job_key":
      return jobKeyOp(params);
    case "now_source":
      return nowSourceOp(params);
    case "scheduler_now":
      return schedulerNowOp(params);
    case "allow_network":
      return allowNetworkOp(params);
    case "report_stamp":
      return reportStampOp(params);
    case "summary_branch":
      return summaryBranchOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown intel weekly method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as IntelWeeklyRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchIntelWeekly(request),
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
