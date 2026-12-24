// System-metrics judgement core: the deterministic
// verdicts behind src/common/system_metrics.py --
// the interval gate (None passes, bool/non-number
// refused, finite 0..60 range), the pid gate
// (None passes, bool refused, __index__ type gate,
// positive), the percent gate (bool/non-number
// refused, finite non-negative, clamp to 100), the
// RSS gate (bool refused, __index__ type gate,
// non-negative), the RSS/total percent (bool gate,
// staged __index__ gates, sign gate, exact
// quotient then clamp) and the sampling-failure
// unification, in old short-circuit order. The
// former Python judgement is deleted; this core is
// the ONE authority. It stores nothing and reads
// nothing -- Python probes staged in the old
// order, extracting typed facts only: kind
// booleans, probe error sources and numeric
// encodings (float repr text, integer decimal
// text). Exception text and reprs never cross IPC
// and are refilled locally; psutil sampling stays
// Python probe/executor work. A core outage fails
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
// Python probes and psutil sampling stay Python;
// only their typed facts enter IPC. Quirks
// preserved: gates run in the old order (a refused
// interval/pid never samples; cpu percent is
// judged after both cpu/memory samples, before the
// memory percent; the rss __index__ is probed
// before the total __index__); a probe error is
// re-raised locally with its original type, text
// and args; percent clamps at 100 keeping -0.0;
// the rss/total quotient is the correctly rounded
// IEEE double of the exact rational (CPython
// int/int), then times 100, then clamped.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: system-metrics calls carry no Space of
// their own and travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SystemMetricsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SystemMetricsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SystemMetricsCoreError(reason, message, params);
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
      "bad_facts", "system_metrics error_source is not a name");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function boolFact(
  params: Record<string, unknown>, name: string,
): boolean {
  const value = params[name];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `system_metrics ${name} is not boolean`);
  }
  return value;
}

// Python float repr text -> the same IEEE double.
// repr forms: decimal/exponent text, inf, -inf, nan.
function floatFact(params: Record<string, unknown>): number {
  const text = params.value_text;
  if (typeof text !== "string" || !text) {
    return fail(
      "bad_facts", "system_metrics value_text is not text");
  }
  if (text === "inf") return Infinity;
  if (text === "-inf") return -Infinity;
  if (text === "nan") return NaN;
  const value = Number(text);
  if (Number.isNaN(value)) {
    return fail(
      "bad_facts", "system_metrics value_text is not a float");
  }
  return value;
}

function intFact(
  params: Record<string, unknown>, name: string,
): bigint {
  const text = params[name];
  if (typeof text !== "string" || !/^-?\d+$/.test(text)) {
    return fail(
      "bad_facts", `system_metrics ${name} is not integer text`);
  }
  return BigInt(text);
}

function judgeInterval(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  if (boolFact(params, "is_none")) return { action: "none" };
  if (boolFact(params, "is_bool")
      || !boolFact(params, "is_number")) {
    return { action: "raise_interval_type" };
  }
  const value = floatFact(params);
  if (!Number.isFinite(value) || value < 0.0 || value > 60.0) {
    return { action: "raise_interval_range" };
  }
  return { action: "ok" };
}

function judgePid(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  if (boolFact(params, "is_none")) return { action: "none" };
  if (boolFact(params, "is_bool")
      || boolFact(params, "index_failed")) {
    return { action: "raise_pid_type" };
  }
  if (intFact(params, "value_text") <= 0n) {
    return { action: "raise_pid_positive" };
  }
  return { action: "ok" };
}

function judgePercent(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  if (boolFact(params, "is_bool")
      || !boolFact(params, "is_number")) {
    return { action: "raise_not_numeric" };
  }
  const value = floatFact(params);
  if (!Number.isFinite(value) || value < 0.0) {
    return { action: "raise_invalid" };
  }
  return { action: "ok", clamped: value > 100.0 };
}

function judgeRss(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  if (boolFact(params, "is_bool")) {
    return { action: "raise_rss_invalid" };
  }
  if (boolFact(params, "index_failed")) {
    return { action: "raise_rss_not_integer" };
  }
  if (intFact(params, "value_text") < 0n) {
    return { action: "raise_rss_negative" };
  }
  return { action: "ok" };
}

// Correctly rounded (ties-to-even) IEEE double of
// the exact rational num/den, 0 <= num < den, the
// CPython int/int result. BigInt scaling keeps
// huge operands exact where Number() would round
// them first.
function quotientDouble(num: bigint, den: bigint): number {
  if (num === 0n) return 0.0;
  if ((num << 1022n) < den) {
    // Subnormal or zero: round num*2^1074/den to an
    // integer mantissa (ties-to-even), exact product.
    const scaledNum = num << 1074n;
    let mantissa = scaledNum / den;
    const rem = scaledNum - mantissa * den;
    const twice = rem * 2n;
    if (twice > den
        || (twice === den && (mantissa & 1n) === 1n)) {
      mantissa += 1n;
    }
    return Number(mantissa) * 2 ** -1074;
  }
  // Scale so the quotient lands in [2^53, 2^54):
  // find shift with 2^53 <= num*2^shift/den < 2^54.
  const bitLen = (v: bigint): bigint =>
    BigInt(v.toString(2).length);
  let shift = 54n - (bitLen(num) - bitLen(den));
  const scaled = (s: bigint): bigint => (num << s) / den;
  while (scaled(shift) >= (1n << 54n)) shift -= 1n;
  while (scaled(shift) < (1n << 53n)) shift += 1n;
  const q = scaled(shift);
  const rem = (num << shift) - q * den;
  // Round q to 53 bits: q in [2^53, 2^54), keep the
  // top 53 bits, round on the dropped bit + sticky.
  let mantissa = q >> 1n;
  const dropped = q & 1n;
  const sticky = rem !== 0n;
  if (dropped === 1n && (sticky || (mantissa & 1n) === 1n)) {
    mantissa += 1n;
  }
  // value = mantissa * 2^(1-shift); mantissa may have
  // rounded up to 2^53, still exact in a double.
  return Number(mantissa) * 2 ** Number(1n - shift);
}

function judgeRssTotal(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  if (boolFact(params, "rss_is_bool")
      || boolFact(params, "total_is_bool")) {
    return { action: "raise_pair_invalid" };
  }
  if (boolFact(params, "index_failed")) {
    return { action: "raise_pair_not_integer" };
  }
  const rss = intFact(params, "rss_text");
  const total = intFact(params, "total_text");
  if (rss < 0n || total <= 0n) {
    return { action: "raise_pair_sign" };
  }
  // CPython: min(100.0, rss / total * 100.0). A
  // quotient at or above 2^1024 - 2^970 overflows
  // the double conversion before the clamp and
  // raises OverflowError (legacy quirk preserved).
  if (rss >= total * ((1n << 1024n) - (1n << 970n))) {
    return { action: "raise_pair_overflow" };
  }
  // At or above parity the product is >= 100 and
  // clamps.
  if (rss >= total) {
    return { action: "ok", value_text: "100.0" };
  }
  const percent = quotientDouble(rss, total) * 100.0;
  return {
    action: "ok",
    value_text: String(Math.min(100.0, percent)),
  };
}

const SAMPLE_LABELS = new Set([
  "cpu_percent", "cpu_memory", "rss", "process_memory",
]);

function judgeSample(
  params: Record<string, unknown>,
): Verdict {
  const label = params.label;
  if (typeof label !== "string" || !SAMPLE_LABELS.has(label)) {
    return fail(
      "bad_facts", "system_metrics sample label is unknown");
  }
  const source = errorSource(params);
  if (source) return { action: "raise_sample", source, label };
  return { action: "continue" };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "system_metrics") {
    return fail(
      "unknown_method",
      `unknown system_metrics method: ${method}`);
  }
  switch (params.phase) {
    case "interval":
      return judgeInterval(params);
    case "pid":
      return judgePid(params);
    case "percent":
      return judgePercent(params);
    case "rss":
      return judgeRss(params);
    case "rss_total":
      return judgeRssTotal(params);
    case "sample":
      return judgeSample(params);
    default:
      return fail(
        "unknown_phase",
        `unknown system_metrics phase: ${String(params.phase)}`);
  }
}

export interface SystemMetricsRequest {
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

export function dispatchSystemMetrics(
  request: SystemMetricsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.system_metrics_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SystemMetricsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSystemMetrics(request),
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
