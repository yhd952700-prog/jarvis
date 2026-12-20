// Balance alerts core: the balance / quota low-water
// alert judgement for the ops console (usage-row spend
// aggregation by provider, provider union ordering,
// used-ratio rounding, alert threshold, pricing status
// and the alerting count; auto top-up is a flag only,
// this plane never recharges), as deterministic
// verdicts. This core stores nothing and reads nothing
// -- Python keeps the ops state store, the usage rows
// and every provider name as single truth, and passes
// typed facts only: identity-encoded provider codes
// with sort ranks, numeric value facts for cost /
// spend cap / alert ratio, a cost-complete truthiness
// boolean and the auto-recharge flag. Provider names,
// credentials and user content never cross IPC.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT",
// covered by the repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/ai/ops_console.py balance_alerts):
// - The rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the Python
//   copy is deleted. Quirks preserved: in rows mode each
//   row adds float(cost) into its provider bucket (a
//   None cost instead marks the bucket cost-incomplete)
//   and any conversion error empties the whole spend
//   map (the old try/except), leaving configured
//   providers only; providers are the sorted union of
//   configured and spend providers (identity codes
//   sorted by the adapter's name rank); a provider with
//   no stored config gets alert_ratio 0.85, no spend
//   cap and auto_recharge false; used_ratio is
//   round(float(cost) / float(cap), 4) with Python
//   round-half-even on the exact binary value, computed
//   only when cap is truthy, cost is not None and
//   float(cap) > 0 (float(cap) is evaluated before
//   float(cost), conversion errors report the Python
//   error name in provider order); alert is
//   used_ratio >= alert_ratio; pricing_status is
//   "priced" only when cost-complete is truthy and cost
//   is not None, else "unknown"; auto_recharge_executed
//   is always false. Ratios and aggregated spends return
//   as decimal strings so the exact double survives.
//   Non-dict spend entries are outside the typed
//   surface: the adapter raises on them as before.
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a
//   Space must claim the envelope Space. Calls travel
//   under the global_legacy bucket, which grants nothing
//   (the ops console is for the local owner). Sidecar
//   unavailable fails closed in Python: the call raises,
//   no alert verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class BalanceAlertsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "BalanceAlertsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new BalanceAlertsCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

interface Fact {
  kind: string;
  value: unknown;
  truthy: boolean;
}

function asFact(raw: unknown): Fact {
  const obj = asObj(raw);
  return {
    kind: typeof obj.kind === "string" ? obj.kind : "other",
    value: obj.value,
    truthy: obj.truthy === true,
  };
}

const PY_WHITESPACE = new Set([
  " ", "\t", "\n", "\v", "\f", "\r", "\u001c", "\u001d", "\u001e",
  "\u001f", "\u0085", "\u00a0", "\u1680", "\u2000", "\u2001", "\u2002",
  "\u2003", "\u2004", "\u2005", "\u2006", "\u2007", "\u2008", "\u2009",
  "\u200a", "\u2028", "\u2029", "\u202f", "\u205f", "\u3000",
]);

const ND_ZERO_STARTS: ReadonlyArray<number> = [
  0x30, 0x660, 0x6f0, 0x7c0, 0x966, 0x9e6, 0xa66, 0xae6, 0xb66, 0xbe6,
  0xc66, 0xce6, 0xd66, 0xde6, 0xe50, 0xed0, 0xf20, 0x1040, 0x1090,
  0x17e0, 0x1810, 0x1946, 0x19d0, 0x1a80, 0x1a90, 0x1b50, 0x1bb0,
  0x1c40, 0x1c50, 0xa620, 0xa8d0, 0xa900, 0xa9d0, 0xa9f0, 0xaa50,
  0xabf0, 0xff10, 0x104a0, 0x10d30, 0x11066, 0x110f0, 0x11136,
  0x111d0, 0x112f0, 0x11450, 0x114d0, 0x11650, 0x116c0, 0x11730,
  0x118e0, 0x11950, 0x11c50, 0x11d50, 0x11da0, 0x11f50, 0x16a60,
  0x16ac0, 0x16b50, 0x1d7ce, 0x1d7d8, 0x1d7e2, 0x1d7ec, 0x1d7f6,
  0x1e140, 0x1e2f0, 0x1e4f0, 0x1e950, 0x1fbf0,
];

function ndDigit(ch: string): number | null {
  const cp = ch.codePointAt(0);
  if (cp === undefined) return null;
  for (const start of ND_ZERO_STARTS) {
    if (cp >= start && cp <= start + 9) return cp - start;
  }
  return null;
}

// Python float(str) digit part: decimal digits with
// single underscores strictly between digits.
function digitPart(chars: string[], lo: number, hi: number): string | null {
  if (lo >= hi) return null;
  let out = "";
  let prevDigit = false;
  for (let i = lo; i < hi; i += 1) {
    const ch = chars[i];
    if (ch === "_") {
      if (!prevDigit || i + 1 >= hi || ndDigit(chars[i + 1]) === null) {
        return null;
      }
      prevDigit = false;
      continue;
    }
    const digit = ndDigit(ch);
    if (digit === null) return null;
    out += String(digit);
    prevDigit = true;
  }
  return prevDigit ? out : null;
}

// Python float(str), exact grammar: strip, optional
// sign, inf/infinity/nan (case-insensitive), or a
// decimal literal with optional fraction/exponent.
function parsePythonFloat(raw: string): number | null {
  const chars = Array.from(raw);
  let lo = 0;
  let hi = chars.length;
  while (lo < hi && PY_WHITESPACE.has(chars[lo])) lo += 1;
  while (hi > lo && PY_WHITESPACE.has(chars[hi - 1])) hi -= 1;
  if (lo >= hi) return null;
  let sign = "";
  if (chars[lo] === "+" || chars[lo] === "-") {
    sign = chars[lo];
    lo += 1;
  }
  if (lo >= hi) return null;
  const body = chars.slice(lo, hi).join("");
  const lower = body.toLowerCase();
  if (lower === "inf" || lower === "infinity") {
    return sign === "-" ? -Infinity : Infinity;
  }
  if (lower === "nan") return NaN;
  // Split exponent.
  let mantissaEnd = hi;
  let exponent = "";
  for (let i = lo; i < hi; i += 1) {
    if (chars[i] === "e" || chars[i] === "E") {
      mantissaEnd = i;
      let expLo = i + 1;
      let expSign = "";
      if (expLo < hi && (chars[expLo] === "+" || chars[expLo] === "-")) {
        expSign = chars[expLo];
        expLo += 1;
      }
      const expDigits = digitPart(chars, expLo, hi);
      if (expDigits === null) return null;
      exponent = `e${expSign}${expDigits}`;
      break;
    }
  }
  let dot = -1;
  for (let i = lo; i < mantissaEnd; i += 1) {
    if (chars[i] === ".") {
      if (dot >= 0) return null;
      dot = i;
    }
  }
  let mantissa: string;
  if (dot < 0) {
    const whole = digitPart(chars, lo, mantissaEnd);
    if (whole === null) return null;
    mantissa = whole;
  } else {
    const whole = dot > lo ? digitPart(chars, lo, dot) : "";
    const frac = dot + 1 < mantissaEnd
      ? digitPart(chars, dot + 1, mantissaEnd)
      : "";
    if (whole === null || frac === null) return null;
    if (whole === "" && frac === "") return null;
    mantissa = `${whole || "0"}.${frac || "0"}`;
  }
  return Number(`${sign}${mantissa}${exponent}`);
}

// Python float(value): the error name is what the old
// code propagated (or swallowed in rows aggregation).
function pyFloat(fact: Fact): number | string {
  if (fact.kind === "bool") return fact.value === true ? 1 : 0;
  if (fact.kind === "int" && typeof fact.value === "string") {
    let big: bigint;
    try {
      big = BigInt(fact.value);
    } catch {
      return "ValueError";
    }
    const num = Number(big);
    if (!Number.isFinite(num)) return "OverflowError";
    return num;
  }
  if (fact.kind === "float") {
    if (fact.value === "inf") return Infinity;
    if (fact.value === "-inf") return -Infinity;
    if (fact.value === "nan") return NaN;
    if (typeof fact.value === "number") return fact.value;
    return "ValueError";
  }
  if (fact.kind === "string" && typeof fact.value === "string") {
    return parsePythonFloat(fact.value) ?? "ValueError";
  }
  if (fact.kind === "bytes" && typeof fact.value === "string") {
    // Python float(bytes): ASCII only (latin-1 carrier).
    if (/[^\x00-\x7f]/.test(fact.value)) return "ValueError";
    const ascii = fact.value.replace(/[\u0085\u00a0]/g, "\u0000");
    return parsePythonFloat(ascii) ?? "ValueError";
  }
  return "TypeError";
}

// Python round(x, 4): round-half-even on the exact
// binary value, returned as a decimal string (the
// adapter's float() of it is the same double Python
// round returns). Non-finite values pass through.
function round4(x: number): string {
  if (Number.isNaN(x)) return "nan";
  if (x === Infinity) return "inf";
  if (x === -Infinity) return "-inf";
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, x);
  const bits = view.getBigUint64(0);
  const negative = (bits >> 63n) === 1n;
  const expBits = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  let mantissa: bigint;
  let exponent: number;
  if (expBits === 0) {
    mantissa = frac;
    exponent = -1074;
  } else {
    mantissa = frac | (1n << 52n);
    exponent = expBits - 1075;
  }
  // scaled = |x| * 10000 = mantissa * 10000 * 2^exponent
  const numerator = mantissa * 10000n;
  let scaled: bigint;
  if (exponent >= 0) {
    scaled = numerator << BigInt(exponent);
  } else {
    const shift = BigInt(-exponent);
    const quotient = numerator >> shift;
    const remainder = numerator - (quotient << shift);
    const half = 1n << (shift - 1n);
    if (remainder > half ||
        (remainder === half && (quotient & 1n) === 1n)) {
      scaled = quotient + 1n;
    } else {
      scaled = quotient;
    }
  }
  const digits = scaled.toString().padStart(5, "0");
  const whole = digits.slice(0, -4);
  const fracDigits = digits.slice(-4).replace(/0+$/, "");
  const body = fracDigits ? `${whole}.${fracDigits}` : whole;
  return negative ? `-${body}` : body;
}

function floatText(x: number): string {
  if (Number.isNaN(x)) return "nan";
  if (x === Infinity) return "inf";
  if (x === -Infinity) return "-inf";
  return String(x);
}

interface ProviderState {
  code: number;
  rank: number;
  configured: boolean;
  alertRatio: Fact;
  spendCap: Fact;
  autoRecharge: boolean;
  hasSpend: boolean;
  spendSource: string;
  cost: Fact;
  aggregatedCost: number;
  costCompleteTruthy: boolean;
}

function judge(params: Obj): Record<string, unknown> {
  const providers = new Map<number, ProviderState>();
  const ensure = (code: number, rank: number): ProviderState => {
    let state = providers.get(code);
    if (!state) {
      state = {
        code,
        rank,
        configured: false,
        alertRatio: { kind: "float", value: 0.85, truthy: true },
        spendCap: { kind: "null", value: null, truthy: false },
        autoRecharge: false,
        hasSpend: false,
        spendSource: "none",
        cost: { kind: "null", value: null, truthy: false },
        aggregatedCost: 0,
        costCompleteTruthy: true,
      };
      providers.set(code, state);
    }
    return state;
  };
  const configured = Array.isArray(params.configured)
    ? params.configured : [];
  for (const raw of configured) {
    const entry = asObj(raw);
    if (typeof entry.code !== "number") continue;
    const rank = typeof entry.rank === "number" ? entry.rank : entry.code;
    const state = ensure(entry.code, rank);
    state.configured = true;
    state.alertRatio = asFact(entry.alert_ratio);
    state.spendCap = asFact(entry.spend_cap);
    state.autoRecharge = entry.auto_recharge === true;
  }
  if (params.mode === "rows") {
    const rows = Array.isArray(params.rows) ? params.rows : [];
    const buckets = new Map<number, { rank: number; cost: number; complete: boolean }>();
    let aggregationFailed = false;
    for (const raw of rows) {
      const row = asObj(raw);
      if (typeof row.code !== "number") continue;
      const rank = typeof row.rank === "number" ? row.rank : row.code;
      let bucket = buckets.get(row.code);
      if (!bucket) {
        bucket = { rank, cost: 0, complete: true };
        buckets.set(row.code, bucket);
      }
      const cost = asFact(row.cost);
      if (cost.kind === "null") {
        bucket.complete = false;
      } else {
        const value = pyFloat(cost);
        if (typeof value === "string") {
          aggregationFailed = true;
          break;
        }
        bucket.cost += value;
      }
    }
    if (!aggregationFailed) {
      for (const [code, bucket] of buckets) {
        const state = ensure(code, bucket.rank);
        state.hasSpend = true;
        state.spendSource = "aggregated";
        state.aggregatedCost = bucket.cost;
        state.costCompleteTruthy = bucket.complete;
        state.cost = {
          kind: "float",
          value: Number.isFinite(bucket.cost)
            ? bucket.cost
            : floatText(bucket.cost),
          truthy: bucket.cost !== 0,
        };
      }
    }
  } else {
    const spends = Array.isArray(params.spends) ? params.spends : [];
    for (const raw of spends) {
      const entry = asObj(raw);
      if (typeof entry.code !== "number") continue;
      const rank = typeof entry.rank === "number" ? entry.rank : entry.code;
      const state = ensure(entry.code, rank);
      state.hasSpend = true;
      state.spendSource = "provided";
      state.cost = asFact(entry.cost);
      state.costCompleteTruthy = entry.cost_complete_truthy === true;
    }
  }
  const ordered = [...providers.values()]
    .filter((state) => state.configured || state.hasSpend)
    .sort((a, b) => a.rank - b.rank || a.code - b.code);
  const items: Record<string, unknown>[] = [];
  let alerting = 0;
  for (const state of ordered) {
    let usedRatio: string | null = null;
    let alert = false;
    const costPresent = state.hasSpend && state.cost.kind !== "null";
    if (state.spendCap.truthy && costPresent) {
      const cap = pyFloat(state.spendCap);
      if (typeof cap === "string") return { error: cap };
      if (cap > 0) {
        const cost = state.spendSource === "aggregated"
          ? state.aggregatedCost
          : pyFloat(state.cost);
        if (typeof cost === "string") return { error: cost };
        usedRatio = round4(cost / cap);
        const ratio = usedRatio === "inf" ? Infinity
          : usedRatio === "-inf" ? -Infinity
          : usedRatio === "nan" ? NaN
          : Number(usedRatio);
        const threshold = pyFloat(state.alertRatio);
        if (typeof threshold === "string") return { error: threshold };
        alert = ratio >= threshold;
      }
    }
    if (alert) alerting += 1;
    const thresholdValue = pyFloat(state.alertRatio);
    items.push({
      code: state.code,
      spend_source: state.hasSpend ? state.spendSource : "none",
      spend: state.spendSource === "aggregated"
        ? floatText(state.aggregatedCost)
        : null,
      used_ratio: usedRatio,
      alert_ratio: typeof thresholdValue === "number"
        ? floatText(thresholdValue)
        : null,
      alert,
      pricing_status: state.costCompleteTruthy && costPresent
        ? "priced"
        : "unknown",
      auto_recharge: state.autoRecharge,
      auto_recharge_executed: false,
    });
  }
  return { items, count: items.length, alerting, error: null };
}

export interface BalanceAlertsRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchBalanceAlerts(
  request: BalanceAlertsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.balance_alerts_space_id);
  switch (request.method) {
    case "judge":
      return judge(params);
    default:
      return fail(
        "unknown_method",
        `unknown balance alerts method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as BalanceAlertsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchBalanceAlerts(request),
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
