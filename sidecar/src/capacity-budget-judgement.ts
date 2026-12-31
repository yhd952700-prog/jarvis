// Capacity-budget judgement core: the deterministic
// verdict behind the capacity budget hard gate in
// src/common/capacity_budget.py -- every budget must
// be a non-bool positive number, uncollected usage
// (None) is skipped, collected usage must be a
// non-bool number >= 0, usage above budget breaches,
// usage at or above budget * 0.9 warns, any breach
// blocks, else any warning throttles, else allow.
// The former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and reads
// nothing -- Python keeps the probes (budgets.items
// iteration and usage.get calls in legacy order,
// staged per entry so a budget refusal still beats
// the usage get exactly as legacy, isinstance kind,
// exact stored numeric value) as the data plane,
// passing typed facts only (phase, numeric
// kind/class, exact rational value as
// numerator/denominator decimal strings, probe-error
// source, breach/warning counts); metric names
// never cross IPC and are sorted locally. A core
// outage fails closed: no verdict is fabricated and
// no capacity is allowed on a fabricated pass. Cold
// path only: capacity assessments, never a render
// or request loop.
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
// (carried over from the deleted Python
// judgement): the rule is JARVIS's own capacity
// budget gate, moved here verbatim, entries judged
// in legacy iteration order with the first refusal
// winning. Quirks preserved: a NaN budget passes
// the positive gate (nan <= 0 is false) and then
// never breaches or warns; a NaN usage passes the
// >= 0 gate and likewise never breaches or warns;
// +inf budget with +inf usage warns (inf is not
// above inf, but inf >= inf * 0.9); bool is refused
// even though bool is an int subclass; the warning
// threshold is the legacy budget * 0.9 in Python
// double arithmetic -- an int budget is first
// converted to double (a huge int raises
// OverflowError there, but only when usage did not
// already breach, exactly as the legacy elif
// short-circuit), then multiplied by the double
// 0.9 with IEEE rounding, subnormals included;
// numeric comparison is exact rational arithmetic,
// so a huge int usage compares against a float
// budget exactly as Python compared them. Probe
// errors captured by the adapter (isinstance kind,
// conversion) raise only where the legacy code
// raised them; budgets.items / usage.get errors
// raise in the adapter in legacy order. Narrowing
// registered: the adapter extracts the exact
// stored numeric value (unbound as_integer_ratio)
// and this core compares those exact values, so
// an overridden __int__/__float__/rich-comparison
// on a numeric subclass is not honoured where
// the legacy comparisons would have called it
// (absent such overrides the legacy comparisons
// read the same stored value); refusal messages
// are built locally from the metric name, not
// re-read through evil properties.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (a capacity gate carries
// no Space data); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CapacityBudgetCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CapacityBudgetCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CapacityBudgetCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

type Fact =
  | { kind: "bool" | "other" | "none" }
  | { kind: "int" | "float"; cls: "nan" | "inf" | "-inf" }
  | { kind: "int" | "float"; cls: "finite"; num: bigint; den: bigint };

const DECIMAL = /^-?(0|[1-9][0-9]*)$/;

function parseFact(
  params: Record<string, unknown>,
  key: string,
): Fact | null {
  const raw = params[key];
  if (raw === null || raw === undefined) return null;
  const obj = asObj(raw);
  const kind = obj.kind;
  if (kind === "bool" || kind === "other" || kind === "none") {
    return { kind };
  }
  if (kind !== "int" && kind !== "float") {
    return fail(
      "bad_facts",
      `capacity budget fact ${key} has unknown kind: ${String(kind)}`,
    );
  }
  const cls = obj.cls;
  if (cls === "nan" || cls === "inf" || cls === "-inf") {
    return { kind, cls };
  }
  if (cls !== "finite") {
    return fail(
      "bad_facts",
      `capacity budget fact ${key} has unknown class: ${String(cls)}`,
    );
  }
  const num = obj.num;
  const den = obj.den;
  if (
    typeof num !== "string" ||
    typeof den !== "string" ||
    !DECIMAL.test(num) ||
    !DECIMAL.test(den) ||
    BigInt(den) <= 0n
  ) {
    return fail(
      "bad_facts",
      `capacity budget fact ${key} is not an exact rational`,
    );
  }
  return { kind, cls, num: BigInt(num), den: BigInt(den) };
}

function isNumeric(fact: Fact): boolean {
  return fact.kind === "int" || fact.kind === "float";
}

// Exact comparison a ? b for numeric facts, Python
// semantics: any comparison with NaN is false, so
// callers test the specific operator they need.
function compare(a: Fact, b: Fact): number | null {
  if (!isNumeric(a) || !isNumeric(b)) return null;
  const fa = a as Exclude<Fact, { kind: "bool" | "other" | "none" }>;
  const fb = b as Exclude<Fact, { kind: "bool" | "other" | "none" }>;
  if (fa.cls === "nan" || fb.cls === "nan") return null;
  const rank = (f: typeof fa): number =>
    f.cls === "-inf" ? -1 : f.cls === "inf" ? 1 : 0;
  const ra = rank(fa);
  const rb = rank(fb);
  if (ra !== 0 || rb !== 0) {
    if (ra === rb) return 0;
    return ra < rb ? -1 : 1;
  }
  const left = (fa as { num: bigint; den: bigint }).num *
    (fb as { num: bigint; den: bigint }).den;
  const right = (fb as { num: bigint; den: bigint }).num *
    (fa as { num: bigint; den: bigint }).den;
  return left < right ? -1 : left > right ? 1 : 0;
}

const ZERO: Fact = { kind: "int", cls: "finite", num: 0n, den: 1n };

// The double 0.9 exactly, as Python stores it.
const POINT_NINE_NUM = 8106479329266893n;
const POINT_NINE_DEN = 9007199254740992n;

// Round p / q (p >= 0, q > 0) to the nearest
// integer, ties to even -- IEEE round-to-nearest.
function roundDiv(p: bigint, q: bigint): bigint {
  const quo = p / q;
  const rem = p % q;
  const twice = rem * 2n;
  if (twice > q || (twice === q && quo % 2n === 1n)) {
    return quo + 1n;
  }
  return quo;
}

function bitLength(value: bigint): number {
  return value.toString(2).length;
}

// Round a positive rational to the nearest IEEE
// double (ties to even, subnormals included) and
// return it as an exact rational, or null when it
// overflows the double range -- Python raises
// OverflowError converting such an int to float.
function roundToDouble(
  num: bigint,
  den: bigint,
): { num: bigint; den: bigint } | null {
  if (num === 0n) return { num: 0n, den: 1n };
  // Exponent e with 2^e <= num/den < 2^(e+1).
  let e = bitLength(num) - bitLength(den);
  const cmpAt = (exp: number): number => {
    // Compare num/den against 2^exp.
    if (exp >= 0) {
      const right = den << BigInt(exp);
      return num < right ? -1 : num > right ? 1 : 0;
    }
    const left = num << BigInt(-exp);
    return left < den ? -1 : left > den ? 1 : 0;
  };
  if (cmpAt(e) < 0) e -= 1;
  if (e > 1023) return null;
  if (e < -1022) {
    // Subnormal: multiples of 2^-1074.
    const m = roundDiv(num << 1074n, den);
    return { num: m, den: 1n << 1074n };
  }
  // Normal: 53-bit mantissa scaled by 2^(e-52).
  const shift = e - 52;
  let m: bigint;
  if (shift >= 0) {
    m = roundDiv(num, den << BigInt(shift));
  } else {
    m = roundDiv(num << BigInt(-shift), den);
  }
  if (m === 1n << 53n) {
    m >>= 1n;
    e += 1;
    if (e > 1023) return null;
  }
  const scale = e - 52;
  if (scale >= 0) return { num: m << BigInt(scale), den: 1n };
  return { num: m, den: 1n << BigInt(-scale) };
}

// Legacy threshold budget * 0.9 for a finite
// positive budget fact, as an exact rational, or
// null for the int-to-float OverflowError.
function threshold(
  budget: Extract<Fact, { cls: "finite" }>,
): { num: bigint; den: bigint } | null {
  let baseNum = budget.num;
  let baseDen = budget.den;
  if (budget.kind === "int") {
    // Python int * float converts the int to double
    // first (rounding, possibly overflowing).
    const converted = roundToDouble(baseNum, baseDen);
    if (converted === null) return null;
    baseNum = converted.num;
    baseDen = converted.den;
  }
  return roundToDouble(
    baseNum * POINT_NINE_NUM,
    baseDen * POINT_NINE_DEN,
  );
}

function errorSource(
  params: Record<string, unknown>,
  key: string,
  allowed: Set<string>,
): string | null {
  const value = params[key];
  if (value === null || value === undefined) return null;
  if (typeof value === "string" && allowed.has(value)) {
    return value;
  }
  return fail(
    "bad_facts",
    `unknown capacity budget error source: ${String(value)}`,
  );
}

function budgetGate(params: Record<string, unknown>): Verdict {
  const source = errorSource(
    params,
    "error_source",
    new Set(["budget_probe"]),
  );
  const budget = parseFact(params, "budget");
  if (budget === null) {
    if (source === null) {
      return fail(
        "bad_facts",
        "capacity budget facts stop without a probe error",
      );
    }
    return { action: "raise", source };
  }
  if (source !== null) {
    return fail(
      "bad_facts",
      "capacity budget probe error with complete budget facts",
    );
  }
  // Legacy: not isinstance / bool / budget <= 0.
  // NaN passes (nan <= 0 is false); -inf refuses.
  const cmp = compare(budget, ZERO);
  if (!isNumeric(budget) || (cmp !== null && cmp <= 0)) {
    return { action: "refuse", check: "budget" };
  }
  return { action: "ok" };
}

function entry(params: Record<string, unknown>): Verdict {
  const source = errorSource(
    params,
    "error_source",
    new Set(["usage_probe"]),
  );
  const budget = parseFact(params, "budget");
  const budgetCmp = budget === null ? null : compare(budget, ZERO);
  if (
    budget === null ||
    !isNumeric(budget) ||
    (budgetCmp !== null && budgetCmp <= 0)
  ) {
    return fail(
      "bad_facts",
      "capacity budget entry without a gated budget fact",
    );
  }
  const usage = parseFact(params, "usage");
  if (usage === null) {
    if (source === null) {
      return fail(
        "bad_facts",
        "capacity budget usage facts stop without a probe error",
      );
    }
    return { action: "raise", source };
  }
  if (source !== null) {
    return fail(
      "bad_facts",
      "capacity budget probe error with complete usage facts",
    );
  }
  // Legacy: usage None is uncollected, skipped.
  if (usage.kind === "none") return { action: "skip" };
  // Legacy: not isinstance / bool / usage < 0.
  // NaN passes (nan < 0 is false); -inf refuses.
  const cmp = compare(usage, ZERO);
  if (!isNumeric(usage) || (cmp !== null && cmp < 0)) {
    return { action: "refuse", check: "usage" };
  }
  const over = compare(usage, budget);
  if (over !== null && over > 0) return { action: "breach" };
  // Legacy elif usage >= budget * 0.9: any NaN makes
  // it false; inf budget threshold is inf.
  const bu = budget as Exclude<
    Fact,
    { kind: "bool" | "other" | "none" }
  >;
  const us = usage as Exclude<
    Fact,
    { kind: "bool" | "other" | "none" }
  >;
  if (bu.cls === "nan") return { action: "ok" };
  if (bu.cls === "inf") {
    return us.cls === "inf"
      ? { action: "warning" }
      : { action: "ok" };
  }
  // Legacy evaluates budget * 0.9 even when usage is
  // NaN, so a huge int budget still overflows there.
  const limit = threshold(
    bu as Extract<Fact, { cls: "finite" }>,
  );
  if (limit === null) {
    return { action: "raise", source: "threshold_overflow" };
  }
  if (us.cls === "nan") return { action: "ok" };
  if (us.cls === "inf") return { action: "breach" };
  const usFinite = us as Extract<Fact, { cls: "finite" }>;
  const left = usFinite.num * limit.den;
  const right = limit.num * usFinite.den;
  return left >= right ? { action: "warning" } : { action: "ok" };
}

function decide(params: Record<string, unknown>): Verdict {
  const breaches = params.breaches;
  const warnings = params.warnings;
  if (
    typeof breaches !== "number" ||
    typeof warnings !== "number" ||
    !Number.isInteger(breaches) ||
    !Number.isInteger(warnings) ||
    breaches < 0 ||
    warnings < 0
  ) {
    return fail(
      "bad_facts",
      "capacity budget decide counts must be integers >= 0",
    );
  }
  if (breaches > 0) return { action: "decision", decision: "block" };
  if (warnings > 0) {
    return { action: "decision", decision: "throttle" };
  }
  return { action: "decision", decision: "allow" };
}

function capacityBudget(params: Record<string, unknown>): Verdict {
  switch (params.phase) {
    case "budget_gate":
      return budgetGate(params);
    case "entry":
      return entry(params);
    case "decide":
      return decide(params);
    default:
      return fail(
        "bad_facts",
        `unknown capacity budget phase: ${String(params.phase)}`,
      );
  }
}

export interface CapacityBudgetRequest {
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

export function dispatchCapacityBudget(
  request: CapacityBudgetRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.capacity_budget_space_id);
  switch (request.method) {
    case "capacity_budget_judgement":
      return capacityBudget(params);
    default:
      return fail(
        "unknown_method",
        `unknown capacity budget method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CapacityBudgetRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCapacityBudget(request),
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
