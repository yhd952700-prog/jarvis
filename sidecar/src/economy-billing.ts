// Economy billing core: the economy judgement
// (BudgetEngine two-phase reservation + block freeze,
// BillingEngine pricing with cache-ratio prefix table,
// dict/float price forms and unknown-price-is-None,
// usage-report rounding and totals, EconomyEngine
// execute flow) as a deterministic unit plan. This core
// stores nothing and reads nothing -- Python keeps the
// reservation table, usage aggregates, price table and
// model names as single truth and passes typed facts
// only: numeric conversion outcomes, cache-prefix hit
// booleans, price-entry numbers, aggregate-row numbers.
// Model names, reservation ids and message text never
// cross IPC; they refill locally in Python.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/ai/economy.py): the rules are JARVIS's own
// judgement, moved here verbatim so economy pricing has
// ONE authority; the Python copy is deleted. Quirks
// preserved: reserve refuses blocked before touching the
// amount, unknown price is
// null never zero, cache tokens clamp at zero and
// uncached input is max(0, tokens_in - cache), dict and
// float price forms compute in the old operation order,
// usage totals sum in insertion order with Python
// round(x, 6) half-even. Registered tightening:
// non-numeric amount/total/tokens_out types (Decimal,
// Fraction, str) that Python arithmetic incidentally
// accepted are refused with the same TypeError shape;
// numeric conversion outcomes for price entries and
// token counts keep the old exception types/messages
// via fact capture in the adapter. Sidecar unavailable
// fails closed in Python with RuntimeError: no
// fabricated cost, no zero-price fallback.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// economy judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class EconomyBillingCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "EconomyBillingCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new EconomyBillingCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function asBool(value: unknown): boolean {
  return value === true;
}

// Numeric fact: {status:"ok", value:number|"nan"|"inf"|
// "-inf"} | {status:"error", field} | {status:"none"} |
// {status:"other", type_name}. Conversion itself is fact
// extraction in Python; ordering and thresholds judge
// here.
function factNumber(value: unknown): number | null {
  const fact = asObj(value);
  if (fact.status !== "ok") return null;
  if (typeof fact.value === "number") return fact.value;
  if (fact.value === "nan") return NaN;
  if (fact.value === "inf") return Infinity;
  if (fact.value === "-inf") return -Infinity;
  if (fact.value === "-0") return -0;
  return null;
}

function factError(value: unknown): Obj | null {
  const fact = asObj(value);
  return fact.status === "error" ? fact : null;
}

function encodeNumber(value: number): Obj {
  if (Number.isNaN(value)) return { status: "ok", value: "nan" };
  if (value === Infinity) return { status: "ok", value: "inf" };
  if (value === -Infinity) return { status: "ok", value: "-inf" };
  if (Object.is(value, -0)) return { status: "ok", value: "-0" };
  return { status: "ok", value };
}

function errVerdict(code: string, extra: Obj = {}): Obj {
  return { error: { code, ...extra } };
}

// Money/count validity (money-sweep 2026-12-26): NaN
// comparisons are all false, so non-finite totals/amounts
// used to be accepted and poison every later verdict;
// negative or non-finite prices produced negative/NaN
// cost that credited budgets. Invalid price is unknown
// price (never zero, never a credit); counts clamp at 0.
function isValidMoney(value: number | null): value is number {
  return value !== null && Number.isFinite(value) && value >= 0;
}
function clampCount(value: number | null): number {
  return value !== null && Number.isFinite(value) && value > 0 ? value : 0;
}

// Cache pricing ratios (cache-read / cache-write relative
// to uncached input price), prefix-matched in table
// order; moved verbatim from the deleted Python
// BillingEngine.CACHE_PRICE_RATIOS. The prefix strings
// mirror BillingEngine._CACHE_PREFIXES in the Python
// adapter (fact extraction only), pinned equal by tests.
export const CACHE_PRICE_RATIOS = [
  ["deepseek-v4-pro", 1.0 / 30.0, 1.0],
  ["deepseek", 1.0 / 50.0, 1.0],
  ["gpt-4o", 0.5, 1.0],
  ["gpt-4.1", 0.25, 1.0],
  ["grok", 0.25, 1.0],
  ["claude", 0.1, 1.25],
  ["kimi", 0.1, 1.0],
  ["moonshot", 0.1, 1.0],
] as const;

const DEFAULT_CACHE_READ_RATIO = 0.1;
const DEFAULT_CACHE_WRITE_RATIO = 1.25;

function cacheRatios(prefixHits: unknown): [number, number] {
  const hits = asArr(prefixHits);
  for (let i = 0; i < CACHE_PRICE_RATIOS.length; i++) {
    if (hits[i] === true) {
      return [CACHE_PRICE_RATIOS[i][1], CACHE_PRICE_RATIOS[i][2]];
    }
  }
  return [DEFAULT_CACHE_READ_RATIO, DEFAULT_CACHE_WRITE_RATIO];
}

// Python round(x, 6): half-even on the exact binary
// value, returned as a decimal string (usage-grouping
// precedent). Non-finite passes through.
function round6(x: number): string {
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
  const numerator = mantissa * 1000000n;
  let scaled: bigint;
  if (exponent >= 0) {
    scaled = numerator << BigInt(exponent);
  } else {
    const shift = BigInt(-exponent);
    const quotient = numerator >> shift;
    const remainder = numerator - (quotient << shift);
    const half = 1n << (shift - 1n);
    if (remainder > half || (remainder === half && (quotient & 1n) === 1n)) {
      scaled = quotient + 1n;
    } else {
      scaled = quotient;
    }
  }
  const digits = scaled.toString().padStart(7, "0");
  const whole = digits.slice(0, -6);
  const fracDigits = digits.slice(-6).replace(/0+$/, "");
  const body = fracDigits ? `${whole}.${fracDigits}` : whole;
  return negative ? `-${body}` : body;
}

function sumNumbers(values: unknown): number {
  let total = 0;
  for (const value of asArr(values)) {
    const n = factNumber(value);
    total += n === null ? 0 : n;
  }
  return total;
}

function budgetInitVerdict(p: Obj): Obj {
  const total = asObj(p.total);
  if (total.status === "other" || total.status === "none") {
    return errVerdict("total_type", {
      type_name: typeof total.type_name === "string"
        ? total.type_name
        : "NoneType",
    });
  }
  const value = factNumber(p.total);
  if (value === null) return errVerdict("total_type", { type_name: "?" });
  if (!Number.isFinite(value)) return errVerdict("total_finite");
  if (value < 0) return errVerdict("total_negative");
  return { total: encodeNumber(value) };
}

function budgetReserveVerdict(p: Obj): Obj {
  if (asBool(p.blocked)) return { accepted: false };
  const amount = asObj(p.amount);
  if (amount.status === "none") return { accepted: false };
  if (amount.status === "other") {
    return errVerdict("amount_type", {
      type_name: typeof amount.type_name === "string"
        ? amount.type_name
        : "?",
    });
  }
  const value = factNumber(p.amount);
  if (value === null) return { accepted: false };
  if (!Number.isFinite(value) || value <= 0) return { accepted: false };
  const total = factNumber(p.total) ?? 0;
  const consumed = factNumber(p.consumed) ?? 0;
  const reservedSum = sumNumbers(p.reserved_values);
  const available = total - consumed - reservedSum;
  if (value > available) return { accepted: false };
  return { accepted: true };
}

function budgetConsumeVerdict(p: Obj): Obj {
  if (!asBool(p.exists)) return { accepted: false };
  if (asBool(p.blocked)) return { accepted: false };
  return { accepted: true };
}

function budgetReleaseVerdict(p: Obj): Obj {
  return { accepted: asBool(p.exists) };
}

function budgetReportVerdict(p: Obj): Obj {
  const total = factNumber(p.total) ?? 0;
  const consumed = factNumber(p.consumed) ?? 0;
  const reserved = sumNumbers(p.reserved_values);
  return {
    total: encodeNumber(total),
    reserved: encodeNumber(reserved),
    consumed: encodeNumber(consumed),
    remaining: encodeNumber(total - consumed),
    reserved_count: asArr(p.reserved_values).length,
    blocked: asBool(p.blocked) ? 1.0 : 0.0,
  };
}

function cacheRatiosVerdict(p: Obj): Obj {
  const [read, write] = cacheRatios(p.prefix_hits);
  return { read_ratio: read, write_ratio: write };
}

function priceVerdict(p: Obj): Obj {
  const entryKind = typeof p.entry_kind === "string" ? p.entry_kind : "";
  if (entryKind === "missing") {
    // Unknown price judges before cache conversion, as
    // before; clamps still return for record aggregation,
    // with conversion errors deferred to the adapter's
    // mutation order (cache_error field name).
    const clamp = (field: string): number | null => {
      if (factError(p[field])) return null;
      return clampCount(factNumber(p[field]));
    };
    const cacheRead = clamp("cache_read");
    const cacheWrite = clamp("cache_write");
    return {
      cost: null,
      unknown: true,
      pricing_status: "unknown",
      cache_read: cacheRead,
      cache_write: cacheWrite,
      cache_error: cacheRead === null
        ? "cache_read"
        : cacheWrite === null
        ? "cache_write"
        : null,
    };
  }
  // Cache clamps judge before the price entry, as before.
  for (const field of ["cache_read", "cache_write", "tokens_in"]) {
    const error = factError(p[field]);
    if (error) return errVerdict("fact_error", { field });
  }
  const cacheRead = clampCount(factNumber(p.cache_read));
  const cacheWrite = clampCount(factNumber(p.cache_write));
  const tokensIn = clampCount(factNumber(p.tokens_in));
  const uncachedIn = Math.max(0, tokensIn - cacheRead - cacheWrite);
  const [readRatio, writeRatio] = cacheRatios(p.prefix_hits);
  const tokensOutFact = asObj(p.tokens_out);
  const tokensOutRaw = factNumber(p.tokens_out);
  const tokensOut = tokensOutRaw === null
    ? null
    : clampCount(tokensOutRaw);
  const unknownVerdict = (): Obj => ({
    cost: null,
    unknown: true,
    pricing_status: "unknown",
    cache_read: cacheRead,
    cache_write: cacheWrite,
  });
  let cost: number;
  if (entryKind === "dict") {
    const entry = asObj(p.entry);
    for (const field of ["input", "output", "cached_input", "cache_write"]) {
      const cell = asObj(entry[field]);
      if (cell.present === true && factError(cell.fact)) {
        return errVerdict("fact_error", { field: `entry_${field}` });
      }
    }
    const cellValue = (field: string, fallback: number): number | null => {
      const cell = asObj(entry[field]);
      if (cell.present !== true) return fallback;
      const v = factNumber(cell.fact);
      return isValidMoney(v) ? v : null;
    };
    const inP = cellValue("input", 0.0);
    const outP = cellValue("output", 0.0);
    if (inP === null || outP === null) return unknownVerdict();
    const cachedP = cellValue("cached_input", inP * readRatio);
    const writeP = cellValue("cache_write", inP * writeRatio);
    if (cachedP === null || writeP === null) return unknownVerdict();
    if (tokensOut === null) {
      return errVerdict("tokens_out_type", {
        type_name: typeof tokensOutFact.type_name === "string"
          ? tokensOutFact.type_name
          : "NoneType",
        form: "dict",
      });
    }
    cost = (uncachedIn / 1000.0) * inP +
      (cacheRead / 1000.0) * cachedP +
      (cacheWrite / 1000.0) * writeP +
      (tokensOut / 1000.0) * outP;
  } else {
    const error = factError(p.entry);
    if (error) return errVerdict("fact_error", { field: "entry" });
    const priceRaw = factNumber(p.entry);
    if (!isValidMoney(priceRaw)) return unknownVerdict();
    const price = priceRaw;
    if (tokensOut === null) {
      return errVerdict("tokens_out_type", {
        type_name: typeof tokensOutFact.type_name === "string"
          ? tokensOutFact.type_name
          : "NoneType",
        form: "float",
      });
    }
    cost = ((uncachedIn + tokensOut) / 1000.0) * price +
      (cacheRead / 1000.0) * price * readRatio +
      (cacheWrite / 1000.0) * price * writeRatio;
  }
  return {
    cost: encodeNumber(cost),
    unknown: false,
    pricing_status: "priced",
    cache_read: cacheRead,
    cache_write: cacheWrite,
  };
}

function priceBatchVerdict(p: Obj): Obj {
  return {
    rows: asArr(p.rows).map((row) => priceVerdict(asObj(row))),
  };
}

function usageReportVerdict(p: Obj): Obj {
  const rows = asArr(p.rows).map((row) => asObj(row));
  const rowVerdicts: Obj[] = [];
  const unknownIndices: number[] = [];
  let totalTokens = 0;
  let totalCost = 0;
  rows.forEach((row, index) => {
    const aggCostRaw = factNumber(row.cost);
    const unknown = asBool(row.unknown) || !isValidMoney(aggCostRaw);
    const aggCost = isValidMoney(aggCostRaw) ? aggCostRaw : 0;
    if (unknown) {
      unknownIndices.push(index);
    } else {
      totalCost += aggCost;
    }
    totalTokens += clampCount(factNumber(row.total_tokens));
    rowVerdicts.push({
      cost: unknown ? null : round6(aggCost),
      unknown,
      pricing_status: unknown ? "unknown" : "priced",
    });
  });
  return {
    rows: rowVerdicts,
    total_tokens: encodeNumber(totalTokens),
    total_cost: round6(totalCost),
    total_cost_complete: unknownIndices.length === 0,
    unknown_indices: unknownIndices,
    known_count: rows.length - unknownIndices.length,
    model_count: rows.length,
  };
}

function ledgerReportVerdict(p: Obj): Obj {
  const rows = asArr(p.rows).map((row) => asObj(row));
  interface Agg {
    identity: number;
    tokensIn: number;
    tokensOut: number;
    cacheRead: number;
    cacheWrite: number;
    totalTokens: number;
    cost: number;
    unknown: boolean;
  }
  const order: Agg[] = [];
  const byIdentity = new Map<number, Agg>();
  for (let index = 0; index < rows.length; index++) {
    const row = rows[index];
    const verdict = priceVerdict(asObj(row.price));
    if (verdict.error) {
      return { error: { ...(verdict.error as Obj), row: index } };
    }
    const identity = typeof row.identity === "number" ? row.identity : -1;
    let agg = byIdentity.get(identity);
    if (!agg) {
      agg = {
        identity, tokensIn: 0, tokensOut: 0, cacheRead: 0,
        cacheWrite: 0, totalTokens: 0, cost: 0, unknown: false,
      };
      byIdentity.set(identity, agg);
      order.push(agg);
    }
    const tokensIn = factNumber(row.agg_tokens_in);
    if (tokensIn === null) {
      return errVerdict("agg_type", {
        field: "tokens_in", row: index,
        type_name: typeof asObj(row.agg_tokens_in).type_name === "string"
          ? asObj(row.agg_tokens_in).type_name : "NoneType",
      });
    }
    const tokensOut = factNumber(row.agg_tokens_out);
    if (tokensOut === null) {
      return errVerdict("agg_type", {
        field: "tokens_out", row: index,
        type_name: typeof asObj(row.agg_tokens_out).type_name === "string"
          ? asObj(row.agg_tokens_out).type_name : "NoneType",
      });
    }
    agg.tokensIn += clampCount(tokensIn);
    agg.tokensOut += clampCount(tokensOut);
    if (verdict.cache_read === null || verdict.cache_read === undefined) {
      return errVerdict("fact_error", { field: "cache_read", row: index });
    }
    agg.cacheRead += verdict.cache_read as number;
    if (verdict.cache_write === null || verdict.cache_write === undefined) {
      return errVerdict("fact_error", { field: "cache_write", row: index });
    }
    agg.cacheWrite += verdict.cache_write as number;
    agg.totalTokens += clampCount(tokensIn) + clampCount(tokensOut);
    if (verdict.unknown) {
      agg.unknown = true;
    } else {
      agg.cost += factNumber(verdict.cost) ?? 0;
    }
  }
  const unknownIdentities: number[] = [];
  let totalTokens = 0;
  let totalCost = 0;
  const models = order.map((agg) => {
    if (agg.unknown) {
      unknownIdentities.push(agg.identity);
    } else {
      totalCost += agg.cost;
    }
    totalTokens += agg.totalTokens;
    return {
      identity: agg.identity,
      tokens_in: encodeNumber(agg.tokensIn),
      tokens_out: encodeNumber(agg.tokensOut),
      tokens_cache_read: encodeNumber(agg.cacheRead),
      tokens_cache_write: encodeNumber(agg.cacheWrite),
      total_tokens: encodeNumber(agg.totalTokens),
      cost: agg.unknown ? null : round6(agg.cost),
      unknown: agg.unknown,
      pricing_status: agg.unknown ? "unknown" : "priced",
    };
  });
  return {
    models,
    total_tokens: encodeNumber(totalTokens),
    total_cost: round6(totalCost),
    total_cost_complete: unknownIdentities.length === 0,
    unknown_identities: unknownIdentities,
    known_count: order.length - unknownIdentities.length,
    model_count: order.length,
  };
}

function executePlanVerdict(p: Obj): Obj {
  if (asBool(p.blocked)) return { action: "blocked" };
  if (p.estimated_unknown === null || p.estimated_unknown === undefined) {
    return { action: "estimate" };
  }
  if (asBool(p.estimated_unknown)) return { action: "unknown_price" };
  return { action: "reserve" };
}

function executeOutcomeVerdict(p: Obj): Obj {
  return { action: asBool(p.reserved) ? "consume" : "over_budget" };
}

export interface EconomyBillingRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchEconomyBilling(
  request: EconomyBillingRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.economy_billing_space_id);
  switch (request.method) {
    case "budget_init":
      return budgetInitVerdict(params);
    case "budget_reserve":
      return budgetReserveVerdict(params);
    case "budget_consume":
      return budgetConsumeVerdict(params);
    case "budget_release":
      return budgetReleaseVerdict(params);
    case "budget_report":
      return budgetReportVerdict(params);
    case "cache_ratios":
      return cacheRatiosVerdict(params);
    case "price":
      return priceVerdict(params);
    case "price_batch":
      return priceBatchVerdict(params);
    case "usage_report":
      return usageReportVerdict(params);
    case "ledger_report":
      return ledgerReportVerdict(params);
    case "execute_plan":
      return executePlanVerdict(params);
    case "execute_outcome":
      return executeOutcomeVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown economy billing method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as EconomyBillingRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchEconomyBilling(request),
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
