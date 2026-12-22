// Cost metering judgement core: the deterministic
// verdict behind the cost metering surface
// (src/cost/metering.py, served by
// GET /v1/cost/metering/status,
// POST /v1/cost/metering/savings and
// GET /v1/cost/metering/cap/{bot_id}) -- mock
// metering env gate, mock usage record gate
// (enabled before negative-token before mock:
// prefix), token int conversion precedence,
// savings comparison (unknown-price selection in
// actual-then-baseline order, mock prefix flag
// with short-circuit, Python round-half-even to
// 6 places on the exact binary value, priced vs
// unknown_price status), and cap fuse assembly
// (bool coercion order, unknown-models empty
// fallback, unpriced note selection). This core
// stores nothing and reads nothing -- Python
// keeps model names / bot ids / passthrough
// status values and passes typed facts only
// (env flag raw value, comparison / conversion /
// truthiness probe outcomes, float reprs); names
// never cross IPC and are refilled locally, and
// a probe exception is re-raised locally from
// the source this core selects. Cost metering
// is a cold path (owner cost endpoints, not the
// chat spend gate itself; BillingEngine pricing
// and bot_cap_status stay Python probes, the
// usage ledger write stays Python data plane);
// a core outage fails closed and no metering
// verdict is fabricated.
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
// in src/cost/metering.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// cost metering judgement has ONE authority; the
// Python copy is deleted. Quirks preserved:
// check precedence follows the old raise order
// (mock disabled before negative tokens before
// model prefix; savings mock flag before cost
// rounding; cap dict field order with the second
// cost_complete read for the note); the env gate
// is Python str.strip() == "1" with the Python
// whitespace set; unknown price never reports 0;
// rounding is Python round(x, 6) half-even on
// the exact binary double, sign of zero kept.
// Narrowing registered: price table lookup and
// BillingEngine estimate, bot_cap_status, the
// usage ledger write, uuid and Space resolution
// stay Python data plane; only metering
// judgement moved.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: judgement travels under the global_legacy
// envelope (the cost metering surface is
// owner-global at this seam); a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CostMeteringCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CostMeteringCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CostMeteringCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function verdict(ok: boolean, failure: string | null): Obj {
  return { error: null, code: null, ok, failure, error_source: null };
}

function errorVerdict(source: string): Obj {
  return { error: null, code: null, ok: false, failure: null,
    error_source: source };
}

// Python str.strip() whitespace set (str.isspace).
const PY_SPACE = new Set([
  "\t", "\n", "\v", "\f", "\r", " ", "\x1c", "\x1d", "\x1e", "\x1f",
  "\x85", "\xa0", "\u1680", "\u2000", "\u2001", "\u2002", "\u2003",
  "\u2004", "\u2005", "\u2006", "\u2007", "\u2008", "\u2009",
  "\u200a", "\u2028", "\u2029", "\u202f", "\u205f", "\u3000",
]);

function pyStrip(text: string): string {
  let start = 0;
  let end = text.length;
  while (start < end && PY_SPACE.has(text[start])) start += 1;
  while (end > start && PY_SPACE.has(text[end - 1])) end -= 1;
  return text.slice(start, end);
}

function mockEnabled(params: Obj): boolean {
  const raw = params.env_raw;
  return typeof raw === "string" && pyStrip(raw) === "1";
}

// Probe outcome fact: { error: bool, truthy: bool }.
function probeError(value: unknown): boolean {
  return asObj(value).error === true;
}

function probeTruthy(value: unknown): boolean {
  return asObj(value).truthy === true;
}

function recordGateOp(params: Obj): Obj {
  if (!mockEnabled(params)) return verdict(false, "disabled");
  if (probeError(params.tin_cmp)) return errorVerdict("tin_cmp");
  if (probeTruthy(params.tin_cmp)) return verdict(false, "negative");
  if (params.tout_cmp !== null && params.tout_cmp !== undefined) {
    if (probeError(params.tout_cmp)) return errorVerdict("tout_cmp");
    if (probeTruthy(params.tout_cmp)) {
      return verdict(false, "negative");
    }
  }
  const model = asObj(params.model);
  if (model.error === true) return errorVerdict("model");
  return { ...verdict(true, null),
    prefix_action: model.has_prefix === true ? "keep" : "prepend" };
}

function recordTokensOp(params: Obj): Obj {
  const tin = asObj(params.tin_int);
  if (tin.error === true) return errorVerdict("tin_int");
  const tout = asObj(params.tout_int);
  if (tout.error === true) return errorVerdict("tout_int");
  return { ...verdict(true, null),
    tokens_in: typeof tin.value === "string" ? tin.value : "0",
    tokens_out: typeof tout.value === "string" ? tout.value : "0" };
}

// Python round(x, 6): half-even on the exact binary
// value of the double, returned as a decimal string
// the adapter refills with float() (closest double,
// exactly Python's result). Sign of zero kept.
function round6(value: number): string {
  if (Number.isNaN(value)) return "nan";
  if (!Number.isFinite(value)) return value > 0 ? "inf" : "-inf";
  const sign = value < 0 || Object.is(value, -0) ? "-" : "";
  const abs = Math.abs(value);
  if (abs === 0) return `${sign}0`;
  // Decompose abs = mantissa * 2^exp exactly.
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, abs);
  const bits = view.getBigUint64(0);
  const expBits = Number((bits >> 52n) & 0x7ffn);
  let mantissa = bits & ((1n << 52n) - 1n);
  let exp: number;
  if (expBits === 0) {
    exp = -1074;
  } else {
    mantissa |= 1n << 52n;
    exp = expBits - 1075;
  }
  // scaled = abs * 10^6 = mantissa * 15625 * 2^(exp+6)
  // (10^6 = 15625 * 64), rounded half-even to integer.
  const numerator = mantissa * 15625n;
  const shift = exp + 6;
  let scaled: bigint;
  if (shift >= 0) {
    scaled = numerator << BigInt(shift);
  } else {
    const drop = BigInt(-shift);
    const kept = numerator >> drop;
    const rest = numerator - (kept << drop);
    const half = 1n << (drop - 1n);
    scaled = rest > half || (rest === half && kept % 2n === 1n)
      ? kept + 1n
      : kept;
  }
  const digits = scaled.toString().padStart(7, "0");
  const intPart = digits.slice(0, -6);
  const fracPart = digits.slice(-6).replace(/0+$/, "");
  return fracPart
    ? `${sign}${intPart}.${fracPart}`
    : `${sign}${intPart}`;
}

// Python float repr: "inf" / "-inf" / "nan" are not
// JS Number() spellings.
function parseRepr(value: unknown): number {
  if (value === "inf") return Infinity;
  if (value === "-inf") return -Infinity;
  if (value === "nan") return NaN;
  return Number(value);
}

function savingsOp(params: Obj): Obj {
  const actual = asObj(params.actual);
  const baseline = asObj(params.baseline);
  const actualModel = asObj(params.actual_model);
  const baselineModel = asObj(params.baseline_model);
  // mock flag: actual startswith, short-circuit or.
  if (actualModel.error === true) return errorVerdict("actual_model");
  let mock = actualModel.has_prefix === true;
  if (!mock) {
    if (baselineModel.error === true) {
      return errorVerdict("baseline_model");
    }
    mock = baselineModel.has_prefix === true;
  }
  const actualNone = actual.is_none === true;
  const baselineNone = baseline.is_none === true;
  const actualFloat = asObj(actual.float_probe);
  const baselineFloat = asObj(baseline.float_probe);
  if (!actualNone && actualFloat.error === true) {
    return errorVerdict("actual_float");
  }
  if (!baselineNone && baselineFloat.error === true) {
    return errorVerdict("baseline_float");
  }
  const actualCost = actualNone
    ? null
    : round6(parseRepr(actualFloat.repr));
  const baselineCost = baselineNone
    ? null
    : round6(parseRepr(baselineFloat.repr));
  if (actualNone || baselineNone) {
    return { ...verdict(true, null), mock,
      pricing_status: "unknown_price",
      unknown_actual: actualNone, unknown_baseline: baselineNone,
      actual_cost: actualCost, baseline_cost: baselineCost,
      savings: null, message_kind: "unknown" };
  }
  const savings = round6(
    parseRepr(baselineFloat.repr) - parseRepr(actualFloat.repr));
  return { ...verdict(true, null), mock,
    pricing_status: "priced",
    unknown_actual: false, unknown_baseline: false,
    actual_cost: actualCost, baseline_cost: baselineCost,
    savings, message_kind: "empty" };
}

function capFuseOp(params: Obj): Obj {
  // Old dict evaluation order; each field fact is
  // { get_error, truthy, truthy_error } probed by
  // the adapter, passthrough values stay local.
  const order: Array<[string, boolean]> = [
    ["bot_id", false],
    ["capped", true],
    ["warning", true],
    ["cap_usd", false],
    ["cost", false],
    ["cost_complete", false],
    ["unknown_models", true],
    ["usage_ratio", false],
    ["cost_complete_again", true],
  ];
  for (const [name, needsTruthy] of order) {
    const field = asObj(params[name]);
    if (field.get_error === true) return errorVerdict(`${name}_get`);
    if (needsTruthy && field.truthy_error === true) {
      return errorVerdict(`${name}_truthy`);
    }
  }
  const completeAgain = asObj(params.cost_complete_again);
  return { ...verdict(true, null),
    capped: probeTruthy(params.capped),
    warning: probeTruthy(params.warning),
    unknown_source: probeTruthy(params.unknown_models)
      ? "status"
      : "empty",
    note_kind: completeAgain.truthy === true ? "empty" : "unpriced" };
}

// --- dispatch -------------------------------------------------------

export interface CostMeteringRequest {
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

export function dispatchCostMetering(
  request: CostMeteringRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.cost_metering_space_id);
  switch (request.method) {
    case "mock_enabled":
      return { ...verdict(true, null), enabled: mockEnabled(params) };
    case "record_gate":
      return recordGateOp(params);
    case "record_tokens":
      return recordTokensOp(params);
    case "savings":
      return savingsOp(params);
    case "cap_fuse":
      return capFuseOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown cost metering method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CostMeteringRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCostMetering(request),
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
