// Interval chain judgement core: the deterministic
// verdicts behind the local scheduler interval
// chains (src/tasks/local_handlers.py) -- the
// time-slot derivation floor(epoch / interval),
// the slot-derived job_key segment (Python %g
// formatting), the slot start epoch, the next
// strictly-future slot (float-boundary loop), the
// seed slot choice (immediate current slot vs
// next slot start), the surviving-chain
// eligibility verdict (payload interval equality,
// run_at window) and the per-handler minimum
// interval gate. This core stores nothing and
// reads nothing -- Python keeps the datetime /
// tzinfo / timestamp / float() / dict-get /
// fromisoformat / timedelta probes, the
// scheduler, enqueue/converge and audit (data
// plane), passing typed facts only (epoch and
// interval numeric facts, microsecond facts,
// probe error presence); job_key prefixes, run_at
// text and payload values never cross, they are
// refilled locally. A probe exception is
// re-raised locally from the source this core
// selects in the old evaluation order. Cold path
// (chain seed / handler self-reschedule); a core
// outage fails closed and no slot, key or
// eligibility is fabricated, so chains stall
// loudly instead of forking on a guessed slot.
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
// in src/tasks/local_handlers.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// interval chain judgement has ONE authority; the
// Python copy is deleted. Quirks preserved: slot
// is CPython float floor division then int()
// (NaN interval ValueError, zero interval
// ZeroDivisionError, infinite interval slot 0/-1,
// tiny interval quotient infinity OverflowError);
// job_key interval segment is Python %g (6
// significant digits, half-even on the exact
// binary value, exponent form outside
// [-4, 6)); next slot is strictly in the future
// at microsecond resolution (non-integer interval
// float boundary cannot re-derive the current
// slot); eligibility requires payload interval
// exactly equal (float vs int/Fraction/Decimal
// exact comparison, NaN never equal) and run_at
// no later than now + interval (timedelta
// microsecond half-even rounding); the minimum
// gate is a plain < comparison, so a NaN interval
// passes it and fails later at slot derivation.
// Narrowing registered: a negative interval in
// next_slot/seed_slot made the old loop spin
// forever (slot start recedes); this core refuses
// fail-closed instead. Non-standard operands
// (Decimal/Fraction formatting, evil objects)
// keep their Python probes locally; this core
// selects the error source and the verdict for
// their results. Job key prefixes stay Python-side
// identifiers (data plane); segment/slot
// selection lives here.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the local scheduler is
// owner-global; no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class IntervalChainCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "IntervalChainCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new IntervalChainCoreError(reason, message, params);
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

// Numeric facts:
// {kind:"float",value} | {kind:"nan"|"inf"|"neg_inf"} |
// {kind:"int",value:"<decimal>"} | {kind:"bool",value} |
// {kind:"rational",num:"<decimal>",den:"<decimal>"} (Fraction) |
// {kind:"decimal_rational",num,den} (Decimal, exact value) |
// {kind:"decimal"} | {kind:"probe",segment?,text?}
type NumFact =
  | { type: "float"; value: number }
  | { type: "int"; value: bigint }
  | { type: "bool"; value: boolean }
  | { type: "rational"; num: bigint; den: bigint }
  | { type: "decimal_rational"; num: bigint; den: bigint }
  | { type: "decimal"; special?: string }
  | { type: "probe"; segment?: string; text?: string };

function parseNumFact(raw: unknown): NumFact | null {
  const fact = asObj(raw);
  switch (fact.kind) {
    case "float":
      return typeof fact.value === "number"
        ? { type: "float", value: fact.value }
        : null;
    case "nan":
      return { type: "float", value: NaN };
    case "inf":
      return { type: "float", value: Infinity };
    case "neg_inf":
      return { type: "float", value: -Infinity };
    case "int":
      return typeof fact.value === "string"
        ? { type: "int", value: BigInt(fact.value) }
        : null;
    case "bool":
      return { type: "bool", value: fact.value === true };
    case "rational":
    case "decimal_rational":
      return typeof fact.num === "string" && typeof fact.den === "string"
        ? {
            type: fact.kind,
            num: BigInt(fact.num),
            den: BigInt(fact.den),
          }
        : null;
    case "decimal":
      return {
        type: "decimal",
        special:
          typeof fact.special === "string" ? fact.special : undefined,
      };
    case "probe":
      return {
        type: "probe",
        segment:
          typeof fact.segment === "string" ? fact.segment : undefined,
        text: typeof fact.text === "string" ? fact.text : undefined,
      };
    default:
      return null;
  }
}

function floatFact(value: number): Record<string, unknown> {
  if (Number.isNaN(value)) return { kind: "nan" };
  if (value === Infinity) return { kind: "inf" };
  if (value === -Infinity) return { kind: "neg_inf" };
  return { kind: "float", value };
}

// Exact rational of a finite double: [num, den], den > 0.
function doubleRational(x: number): [bigint, bigint] {
  const buf = new DataView(new ArrayBuffer(8));
  buf.setFloat64(0, x);
  const bits = buf.getBigUint64(0);
  const sign = bits >> 63n === 1n ? -1n : 1n;
  const exp = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  if (exp === 0) {
    return [sign * frac, 1n << 1074n];
  }
  const mant = (1n << 52n) | frac;
  const e = exp - 1075;
  if (e >= 0) return [sign * mant * (1n << BigInt(e)), 1n];
  return [sign * mant, 1n << BigInt(-e)];
}

// Correctly rounded double of num/den (den > 0), round-half-even;
// overflow -> Infinity (caller decides the verdict).
function rationalToDouble(num: bigint, den: bigint): number {
  if (num === 0n) return 0;
  const sign = num < 0n ? -1 : 1;
  let n = num < 0n ? -num : num;
  let d = den;
  // Scale so quotient has 54 bits: value = q * 2^shift, q in [2^53, 2^54).
  let shift = 0;
  while (n < d << 53n) {
    n <<= 1n;
    shift -= 1;
  }
  while (n >= d << 54n) {
    d <<= 1n;
    shift += 1;
  }
  let q = n / d;
  const rem = n % d;
  // Round q (54 bits) to 53 bits, half-even, using rem as sticky.
  const dropped = q & 1n;
  q >>= 1n;
  shift += 1;
  if (dropped === 1n && (rem !== 0n || (q & 1n) === 1n)) {
    q += 1n;
    if (q === 1n << 53n) {
      q >>= 1n;
      shift += 1;
    }
  }
  // value = q * 2^shift with q in [2^52, 2^53); exponent field:
  const expField = shift + 52 + 1023;
  if (expField >= 2047) return sign * Infinity;
  if (expField <= 0) {
    // Subnormal or zero: value = q * 2^shift, unit is 2^-1074.
    const subShift = shift + 1074;
    let m: bigint;
    if (subShift >= 0) {
      m = q << BigInt(subShift);
    } else {
      const s = BigInt(-subShift);
      m = q >> s;
      const droppedBits = q & ((1n << s) - 1n);
      const half = 1n << (s - 1n);
      if (droppedBits > half || (droppedBits === half && (m & 1n) === 1n)) {
        m += 1n;
      }
    }
    const buf = new DataView(new ArrayBuffer(8));
    buf.setBigUint64(0, (sign < 0 ? 1n << 63n : 0n) | m);
    return buf.getFloat64(0);
  }
  const buf = new DataView(new ArrayBuffer(8));
  buf.setBigUint64(
    0,
    (sign < 0 ? 1n << 63n : 0n) |
      (BigInt(expField) << 52n) |
      (q - (1n << 52n)),
  );
  return buf.getFloat64(0);
}

// Python float(int) overflow threshold: |x| >= 2^1024 - 2^970.
const INT_FLOAT_OVERFLOW = (1n << 1024n) - (1n << 970n);

function intToDouble(
  value: bigint,
): { ok: true; value: number } | { ok: false } {
  const abs = value < 0n ? -value : value;
  if (abs >= INT_FLOAT_OVERFLOW) return { ok: false };
  return { ok: true, value: rationalToDouble(value, 1n) };
}

// Interval/slot operand as a double the way CPython converts it
// for float arithmetic; verdicts mirror the old exceptions.
type DoubleResult =
  | { ok: true; value: number }
  | { ok: false; verdict: Record<string, unknown> };

function operandDouble(fact: NumFact, role: string): DoubleResult {
  switch (fact.type) {
    case "float":
      return { ok: true, value: fact.value };
    case "bool":
      return { ok: true, value: fact.value ? 1 : 0 };
    case "int": {
      const conv = intToDouble(fact.value);
      if (!conv.ok) {
        return {
          ok: false,
          verdict: { action: "raise_overflow", message_kind: "int_too_large" },
        };
      }
      return { ok: true, value: conv.value };
    }
    case "rational": {
      const value = rationalToDouble(fact.num, fact.den);
      if (!Number.isFinite(value) && fact.num !== 0n) {
        return {
          ok: false,
          verdict: {
            action: "raise_overflow",
            message_kind: "fraction_float_overflow",
          },
        };
      }
      return { ok: true, value };
    }
    case "decimal":
    case "decimal_rational":
      return {
        ok: false,
        verdict: { action: "raise_type", message_kind: `decimal_${role}` },
      };
    case "probe":
      return { ok: false, verdict: raiseSource(role) };
  }
}

// CPython float floor division.
function floatFloorDiv(a: number, b: number): number {
  const mod = a % b;
  let div = (a - mod) / b;
  if (mod !== 0) {
    if (b < 0 !== mod < 0) div -= 1;
    const q = Math.floor(div);
    // CPython correction: div can land a hair below the
    // true integer quotient from rounding.
    div = div - q > 0.5 ? q + 1 : q;
  }
  return div;
}

function slotVerdict(
  epoch: number,
  interval: NumFact,
): Record<string, unknown> {
  const conv = operandDouble(interval, "interval");
  if (!conv.ok) return conv.verdict;
  const b = conv.value;
  if (b === 0) return { action: "raise_zero_div" };
  const q = floatFloorDiv(epoch, b);
  if (Number.isNaN(q)) {
    return { action: "raise_value", message_kind: "nan_int" };
  }
  if (!Number.isFinite(q)) {
    return { action: "raise_overflow", message_kind: "inf_int" };
  }
  return { slot: BigInt(q).toString() };
}

function epochFact(params: Record<string, unknown>): number | null {
  const fact = parseNumFact(params.epoch);
  return fact && fact.type === "float" ? fact.value : null;
}

function slotOp(params: Record<string, unknown>): Record<string, unknown> {
  if (hasError(params, "now_error")) return raiseSource("now");
  if (hasError(params, "interval_error")) return raiseSource("interval");
  const epoch = epochFact(params);
  const interval = parseNumFact(params.interval);
  if (epoch === null || interval === null) {
    return fail("bad_params", "slot numeric fact missing");
  }
  return slotVerdict(epoch, interval);
}

// Python %g, precision 6: exact decimal rounding, half-even.
function formatGFromDigits(
  negative: boolean,
  digitsIn: string,
  exp10: number,
): string {
  // digitsIn: significant digits, first != '0' unless value is zero;
  // value = 0.digitsIn * 10^(exp10+1), i.e. leading digit at 10^exp10.
  let digits = digitsIn;
  let exp = exp10;
  if (digits.length > 6) {
    const kept = digits.slice(0, 6);
    const rest = digits.slice(6);
    let roundUp = false;
    if (rest[0] > "5") roundUp = true;
    else if (rest[0] === "5") {
      roundUp = /[1-9]/.test(rest.slice(1)) || kept.charCodeAt(5) % 2 === 1;
    }
    if (roundUp) {
      const arr = kept.split("").map(Number);
      let i = 5;
      while (i >= 0 && arr[i] === 9) {
        arr[i] = 0;
        i -= 1;
      }
      if (i < 0) {
        digits = "100000";
        exp += 1;
      } else {
        arr[i] += 1;
        digits = arr.join("");
      }
    } else {
      digits = kept;
    }
  }
  digits = digits.replace(/0+$/, "") || "0";
  const sign = negative ? "-" : "";
  if (exp >= -4 && exp < 6) {
    if (exp >= 0) {
      const intPart = digits.slice(0, exp + 1).padEnd(exp + 1, "0");
      const fracPart = digits.slice(exp + 1);
      return sign + intPart + (fracPart ? `.${fracPart}` : "");
    }
    return `${sign}0.${"0".repeat(-exp - 1)}${digits}`;
  }
  const mant =
    digits.length > 1 ? `${digits[0]}.${digits.slice(1)}` : digits;
  const expSign = exp < 0 ? "-" : "+";
  const expText = String(Math.abs(exp)).padStart(2, "0");
  return `${sign}${mant}e${expSign}${expText}`;
}

function formatGDouble(x: number): string {
  if (Number.isNaN(x)) return "nan";
  if (x === Infinity) return "inf";
  if (x === -Infinity) return "-inf";
  if (x === 0) return Object.is(x, -0) ? "-0" : "0";
  const [num, den] = doubleRational(x);
  const negative = num < 0n;
  let n = negative ? -num : num;
  let d = den;
  // Scale to integer with at least 25 significant digits, exact:
  // value = scaled / 10^k. Binary rationals terminate in decimal.
  let k = 0;
  while (d > 1n) {
    // den is a power of two; multiply numerator by 5 per factor.
    d >>= 1n;
    n *= 5n;
    k += 1;
  }
  const digits = n.toString();
  const exp = digits.length - 1 - k;
  return formatGFromDigits(negative, digits, exp);
}

function keyOp(params: Record<string, unknown>): Record<string, unknown> {
  if (hasError(params, "prefix_error")) return raiseSource("prefix");
  if (hasError(params, "interval_error")) return raiseSource("interval");
  if (hasError(params, "slot_error")) return raiseSource("slot");
  const interval = parseNumFact(params.interval);
  const slot = parseNumFact(params.slot);
  if (interval === null || slot === null) {
    return fail("bad_params", "key numeric fact missing");
  }
  let segment: string;
  switch (interval.type) {
    case "float":
      segment = formatGDouble(interval.value);
      break;
    case "int": {
      // Python %g on int converts to float first (overflow
      // for huge ints, float rounding at 6 digits).
      const conv = intToDouble(interval.value);
      if (!conv.ok) {
        return { action: "raise_overflow", message_kind: "int_too_large" };
      }
      segment = formatGDouble(conv.value);
      break;
    }
    case "bool":
      segment = interval.value ? "1" : "0";
      break;
    case "probe":
    case "rational":
    case "decimal":
    case "decimal_rational":
      if (interval.type === "probe" && interval.segment !== undefined) {
        segment = interval.segment;
        break;
      }
      return raiseSource("interval");
  }
  let slotText: string;
  switch (slot.type) {
    case "int":
      slotText = slot.value.toString();
      break;
    case "bool":
      slotText = slot.value ? "True" : "False";
      break;
    case "probe":
      if (slot.text === undefined) return raiseSource("slot");
      slotText = slot.text;
      break;
    default:
      return raiseSource("slot");
  }
  return { suffix: `${segment}:${slotText}` };
}

function slotStartVerdict(
  slot: NumFact,
  interval: NumFact,
): Record<string, unknown> {
  const slotIsInt = slot.type === "int" || slot.type === "bool";
  const intervalIsInt = interval.type === "int" || interval.type === "bool";
  if (slotIsInt && intervalIsInt) {
    const a = slot.type === "bool" ? (slot.value ? 1n : 0n) : slot.value;
    const b =
      interval.type === "bool"
        ? interval.value
          ? 1n
          : 0n
        : (interval as { value: bigint }).value;
    return { epoch_int: (a * b).toString() };
  }
  // Python product type matrix: only a float operand makes the
  // product a float fromtimestamp accepts; Fraction/Decimal
  // products raise TypeError there, Decimal x float raises at
  // the multiplication itself.
  const slotIsFloat = slot.type === "float";
  const intervalIsFloat = interval.type === "float";
  const slotIsDecimal =
    slot.type === "decimal" || slot.type === "decimal_rational";
  const intervalIsDecimal =
    interval.type === "decimal" || interval.type === "decimal_rational";
  if (slotIsDecimal && intervalIsFloat) {
    return { action: "raise_type", message_kind: "decimal_mul_float" };
  }
  if (slotIsFloat && intervalIsDecimal) {
    return { action: "raise_type", message_kind: "float_mul_decimal" };
  }
  if (slot.type === "rational" && intervalIsDecimal) {
    return { action: "raise_type", message_kind: "fraction_mul_decimal" };
  }
  if (slotIsDecimal && interval.type === "rational") {
    return { action: "raise_type", message_kind: "decimal_mul_fraction" };
  }
  const zeroTimesDecimalInf =
    (slotIsInt &&
      (slot.type === "bool" ? !slot.value : slot.value === 0n) &&
      interval.type === "decimal" &&
      (interval.special === "inf" || interval.special === "neg_inf")) ||
    (intervalIsInt &&
      (interval.type === "bool"
        ? !interval.value
        : (interval as { value: bigint }).value === 0n) &&
      slot.type === "decimal" &&
      (slot.special === "inf" || slot.special === "neg_inf"));
  if (zeroTimesDecimalInf) {
    return { action: "raise_invalid_operation" };
  }
  if (!slotIsFloat && !intervalIsFloat) {
    if (slot.type === "probe") return raiseSource("slot");
    if (interval.type === "probe") return raiseSource("interval");
    if (slotIsDecimal || intervalIsDecimal) {
      return { action: "raise_type", message_kind: "product_decimal" };
    }
    return { action: "raise_type", message_kind: "product_fraction" };
  }
  const a = operandDouble(slot, "slot");
  if (!a.ok) return a.verdict;
  const b = operandDouble(interval, "interval");
  if (!b.ok) return b.verdict;
  return { epoch: floatFact(a.value * b.value) };
}

function slotStartOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "slot_error")) return raiseSource("slot");
  if (hasError(params, "interval_error")) return raiseSource("interval");
  const slot = parseNumFact(params.slot);
  const interval = parseNumFact(params.interval);
  if (slot === null || interval === null) {
    return fail("bad_params", "slot_start numeric fact missing");
  }
  return slotStartVerdict(slot, interval);
}

// Microseconds of a slot-start epoch the way
// datetime.fromtimestamp rounds (half-even), or null when the
// epoch is outside the representable datetime range.
const MIN_US = -62135596800000000n; // 0001-01-01T00:00:00Z
const MAX_US = 253402300799999999n; // 9999-12-31T23:59:59.999999Z

function epochToUs(epoch: number): bigint | null {
  if (!Number.isFinite(epoch)) return null;
  const [num, den] = doubleRational(epoch);
  const scaled = num * 1000000n;
  let q = scaled / den;
  const rem = scaled % den;
  const absRem = rem < 0n ? -rem : rem;
  const twice = absRem * 2n;
  if (twice > den || (twice === den && q % 2n !== 0n)) {
    q += scaled < 0n ? -1n : 1n;
  }
  if (q < MIN_US || q > MAX_US) return null;
  return q;
}

function nextSlotVerdict(
  epoch: number,
  naiveNowUs: bigint,
  interval: NumFact,
): Record<string, unknown> {
  const conv = operandDouble(interval, "interval");
  if (!conv.ok) return conv.verdict;
  const b = conv.value;
  if (b === 0) return { action: "raise_zero_div" };
  if (b < 0) {
    // Old loop never terminates (slot start recedes);
    // refuse fail-closed instead of spinning.
    return fail(
      "negative_interval",
      "interval_seconds must be positive for interval chain",
    );
  }
  const first = slotVerdict(epoch, interval);
  if (first.slot === undefined) return first;
  let slot = BigInt(first.slot as string) + 1n;
  for (let i = 0; i < 10000; i += 1) {
    const start = slotStartVerdict({ type: "int", value: slot }, interval);
    if (start.epoch === undefined && start.epoch_int === undefined) {
      return start;
    }
    let startEpoch: number;
    if (start.epoch_int !== undefined) {
      const convInt = intToDouble(BigInt(start.epoch_int as string));
      startEpoch = convInt.ok
        ? convInt.value
        : Number(BigInt(start.epoch_int as string));
    } else {
      const fact = parseNumFact(start.epoch);
      startEpoch = fact && fact.type === "float" ? fact.value : NaN;
    }
    const us = epochToUs(startEpoch);
    if (us === null) {
      // Adapter constructs the datetime from this epoch and
      // the platform error surfaces exactly as the old code.
      return { action: "raise_slot_start", epoch: floatFact(startEpoch) };
    }
    if (us > naiveNowUs) {
      return { slot: slot.toString(), epoch: floatFact(startEpoch) };
    }
    slot += 1n;
  }
  return fail("next_slot_unbounded", "next slot search exceeded bound");
}

function nextSlotOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "now_error")) return raiseSource("now");
  if (hasError(params, "interval_error")) return raiseSource("interval");
  const epoch = epochFact(params);
  const interval = parseNumFact(params.interval);
  if (
    epoch === null ||
    interval === null ||
    typeof params.naive_now_us !== "string"
  ) {
    return fail("bad_params", "next_slot numeric fact missing");
  }
  return nextSlotVerdict(epoch, BigInt(params.naive_now_us), interval);
}

function seedSlotOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "now_error")) return raiseSource("now");
  if (hasError(params, "interval_error")) return raiseSource("interval");
  const epoch = epochFact(params);
  const interval = parseNumFact(params.interval);
  if (epoch === null || interval === null) {
    return fail("bad_params", "seed_slot numeric fact missing");
  }
  if (params.immediate === true) {
    const verdict = slotVerdict(epoch, interval);
    if (verdict.slot === undefined) return verdict;
    return { slot: verdict.slot, seed: "now" };
  }
  if (typeof params.naive_now_us !== "string") {
    return fail("bad_params", "seed_slot numeric fact missing");
  }
  const verdict = nextSlotVerdict(
    epoch,
    BigInt(params.naive_now_us),
    interval,
  );
  if (verdict.slot === undefined) return verdict;
  return { slot: verdict.slot, epoch: verdict.epoch, seed: "slot_start" };
}

function exactEqual(payload: number, interval: NumFact): boolean | null {
  // null: probe locally (evil eq / unknown operand).
  if (Number.isNaN(payload)) {
    return interval.type === "probe" ? null : false;
  }
  switch (interval.type) {
    case "float":
      return payload === interval.value;
    case "bool":
      return payload === (interval.value ? 1 : 0);
    case "int": {
      if (!Number.isFinite(payload)) return false;
      const [num, den] = doubleRational(payload);
      return num === interval.value * den;
    }
    case "rational":
    case "decimal_rational": {
      if (!Number.isFinite(payload)) return false;
      const [num, den] = doubleRational(payload);
      return num * interval.den === interval.num * den;
    }
    case "decimal":
      return (
        (payload === Infinity && interval.special === "inf") ||
        (payload === -Infinity && interval.special === "neg_inf")
      );
    case "probe":
      return null;
  }
}

function eligiblePhase1Op(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "job_error")) return raiseSource("job");
  if (params.payload_error === true) return { eligible: false };
  if (hasError(params, "interval_error")) return raiseSource("interval");
  const payload = parseNumFact(params.payload_interval);
  const interval = parseNumFact(params.interval);
  if (!payload || payload.type !== "float" || interval === null) {
    return fail("bad_params", "eligible numeric fact missing");
  }
  const equal = exactEqual(payload.value, interval);
  if (equal === null) return raiseSource("interval");
  return equal ? { action: "continue" } : { eligible: false };
}

function timedeltaUs(interval: NumFact): bigint | null {
  // null: old timedelta(seconds=interval) raises; adapter refills.
  let seconds: [bigint, bigint] | null = null;
  if (interval.type === "float") {
    if (!Number.isFinite(interval.value)) return null;
    seconds = doubleRational(interval.value);
  } else if (interval.type === "int") {
    seconds = [interval.value, 1n];
  } else if (interval.type === "bool") {
    seconds = [interval.value ? 1n : 0n, 1n];
  } else {
    return null;
  }
  const scaled = seconds[0] * 1000000n;
  const den = seconds[1];
  let q = scaled / den;
  const rem = scaled % den;
  const absRem = rem < 0n ? -rem : rem;
  const twice = absRem * 2n;
  if (twice > den || (twice === den && q % 2n !== 0n)) {
    q += scaled < 0n ? -1n : 1n;
  }
  const maxUs = 999999999n * 86400n * 1000000n;
  if (q > maxUs || q < -maxUs) return null;
  return q;
}

function eligiblePhase2Op(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (params.run_at_parse_error === true) return { eligible: false };
  if (hasError(params, "run_at_error")) return raiseSource("run_at");
  if (hasError(params, "now_error")) return raiseSource("now");
  const interval = parseNumFact(params.interval);
  if (
    interval === null ||
    typeof params.run_at_us !== "string" ||
    typeof params.now_us !== "string"
  ) {
    return fail("bad_params", "eligible numeric fact missing");
  }
  const deltaUs = timedeltaUs(interval);
  if (deltaUs === null) return { action: "raise_timedelta" };
  const runAtUs = BigInt(params.run_at_us);
  const nowUs = BigInt(params.now_us);
  return { eligible: runAtUs <= nowUs + deltaUs };
}

function minGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const interval = parseNumFact(params.interval);
  const minimum = parseNumFact(params.minimum);
  if (
    !interval ||
    interval.type !== "float" ||
    !minimum ||
    minimum.type !== "float"
  ) {
    return fail("bad_params", "min_gate numeric fact missing");
  }
  if (interval.value < minimum.value) {
    return {
      action: "raise_value",
      segment: formatGDouble(minimum.value),
      suffix_s: params.suffix_s === true,
    };
  }
  return { action: "accept" };
}

export interface IntervalChainRequest {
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

export function dispatchIntervalChain(
  request: IntervalChainRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.interval_chain_space_id);
  switch (request.method) {
    case "slot":
      return slotOp(params);
    case "key":
      return keyOp(params);
    case "slot_start":
      return slotStartOp(params);
    case "next_slot":
      return nextSlotOp(params);
    case "seed_slot":
      return seedSlotOp(params);
    case "eligible_phase1":
      return eligiblePhase1Op(params);
    case "eligible_phase2":
      return eligiblePhase2Op(params);
    case "min_gate":
      return minGateOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown interval chain method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as IntervalChainRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchIntervalChain(request),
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
