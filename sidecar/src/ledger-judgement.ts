// Ledger judgement core: the invoice-draft judgement
// (labeled amount candidates beating bare ones, max
// candidate selection, Python round-half-even to
// cents, first date match validity, merchant line
// selection over the first three lines skipping
// date/amount lines with a 30-char cap plan,
// category keyword first-hit order with other
// fallback) and the monthly summary aggregation
// (per-category subtotals in first-appearance order,
// total, count) as a deterministic unit plan.
// This core stores nothing and reads nothing --
// Python keeps the OCR text, merchant and category
// names as single truth and passes typed facts only:
// category hit booleans, amount candidate numbers
// (regex extraction and float conversion stay
// Python), date year/month/day numbers, merchant
// line date/amount presence booleans, and for the
// summary opaque category codes with amount numbers.
// Receipt text, merchant text, category names and
// keyword text never cross IPC; Python refills them
// locally by index/code. SQLite storage and the
// account filter stay Python.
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
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/calendar_ledger/ledger.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// ledger judgement has ONE authority; the Python copy
// is deleted. Quirks preserved: a labeled candidate
// set wins over bare amounts even when a bare amount
// is larger; the maximum candidate is the amount;
// cents use Python round-half-even on the binary
// float product; an invalid first date match yields
// no date (later matches are not tried); the merchant
// is the first of the first three non-empty lines
// that carries neither a date nor a labeled amount;
// category is the first keyword category that hits;
// monthly subtotals keep first-appearance order and
// integer cents stay exact beyond 2^53 (BigInt).
// Sidecar unavailable fails closed in Python: no
// amount or summary is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: invoice parsing has no Space of its own and
// travels under the global_legacy envelope (the
// gateway owns account/Space isolation); a payload
// claiming a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class LedgerJudgementCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "LedgerJudgementCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new LedgerJudgementCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

// Category order is the first-hit order of the
// extraction probe table in Python; the keyword text
// itself never crosses IPC.
const CATEGORY_COUNT = 6;
const MERCHANT_MAX = 30;
const MERCHANT_LINES = 3;

function categoryIndex(value: unknown): number {
  const hits = Array.isArray(value) ? value : [];
  for (let i = 0; i < CATEGORY_COUNT; i += 1) {
    if (hits[i] === true) return i;
  }
  return -1;
}

// Python round(x) on a finite float: round half to
// even on the exact binary value, returned as an
// exact integer. Amounts here are non-negative, but
// the sign is handled for completeness.
function pythonRoundToBigInt(x: number): bigint {
  if (!Number.isFinite(x)) {
    fail("amount_overflow", "cannot convert float infinity to integer");
  }
  if (Number.isInteger(x)) return BigInt(x);
  const floor = Math.floor(x);
  const frac = x - floor;
  let rounded: number;
  if (frac > 0.5) rounded = floor + 1;
  else if (frac < 0.5) rounded = floor;
  else rounded = floor % 2 === 0 ? floor : floor + 1;
  return BigInt(rounded);
}

type Candidate = { kind: string; value: number };

function candidates(value: unknown): Candidate[] {
  if (!Array.isArray(value)) return [];
  const out: Candidate[] = [];
  for (const item of value) {
    const obj = asObj(item);
    if (obj.kind === "inf") {
      out.push({ kind: "inf", value: Number.POSITIVE_INFINITY });
    } else if (
      obj.kind === "finite" &&
      typeof obj.value === "number" &&
      Number.isFinite(obj.value)
    ) {
      out.push({ kind: "finite", value: obj.value });
    }
  }
  return out;
}

function amountVerdict(params: Obj): {
  amount_cents: string | null;
  amount_overflow: boolean;
} {
  const labeled = candidates(params.labeled);
  const pool = labeled.length > 0 ? labeled : candidates(params.bare);
  if (pool.length === 0) {
    return { amount_cents: null, amount_overflow: false };
  }
  let best = pool[0].value;
  for (const candidate of pool) {
    if (candidate.value > best) best = candidate.value;
  }
  const product = best * 100;
  if (!Number.isFinite(product)) {
    return { amount_cents: null, amount_overflow: true };
  }
  return {
    amount_cents: pythonRoundToBigInt(product).toString(),
    amount_overflow: false,
  };
}

function isLeapYear(year: number): boolean {
  return year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
}

function dateVerdict(
  value: unknown,
): { year: number; month: number; day: number } | null {
  const obj = asObj(value);
  const { year, month, day } = obj;
  if (
    typeof year !== "number" ||
    typeof month !== "number" ||
    typeof day !== "number" ||
    !Number.isInteger(year) ||
    !Number.isInteger(month) ||
    !Number.isInteger(day)
  ) {
    return null;
  }
  // Python datetime.date range: year 1..9999.
  if (year < 1 || year > 9999 || month < 1 || month > 12) return null;
  const daysInMonth = [
    31,
    isLeapYear(year) ? 29 : 28,
    31,
    30,
    31,
    30,
    31,
    31,
    30,
    31,
    30,
    31,
  ][month - 1];
  if (day < 1 || day > daysInMonth) return null;
  return { year, month, day };
}

function merchantIndex(value: unknown): number {
  const lines = Array.isArray(value) ? value : [];
  const limit = Math.min(lines.length, MERCHANT_LINES);
  for (let i = 0; i < limit; i += 1) {
    const line = asObj(lines[i]);
    if (line.has_date !== true && line.has_amount !== true) return i;
  }
  return -1;
}

function parseVerdict(params: Obj): Record<string, unknown> {
  const amount = amountVerdict(params);
  return {
    amount_cents: amount.amount_cents,
    amount_overflow: amount.amount_overflow,
    occurred_on: dateVerdict(params.date),
    merchant_index: merchantIndex(params.merchant_lines),
    merchant_max: MERCHANT_MAX,
    category_index: categoryIndex(params.category_hits),
  };
}

// Monthly aggregation mirrors Python arithmetic:
// start from int 0, add each amount in order; integer
// cents stay exact (BigInt) until a float amount
// enters, after which IEEE double addition takes
// over exactly as Python int+float would.
type Accumulator =
  | { kind: "int"; value: bigint }
  | { kind: "float"; value: number };

function addAmount(acc: Accumulator, amount: Obj): Accumulator {
  if (amount.kind === "int" && typeof amount.value === "string") {
    let parsed: bigint;
    try {
      parsed = BigInt(amount.value);
    } catch {
      return acc;
    }
    if (acc.kind === "int") {
      return { kind: "int", value: acc.value + parsed };
    }
    return { kind: "float", value: acc.value + Number(parsed) };
  }
  const numeric =
    amount.kind === "inf"
      ? Number.POSITIVE_INFINITY
      : amount.kind === "neg_inf"
        ? Number.NEGATIVE_INFINITY
        : amount.kind === "nan"
          ? Number.NaN
          : typeof amount.value === "number"
            ? amount.value
            : 0;
  const base = acc.kind === "int" ? Number(acc.value) : acc.value;
  return { kind: "float", value: base + numeric };
}

function encodeAmount(acc: Accumulator): Record<string, unknown> {
  if (acc.kind === "int") {
    return { kind: "int", value: acc.value.toString() };
  }
  if (Number.isNaN(acc.value)) return { kind: "nan" };
  if (acc.value === Number.POSITIVE_INFINITY) return { kind: "inf" };
  if (acc.value === Number.NEGATIVE_INFINITY) return { kind: "neg_inf" };
  return { kind: "float", value: acc.value };
}

// Python sum() total, mirroring CPython's state
// machine: exact integer accumulation while every
// amount is an int; the first float amount goes
// through the general int+float addition, later
// float amounts use Neumaier compensated summation
// (compensation skipped when the running sum is not
// finite, keeping inf/nan propagation identical),
// later int amounts that fit a C long are added
// plainly, and an int amount beyond C long breaks
// to the general path (compensation applied, then
// reset). Integer cents therefore stay exact and
// float totals round as the deleted Python did.
function totalVerdict(rows: unknown[]): {
  total: Accumulator;
  overflow: boolean;
} {
  const amounts = rows.map((row) => asObj(asObj(row).amount));
  let intSum = 0n;
  let state: { sum: number; compensation: number } | null = null;
  const floatValue = (amount: Obj): number =>
    amount.kind === "inf"
      ? Number.POSITIVE_INFINITY
      : amount.kind === "neg_inf"
        ? Number.NEGATIVE_INFINITY
        : amount.kind === "nan"
          ? Number.NaN
          : typeof amount.value === "number"
            ? amount.value
            : 0;
  for (const amount of amounts) {
    if (state === null) {
      if (amount.kind === "int" && typeof amount.value === "string") {
        try {
          intSum += BigInt(amount.value);
        } catch {
          // Malformed facts are ignored, as in addAmount.
        }
        continue;
      }
      if (!Number.isFinite(Number(intSum))) {
        return { total: { kind: "float", value: 0 }, overflow: true };
      }
      state = {
        sum: Number(intSum) + floatValue(amount),
        compensation: 0,
      };
      continue;
    }
    if (amount.kind === "int" && typeof amount.value === "string") {
      let parsed: bigint;
      try {
        parsed = BigInt(amount.value);
      } catch {
        continue;
      }
      if (parsed >= -(2n ** 63n) && parsed <= 2n ** 63n - 1n) {
        state.sum += Number(parsed);
      } else if (!Number.isFinite(Number(parsed))) {
        return { total: { kind: "float", value: 0 }, overflow: true };
      } else {
        const base =
          state.compensation &&
          Number.isFinite(state.compensation)
            ? state.sum + state.compensation
            : state.sum;
        state = { sum: base + Number(parsed), compensation: 0 };
      }
      continue;
    }
    const value = floatValue(amount);
    const next = state.sum + value;
    if (Number.isFinite(next)) {
      if (Math.abs(state.sum) >= Math.abs(value)) {
        state.compensation += state.sum - next + value;
      } else {
        state.compensation += value - next + state.sum;
      }
    }
    state.sum = next;
  }
  if (state === null) {
    return { total: { kind: "int", value: intSum }, overflow: false };
  }
  const total =
    state.compensation && Number.isFinite(state.compensation)
      ? state.sum + state.compensation
      : state.sum;
  return { total: { kind: "float", value: total }, overflow: false };
}

function monthlyVerdict(params: Obj): Record<string, unknown> {
  const rows = Array.isArray(params.rows) ? params.rows : [];

  const order: number[] = [];
  const byCategory = new Map<number, Accumulator>();
  for (const row of rows) {
    const obj = asObj(row);
    const code =
      typeof obj.category_code === "number" &&
      Number.isInteger(obj.category_code)
        ? obj.category_code
        : -1;
    const amount = asObj(obj.amount);
    if (!byCategory.has(code)) {
      byCategory.set(code, { kind: "int", value: 0n });
      order.push(code);
    }
    byCategory.set(code, addAmount(byCategory.get(code)!, amount));
  }
  const totalResult = totalVerdict(rows);
  return {
    count: rows.length,
    amount_overflow: totalResult.overflow,
    total: encodeAmount(totalResult.total),
    by_category: order.map((code) => ({
      category_code: code,
      amount: encodeAmount(byCategory.get(code)!),
    })),
  };
}

export interface LedgerJudgementRequest {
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

export function dispatchLedgerJudgement(
  request: LedgerJudgementRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.ledger_judgement_space_id);
  switch (request.method) {
    case "parse_invoice":
      return parseVerdict(params);
    case "guess_category":
      return { category_index: categoryIndex(params.category_hits) };
    case "monthly_summary":
      return monthlyVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown ledger judgement method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as LedgerJudgementRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchLedgerJudgement(request),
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
