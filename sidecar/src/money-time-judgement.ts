// Money/time judgement core: deterministic
// verdicts behind src/common/money_time.py
// -- integer minor units + ISO 4217 code,
// UTC-only storage, FX snapshot must carry
// source and be fresh (fail closed).
// Former Python judgement deleted; this
// core is ONE authority for currency
// exponents, money validation/format,
// timestamp acceptance, zone-display
// acceptance and FX conversion rounding
// (half-even, exact BigInt rational).
// Python keeps probes (ISO parsing,
// zoneinfo conversion, Decimal parsing);
// typed facts only cross IPC (booleans,
// epoch us, currency codes, minor/rate
// decimal strings). Timestamp/zone text
// and FX source never cross IPC.
// Fail closed. Production caller:
// gateway tech_cluster_api money-time.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MoneyTimeCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "MoneyTimeCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new MoneyTimeCoreError(reason, message, params);
}
type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "money time facts carry no verdict");
}
function bool(f: Facts, k: string): boolean {
  if (typeof f[k] !== "boolean") return invalid();
  return f[k] as boolean;
}
function str(f: Facts, k: string): string {
  // Bounded typed facts only (exchange-check
  // 2026-12-27): a huge currency/rate/minor string
  // rode straight into BigInt or an echoed error.
  if (typeof f[k] !== "string" ||
      (f[k] as string).length > 256) return invalid();
  return f[k] as string;
}
function epochUsOrNull(f: Facts, k: string): number | null {
  if (f[k] === null) return null;
  const v = f[k];
  if (typeof v !== "number" || !Number.isSafeInteger(v)) {
    return invalid();
  }
  return v;
}
// ISO 4217 exponents (seed set; unknown
// currency refused, never guess exponent)
const EXPONENT: Record<string, number> = {
  USD: 2, CNY: 2, EUR: 2, GBP: 2, HKD: 2, SGD: 2,
  MYR: 2, AUD: 2, CAD: 2, CHF: 2, INR: 2, THB: 2,
  JPY: 0, KRW: 0, VND: 0, IDR: 0,
  KWD: 3, BHD: 3, OMR: 3,
};
function exponent(currency: string): number {
  const exp = EXPONENT[currency];
  if (exp === undefined) {
    // Never echo a secret/huge currency fact
    // (exchange-check 2026-12-27).
    return fail("unknown_currency",
      /^[A-Z]{3}$/.test(currency)
        ? `unknown currency: '${currency}'`
        : "unknown currency");
  }
  return exp;
}
function formatMoney(minor: bigint, currency: string): string {
  const exp = exponent(currency);
  const sign = minor < 0n ? "-" : "";
  const digits = (minor < 0n ? -minor : minor)
    .toString().padStart(exp + 1, "0");
  if (exp === 0) return `${currency} ${sign}${digits}`;
  return `${currency} ${sign}` +
    `${digits.slice(0, -exp)}.${digits.slice(-exp)}`;
}
function minorBig(f: Facts, k: string): bigint {
  const v = str(f, k);
  // Input minor is capped at 1e36 by the Python probe
  // (37 digits + sign); a 100k-digit fact went straight
  // into exact BigInt arithmetic (exchange-check).
  if (v.length > 38 || !/^-?\d+$/.test(v)) return invalid();
  return BigInt(v);
}
function parseState(f: Facts, k: string): string {
  const v = str(f, k);
  if (!["ok", "required", "bad", "naive"].includes(v)) {
    return invalid();
  }
  return v;
}
function judgeParse(state: string): void {
  if (state === "required") {
    fail("timestamp_required", "timestamp required");
  }
  if (state === "bad") fail("bad_timestamp", "bad timestamp");
  if (state === "naive") {
    fail("naive_timestamp",
      "naive local time rejected; store UTC");
  }
}
// Decimal string -> exact rational num/den (den > 0).
// Length/exponent caps (exchange-sweep 2026-12-26): an
// unbounded digit string or 1e10000 went straight into
// exact BigInt arithmetic; a rate is a short decimal.
function rateRational(v: string): [bigint, bigint] | null {
  // Raw length first: a huge whitespace pad trimmed
  // down to a valid rate (exchange-check 2026-12-27).
  if (v.length > 64) return null;
  const m = /^([+-]?)(\d*)(?:\.(\d*))?(?:[eE]([+-]?\d+))?$/
    .exec(v.trim());
  if (!m || (m[2] === "" && !m[3])) return null;
  const frac = m[3] ?? "";
  let num = BigInt((m[2] || "0") + frac);
  if (m[1] === "-") num = -num;
  let den = 10n ** BigInt(frac.length);
  const exp = m[4] ? BigInt(m[4]) : 0n;
  if (exp > 30n || exp < -30n) return null;
  if (exp >= 0n) num *= 10n ** exp;
  else den *= 10n ** (-exp);
  return [num, den];
}
// Round num/den to integer, half-even (den > 0)
function roundHalfEven(num: bigint, den: bigint): bigint {
  const neg = num < 0n;
  const a = neg ? -num : num;
  let q = a / den;
  const r = a % den;
  const twice = r * 2n;
  if (twice > den || (twice === den && q % 2n === 1n)) q += 1n;
  return neg ? -q : q;
}
function gate(method: string, p: Facts): Verdict {
  switch (method) {
    case "validate_money": {
      if (!bool(p, "minor_is_int")) {
        return fail("minor_not_int",
          "minor must be int (no float money)");
      }
      const minor = minorBig(p, "minor");
      const currency = str(p, "currency");
      const exp = exponent(currency);
      return { exponent: exp,
        formatted: formatMoney(minor, currency) };
    }
    case "parse_utc": {
      judgeParse(parseState(p, "state"));
      const us = epochUsOrNull(p, "epoch_us");
      if (us === null) return invalid();
      return { epoch_us: us };
    }
    case "format_zone": {
      if (!bool(p, "has_tz")) {
        return fail("naive_datetime",
          "naive datetime rejected");
      }
      if (!bool(p, "zone_known")) {
        return fail("unknown_zone", "unknown IANA zone");
      }
      return { formatted:
        `${str(p, "local_text")} ${str(p, "zone_name")}` };
    }
    case "convert": {
      const toCurrency = str(p, "to_currency");
      const expTo = exponent(toCurrency);
      const fromCurrency = str(p, "from_currency");
      if (str(p, "snapshot_from") !== fromCurrency ||
          str(p, "snapshot_to") !== toCurrency) {
        return fail("pair_mismatch",
          "snapshot currency pair mismatch");
      }
      if (!bool(p, "has_source")) {
        return fail("source_required",
          "fx snapshot source required");
      }
      judgeParse(parseState(p, "as_of_state"));
      judgeParse(parseState(p, "now_state"));
      const asOf = epochUsOrNull(p, "as_of_us");
      const now = epochUsOrNull(p, "now_us");
      const maxAge = p["max_age_seconds"];
      if (asOf === null || now === null) return invalid();
      // Integer bound at the core, not only the gateway
      // field: float/negative/31-day ages passed internal
      // callers (exchange-sweep 2026-12-26).
      if (typeof maxAge !== "number" ||
          !Number.isSafeInteger(maxAge) ||
          maxAge < 0 || maxAge > 86400 * 30) {
        return fail("bad_max_age",
          "fx max_age_seconds must be int in [0, 2592000]");
      }
      const ageUs = now - asOf;
      if (ageUs < 0 || ageUs > maxAge * 1000000) {
        return fail("snapshot_stale",
          "fx snapshot stale or from future");
      }
      if (!bool(p, "rate_parse_ok")) {
        return fail("bad_rate", "bad fx rate");
      }
      const rate = rateRational(str(p, "rate"));
      if (rate === null) return fail("bad_rate", "bad fx rate");
      if (rate[0] <= 0n) {
        return fail("rate_not_positive",
          "fx rate must be positive");
      }
      // Magnitude band (exchange-sweep 2026-12-26): the
      // exponent set's real pairs sit far inside
      // [1e-9, 1e9]; outside is junk, not a rate.
      if (rate[0] > rate[1] * 1000000000n ||
          rate[0] * 1000000000n < rate[1]) {
        return fail("rate_out_of_range",
          "fx rate outside [1e-9, 1e9]");
      }
      // Same-currency conversion at rate != 1 silently
      // created/destroyed money.
      if (fromCurrency === toCurrency &&
          rate[0] !== rate[1]) {
        return fail("same_currency_rate",
          "same-currency fx rate must be 1");
      }
      const expFrom = exponent(fromCurrency);
      const minor = minorBig(p, "minor");
      // minor_to = minor/10^expFrom * rate * 10^expTo
      const num = minor * rate[0] * (10n ** BigInt(expTo));
      const den = rate[1] * (10n ** BigInt(expFrom));
      const minorTo = roundHalfEven(num, den);
      return { minor: minorTo.toString(),
        currency: toCurrency,
        formatted: formatMoney(minorTo, toCurrency) };
    }
    default:
      return fail("unknown_method",
        "unknown money time method");
  }
}
export interface MoneyTimeRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}
function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  // A non-string claim passed the guard outright
  // (exchange-check 2026-12-27); a claim is exact
  // bounded text equal to the envelope, or refusal.
  if (typeof claimed !== "string" ||
      claimed.trim() !== envelope) {
    fail("space_mismatch",
      "payload space does not match envelope space");
  }
}
const METHODS = new Set(
  ["validate_money", "parse_utc", "format_zone", "convert"]);
export function dispatchMoneyTime(
  request: MoneyTimeRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope || envelope.length > 128 ||
      /\s/.test(envelope)) {
    fail("space_missing", "space_id is required");
  }
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.money_time_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      "unknown money time method");
  }
  return gate(request.method, params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as MoneyTimeRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchMoneyTime(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
