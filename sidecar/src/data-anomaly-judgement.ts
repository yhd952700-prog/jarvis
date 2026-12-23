// Data anomaly judgement core: the deterministic
// verdicts behind src/data_ops/anomaly_rules.py --
// evaluate gates (Space gate, rules / series shape
// and cap gates, now selection, rule metric / op
// whitelist and threshold / cooldown numeric
// gates, series numeric and finite filtering,
// threshold and z-score firing, and same-Space
// same-rule cooldown suppression selection). The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python keeps the probes and
// the JSON cooldown ledger execution as the data
// plane, staged in the legacy order (space, rules
// shape, series shape, stamp, per-rule dict /
// metric-op / numbers, per-rule points shape /
// points-fires, cooldown gate / decide) and
// extracting typed facts only: probe outcomes,
// op classes and numeric facts. Space and metric
// text never cross IPC; values and error text
// are rendered locally. Only payloads are
// produced; external sending stays behind the
// alert_push authority and approval gate. A core
// outage fails closed: no verdict is fabricated
// either way. Cold path only: the data API
// anomaly evaluation endpoint, never a render or
// request loop.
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
// source was not checked out or copied. The
// threshold / z-score / cooldown semantics are
// JARVIS's own rule guard as already implemented;
// Prometheus / Alertmanager (Apache-2.0) semantics
// were borrowed as design only, Grafana (AGPL)
// and Netdata (GPL) were not embedded.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own anomaly
// guard, moved here verbatim. Quirks preserved:
// a NaN cooldown passes the non-negative gate and
// never suppresses; an infinite cooldown
// suppresses any later stamp; a NaN stamp never
// suppresses; non-finite series points are
// dropped before the latest point is chosen, so
// the latest finite point decides; z-score needs
// at least three finite points and non-zero
// population std, and sum overflow yields a NaN
// z that never fires, while a finite deviation
// squaring past the double range raises the
// legacy OverflowError; bool series points refuse
// even though bool is an int; probe errors
// captured by the adapter raise only where legacy
// raised them, in legacy order.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// caller's real Space envelope (an invalid Space
// claim travels under global_legacy so this core
// refuses it); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DataAnomalyCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DataAnomalyCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DataAnomalyCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(params: Record<string, unknown>): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail("bad_facts", "data anomaly error_source is not a string");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function boolFact(
  params: Record<string, unknown>,
  key: string,
): boolean | null {
  const value = params[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail("bad_facts", `data anomaly fact ${key} is not a boolean`);
  }
  return value;
}

function needBool(params: Record<string, unknown>, key: string): boolean {
  const value = boolFact(params, key);
  if (value === null) {
    return fail("bad_facts", `data anomaly fact ${key} is missing`);
  }
  return value;
}

function lengthFact(
  params: Record<string, unknown>,
  key: string,
): number | null {
  const value = params[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "number" || !Number.isInteger(value) || value < 0) {
    return fail("bad_facts", `data anomaly fact ${key} is not a length`);
  }
  return value;
}

// Numeric facts travel as exact float text: the
// adapter sends Python repr (or nan / inf / -inf),
// this core parses the identical IEEE double.
function floatFact(
  params: Record<string, unknown>,
  key: string,
): number | null {
  const value = params[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail("bad_facts", `data anomaly fact ${key} is not float text`);
  }
  if (value === "nan") return NaN;
  if (value === "inf") return Infinity;
  if (value === "-inf") return -Infinity;
  const parsed = Number(value);
  if (Number.isNaN(parsed)) {
    return fail("bad_facts", `data anomaly fact ${key} is not a float`);
  }
  return parsed;
}

function needFloat(params: Record<string, unknown>, key: string): number {
  const value = floatFact(params, key);
  if (value === null) {
    return fail("bad_facts", `data anomaly fact ${key} is missing`);
  }
  return value;
}

function encodeFloat(value: number): string {
  if (Number.isNaN(value)) return "nan";
  if (value === Infinity) return "inf";
  if (value === -Infinity) return "-inf";
  if (Object.is(value, -0)) return "-0.0";
  return String(value);
}

const MAX_RULES = 100;
const MAX_POINTS = 10000;
const OP_CLASSES = new Set(["gt", "ge", "lt", "le", "zscore", "other"]);

function opClass(params: Record<string, unknown>): string {
  const value = params.op_class;
  if (typeof value !== "string" || !OP_CLASSES.has(value)) {
    return fail(
      "bad_facts",
      `data anomaly op_class is unknown: ${String(value)}`,
    );
  }
  return value;
}

function spacePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const kind = params.space_kind;
  if (kind === "ok") return { action: "proceed" };
  if (kind === "blank") return { action: "refuse_space" };
  return fail(
    "bad_facts",
    `data anomaly space_kind is unknown: ${String(kind)}`,
  );
}

function rulesShapePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  if (!needBool(params, "is_list")) return { action: "refuse_rules" };
  const length = lengthFact(params, "length");
  if (length === null) {
    return fail("bad_facts", "data anomaly rules length is missing");
  }
  return length > MAX_RULES
    ? { action: "refuse_rules" }
    : { action: "proceed" };
}

function pointsShapePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const kind = params.raw_kind;
  if (kind === "none") return { action: "empty" };
  if (kind === "invalid") return { action: "refuse_points" };
  if (kind !== "seq") {
    return fail(
      "bad_facts",
      `data anomaly raw_kind is unknown: ${String(kind)}`,
    );
  }
  const length = lengthFact(params, "length");
  if (length === null) {
    return fail("bad_facts", "data anomaly points length is missing");
  }
  return length > MAX_POINTS
    ? { action: "refuse_points" }
    : { action: "iterate" };
}

function ruleNumbersPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) {
    return needBool(params, "caught")
      ? { action: "refuse_numbers" }
      : raiseVerdict(source);
  }
  const threshold = needFloat(params, "threshold");
  const cooldown = needFloat(params, "cooldown");
  // Legacy: threshold must be finite; cooldown < 0
  // refuses, so a NaN cooldown passes.
  if (!Number.isFinite(threshold) || cooldown < 0) {
    return { action: "refuse_threshold" };
  }
  return { action: "proceed" };
}

function pointsFiresPhase(params: Record<string, unknown>): Verdict {
  const rawPoints = params.points;
  if (!Array.isArray(rawPoints)) {
    return fail("bad_facts", "data anomaly points is not a list");
  }
  const kept: number[] = [];
  for (const entry of rawPoints) {
    const point = asObj(entry);
    if (point.kind === "bad") return { action: "refuse_point_value" };
    if (point.kind !== "num") {
      return fail(
        "bad_facts",
        `data anomaly point kind is unknown: ${String(point.kind)}`,
      );
    }
    const first = needFloat(point, "first");
    // Legacy drops the point when the first float
    // reading is non-finite; the kept value is the
    // second reading, whatever it is.
    if (Number.isFinite(first)) kept.push(needFloat(point, "second"));
  }
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const op = opClass(params);
  const threshold = needFloat(params, "threshold");
  if (kept.length === 0) {
    return { action: "fired_check", hit: false, value: null };
  }
  const latest = kept[kept.length - 1];
  let hit: boolean;
  if (op === "zscore") {
    if (kept.length < 3) {
      return {
        action: "fired_check", hit: false, value: encodeFloat(latest),
      };
    }
    let total = 0;
    for (const point of kept) total += point;
    const mean = total / kept.length;
    let squares = 0;
    for (const point of kept) {
      const base = point - mean;
      const square = base ** 2;
      // Python float ** raises OverflowError when a
      // finite base squares past the double range;
      // JS yields Infinity, so refuse in that band.
      if (Number.isFinite(base) && square === Infinity) {
        return { action: "raise_overflow" };
      }
      squares += square;
    }
    const std = Math.sqrt(squares / kept.length);
    if (std === 0) {
      return {
        action: "fired_check", hit: false, value: encodeFloat(latest),
      };
    }
    hit = Math.abs(latest - mean) / std > threshold;
  } else if (op === "gt") {
    hit = latest > threshold;
  } else if (op === "ge") {
    hit = latest >= threshold;
  } else if (op === "lt") {
    hit = latest < threshold;
  } else if (op === "le") {
    hit = latest <= threshold;
  } else {
    return fail("bad_facts", "data anomaly firing op is not whitelisted");
  }
  return { action: "fired_check", hit, value: encodeFloat(latest) };
}

function judge(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  switch (phase) {
    case "space":
      return spacePhase(params);
    case "rules_shape":
      return rulesShapePhase(params);
    case "series_shape": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "is_dict")
        ? { action: "proceed" }
        : { action: "refuse_series" };
    }
    case "stamp": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "now_is_none")
        ? { action: "use_clock" }
        : { action: "use_value" };
    }
    case "rule_next": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "has_rule")
        ? { action: "proceed" }
        : { action: "end" };
    }
    case "rule_dict": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "is_dict")
        ? { action: "proceed" }
        : { action: "refuse_rule_dict" };
    }
    case "rule_metric_op": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const empty = needBool(params, "metric_empty");
      const op = opClass(params);
      return empty || op === "other"
        ? { action: "refuse_metric_op" }
        : { action: "proceed" };
    }
    case "rule_numbers":
      return ruleNumbersPhase(params);
    case "points_shape":
      return pointsShapePhase(params);
    case "points_fires":
      return pointsFiresPhase(params);
    case "cooldown_gate": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const cooldown = needFloat(params, "cooldown");
      const previousKind = params.previous_kind;
      if (previousKind !== "numeric" && previousKind !== "other") {
        return fail(
          "bad_facts",
          `data anomaly previous_kind is unknown: ${String(previousKind)}`,
        );
      }
      return cooldown > 0 && previousKind === "numeric"
        ? { action: "need_previous" }
        : { action: "fire" };
    }
    case "cooldown_decide": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const stamp = needFloat(params, "stamp");
      const previous = needFloat(params, "previous");
      const cooldown = needFloat(params, "cooldown");
      return stamp - previous < cooldown
        ? { action: "suppressed" }
        : { action: "fire" };
    }
    default:
      return fail(
        "bad_facts",
        `unknown data anomaly phase: ${String(phase)}`,
      );
  }
}

export interface DataAnomalyRequest {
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

export function dispatchDataAnomaly(
  request: DataAnomalyRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.data_anomaly_space_id);
  switch (request.method) {
    case "evaluate":
      return judge(params);
    default:
      return fail(
        "unknown_method",
        `unknown data anomaly method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DataAnomalyRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDataAnomaly(request),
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
