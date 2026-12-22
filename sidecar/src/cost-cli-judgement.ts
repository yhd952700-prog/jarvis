// Cost CLI judgement core: the deterministic verdicts
// behind the CostManager CLI surface
// (src/cli/cost_commands.py) -- overview totals /
// today / per-category aggregation, breakdown
// category filtering and daily / ISO-weekly /
// monthly grouping with sorted keys, daily window
// per-day per-category sequential rounding, weekly /
// monthly tail slicing, budget remaining / pct_used
// and create / alert existence verdicts, alert
// flattening, and forecast daily-total ordering plus
// projected rounding aggregation. Python round(x, 2)
// semantics (round-half-even on the exact binary
// value, int stays int) are reproduced exactly.
// This core stores nothing and reads nothing --
// Python keeps dates, category and budget names and
// passes typed facts only (amount kind + decimal
// string, equality codes, lexicographic ranks,
// strptime / ISO probes, truthiness / hashability
// probes, index-conversion outcomes); original text
// never crosses IPC and is refilled locally. Cost
// CLI is a cold path (one user-triggered
// `python -m src.cli cost ...` run); a core outage
// fails closed and no cost verdict is fabricated.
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
// in src/cli/cost_commands.py CostManager): the
// rules are JARVIS's own judgement, moved here
// verbatim so cost CLI has ONE authority; the
// Python copy is deleted. Quirks preserved:
// breakdown parses every filtered date even for
// daily/monthly keys, an unknown period groups by
// day, items[-0:] is the whole breakdown, daily
// unknown categories start from int 0 (so an int
// amount stays int) while enum categories start
// from float 0.0, pct_used is int 0 when amount is
// not positive, forecast with no values reports an
// empty projection and int total 0.
// Narrowing registered: argparse registration /
// dispatch, demo seed data generation, Budget
// dataclass and in-memory storage, and the
// forecast_series least-squares core (existing TS
// authority) stay Python data plane; only
// aggregation / grouping / slicing / existence /
// rounding judgement moved.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: cost CLI judgement is owner-global at this
// seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CostCliCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CostCliCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CostCliCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(asObj) : [];
}

function intOr(value: unknown, fallback = -1): number {
  return typeof value === "number" && Number.isInteger(value)
    ? value
    : fallback;
}

// --- Python numeric semantics --------------------------------------
// Fact: {kind:"int"|"bool", value:"<decimal>"} |
// {kind:"float", value:"<python repr>"} | {kind:"bad"}.
type Num =
  | { kind: "int"; v: bigint }
  | { kind: "float"; v: number }
  | { kind: "bad"; v: 0 };

const BAD: Num = { kind: "bad", v: 0 };
const INT_ZERO: Num = { kind: "int", v: 0n };
const FLOAT_ZERO: Num = { kind: "float", v: 0 };

function parseNum(fact: Obj): Num {
  const value = typeof fact.value === "string" ? fact.value : "";
  if (fact.kind === "int" || fact.kind === "bool") {
    try {
      return { kind: "int", v: BigInt(value) };
    } catch {
      return BAD;
    }
  }
  if (fact.kind === "float") {
    if (value === "inf") return { kind: "float", v: Infinity };
    if (value === "-inf") return { kind: "float", v: -Infinity };
    if (value === "nan") return { kind: "float", v: NaN };
    const parsed = Number(value);
    return Number.isNaN(parsed) && value !== "nan" ? BAD : { kind: "float", v: parsed };
  }
  return BAD;
}

type Arith = { num: Num; error: string | null };

function intToFloat(v: bigint): Arith {
  const converted = Number(v);
  if (!Number.isFinite(converted)) {
    return { num: BAD, error: "overflow" };
  }
  return { num: { kind: "float", v: converted }, error: null };
}

function add(a: Num, b: Num): Arith {
  if (a.kind === "bad" || b.kind === "bad") return { num: BAD, error: "type" };
  if (a.kind === "int" && b.kind === "int") {
    return { num: { kind: "int", v: a.v + b.v }, error: null };
  }
  const fa = a.kind === "float" ? { num: a, error: null } : intToFloat(a.v);
  if (fa.error) return fa;
  const fb = b.kind === "float" ? { num: b, error: null } : intToFloat(b.v);
  if (fb.error) return fb;
  return {
    num: { kind: "float", v: (fa.num as { v: number }).v + (fb.num as { v: number }).v },
    error: null,
  };
}

function sub(a: Num, b: Num): Arith {
  if (a.kind === "bad" || b.kind === "bad") return { num: BAD, error: "type" };
  if (a.kind === "int" && b.kind === "int") {
    return { num: { kind: "int", v: a.v - b.v }, error: null };
  }
  const fa = a.kind === "float" ? { num: a, error: null } : intToFloat(a.v);
  if (fa.error) return fa;
  const fb = b.kind === "float" ? { num: b, error: null } : intToFloat(b.v);
  if (fb.error) return fb;
  return {
    num: { kind: "float", v: (fa.num as { v: number }).v - (fb.num as { v: number }).v },
    error: null,
  };
}


// Python int true division: correctly rounded quotient,
// OverflowError when the quotient exceeds float range.
function intTrueDivide(a: bigint, b: bigint): Arith {
  if (a === 0n) return { num: { kind: "float", v: 0 }, error: null };
  const negative = (a < 0n) !== (b < 0n);
  const num = a < 0n ? -a : a;
  const den = b < 0n ? -b : b;
  const e = num.toString(2).length - den.toString(2).length;
  const s = 53 - e;
  let q: bigint;
  let rem: bigint;
  let scaledDen: bigint;
  if (s >= 0) {
    const scaled = num << BigInt(s);
    q = scaled / den;
    rem = scaled % den;
    scaledDen = den;
  } else {
    scaledDen = den << BigInt(-s);
    q = num / scaledDen;
    rem = num % scaledDen;
  }
  let exponent = e - 53;
  if (q >= (1n << 53n)) {
    const dropped = q & 1n;
    q >>= 1n;
    exponent += 1;
    if (dropped === 1n && (rem > 0n || q % 2n === 1n)) q += 1n;
  } else {
    const twice = rem * 2n;
    if (twice > scaledDen || (twice === scaledDen && q % 2n === 1n)) {
      q += 1n;
    }
  }
  const value = Number(q) * 2 ** exponent;
  if (!Number.isFinite(value)) return { num: BAD, error: "overflow" };
  return { num: { kind: "float", v: negative ? -value : value }, error: null };
}

// Python sum() semantics (CPython 3.12 phases):
// int/bool items accumulate in a C long; the first
// float plain-adds to that int state and starts the
// float phase; later floats are Neumaier-compensated,
// later ints plain-add. Final f + c only when c is
// finite and nonzero. A big int drops to the generic
// left-fold path.
function sumNums(nums: Num[], boolFlags: boolean[] = []): Arith {
  const LONG_MIN = -(1n << 63n);
  const LONG_MAX = (1n << 63n) - 1n;
  let iResult = 0n;
  let fResult = 0;
  let compensation = 0;
  let floatSeen = false;
  for (let index = 0; index < nums.length; index += 1) {
    const num = nums[index];
    if (num.kind === "bad") return { num: BAD, error: "type" };
    const generic = (num.kind === "int"
        && (num.v < LONG_MIN || num.v > LONG_MAX
          || iResult + num.v < LONG_MIN
          || iResult + num.v > LONG_MAX));
    if (generic) {
      let total: Num = floatSeen
        ? {
          kind: "float",
          v: compensation !== 0 && Number.isFinite(compensation)
            ? fResult + compensation
            : fResult,
        }
        : { kind: "int", v: iResult };
      for (let rest = index; rest < nums.length; rest += 1) {
        const next = add(total, nums[rest]);
        if (next.error) return next;
        total = next.num;
      }
      return { num: total, error: null };
    }
    if (num.kind === "int") {
      if (floatSeen) {
        // Int items after a float plain-add into the
        // float accumulator; compensation is retained.
        fResult += Number(num.v);
      } else {
        iResult += num.v;
      }
    } else if (!floatSeen) {
      // Phase transition: first float plain-adds to
      // the accumulated int state, compensation zero.
      fResult = Number(iResult) + num.v;
      compensation = 0;
      iResult = 0n;
      floatSeen = true;
    } else {
      const x = num.v;
      const t = fResult + x;
      if (Math.abs(fResult) >= Math.abs(x)) {
        compensation += (fResult - t) + x;
      } else {
        compensation += (x - t) + fResult;
      }
      fResult = t;
    }
  }
  if (!floatSeen) return { num: { kind: "int", v: iResult }, error: null };
  return {
    num: {
      kind: "float",
      v: compensation !== 0 && Number.isFinite(compensation)
        ? fResult + compensation
        : fResult,
    },
    error: null,
  };
}

// Python round(x, 2): round-half-even on the exact
// binary value; int unchanged; non-finite unchanged.
function pyRound2(num: Num): Num {
  if (num.kind !== "float") return num;
  const x = num.v;
  if (!Number.isFinite(x) || x === 0) return num;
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
  // scaled = |x| * 100 = mantissa * 100 * 2^exponent
  const numerator = mantissa * 100n;
  let rounded: bigint;
  if (exponent >= 0) {
    rounded = numerator << BigInt(exponent);
  } else {
    const denominator = 1n << BigInt(-exponent);
    const quotient = numerator / denominator;
    const remainder = numerator % denominator;
    const twice = remainder * 2n;
    if (twice > denominator || (twice === denominator && quotient % 2n === 1n)) {
      rounded = quotient + 1n;
    } else {
      rounded = quotient;
    }
  }
  const digits = rounded.toString().padStart(3, "0");
  const text = `${negative ? "-" : ""}${digits.slice(0, -2)}.${digits.slice(-2)}`;
  return { kind: "float", v: Number(text) };
}

function encodeNum(num: Num): Record<string, unknown> {
  if (num.kind === "int") return { kind: "int", value: num.v.toString() };
  if (num.kind === "float") {
    let text: string;
    if (Number.isNaN(num.v)) text = "nan";
    else if (num.v === Infinity) text = "inf";
    else if (num.v === -Infinity) text = "-inf";
    else if (Object.is(num.v, -0)) text = "-0.0";
    else {
      text = String(num.v);
      if (!/[.e]/.test(text)) text += ".0";
    }
    return { kind: "float", value: text };
  }
  return { kind: "bad", value: "" };
}

function roundedEncoded(arith: Arith): Record<string, unknown> {
  return encodeNum(pyRound2(arith.num));
}

// --- ops -------------------------------------------------------------

function overviewOp(params: Obj): Record<string, unknown> {
  const records = asList(params.records);
  const todayCode = intOr(params.today_code);
  const amounts = records.map((r) => parseNum(asObj(r.amount)));
  const total = sumNums(
    amounts, records.map((r) => r.amount?.kind === "bool"));
  if (total.error) return { error_kind: total.error };
  const today = sumNums(
    amounts.filter((_, i) => intOr(records[i].date_code) === todayCode),
  );
  if (today.error) return { error_kind: today.error };
  const order: number[] = [];
  const byCategory = new Map<number, Num>();
  for (let i = 0; i < records.length; i += 1) {
    if (records[i].category_hashable !== true) return { error_kind: "type" };
    const code = intOr(records[i].category_code);
    const next = add(byCategory.get(code) ?? INT_ZERO, amounts[i]);
    if (next.error) return { error_kind: next.error };
    if (!byCategory.has(code)) order.push(code);
    byCategory.set(code, next.num);
  }
  return {
    error_kind: null,
    total: roundedEncoded(total),
    today: roundedEncoded(today),
    by_category: order.map((code) => ({
      code,
      value: encodeNum(pyRound2(byCategory.get(code) as Num)),
    })),
    record_count: records.length,
  };
}

interface GroupItem {
  rep: number;
  iso_year: number;
  iso_week: number;
  rank: number;
  sum: Num;
}

function breakdownGroups(
  records: Obj[],
  periodCode: number,
): { items: GroupItem[]; total: Arith; error: string | null } {
  const order: string[] = [];
  const groups = new Map<string, GroupItem>();
  for (let i = 0; i < records.length; i += 1) {
    const record = records[i];
    const parse = record.date_parse;
    if (parse === "value") return { items: [], total: { num: BAD, error: "value" }, error: "value" };
    if (parse !== "ok") return { items: [], total: { num: BAD, error: "type" }, error: "type" };
    let key: string;
    let rank: number;
    if (periodCode === 1) {
      key = `w:${intOr(record.iso_year)}:${intOr(record.iso_week)}`;
      rank = intOr(record.weekly_rank);
    } else if (periodCode === 2) {
      key = `m:${intOr(record.monthly_code)}`;
      rank = intOr(record.monthly_rank);
    } else {
      key = `d:${intOr(record.date_code)}`;
      rank = intOr(record.daily_rank);
    }
    const amount = parseNum(asObj(record.amount));
    const existing = groups.get(key);
    const next = add(existing?.sum ?? INT_ZERO, amount);
    if (next.error) return { items: [], total: next, error: next.error };
    if (!existing) {
      order.push(key);
      groups.set(key, {
        rep: intOr(record.rep_index, i),
        iso_year: intOr(record.iso_year),
        iso_week: intOr(record.iso_week),
        rank,
        sum: next.num,
      });
    } else {
      existing.sum = next.num;
    }
  }
  const insertion = order.map((key) => groups.get(key) as GroupItem);
  const total = sumNums(insertion.map((item) => item.sum));
  const items = [...insertion].sort((a, b) => a.rank - b.rank);
  return { items, total, error: total.error };
}

function encodeItems(items: GroupItem[]): Record<string, unknown>[] {
  return items.map((item) => ({
    rep: item.rep,
    iso_year: item.iso_year,
    iso_week: item.iso_week,
    value: encodeNum(pyRound2(item.sum)),
  }));
}

function breakdownOp(params: Obj): Record<string, unknown> {
  const all = asList(params.records);
  const categoryPresent = params.category_present === true;
  const categoryCode = intOr(params.category_code);
  const records = categoryPresent
    ? all.filter((r) => intOr(r.category_code) === categoryCode)
    : all;
  const grouped = breakdownGroups(records, intOr(params.period_code, 3));
  if (grouped.error) return { error_kind: grouped.error };
  return {
    error_kind: null,
    items: encodeItems(grouped.items),
    total: roundedEncoded(grouped.total),
    category_echo: categoryPresent ? "param" : "all",
  };
}

function dailyOp(params: Obj): Record<string, unknown> {
  const daysFact = asObj(params.days);
  if (daysFact.kind !== "ok" || typeof daysFact.value !== "string") {
    return { error_kind: "type" };
  }
  let daysBig: bigint;
  try {
    daysBig = BigInt(daysFact.value);
  } catch {
    return { error_kind: "type" };
  }
  const days = daysBig > 0n ? Number(daysBig) : 0;
  interface Entry { code: number; enum_index: number; rep_index: number; value: Num }
  const dayEntries: Entry[][] = [];
  for (let offset = 0; offset < days; offset += 1) {
    const entries: Entry[] = [];
    for (let e = 0; e < 5; e += 1) {
      entries.push({ code: -(e + 1), enum_index: e, rep_index: -1, value: FLOAT_ZERO });
    }
    dayEntries.push(entries);
  }
  const records = asList(params.records);
  for (let recordIndex = 0; recordIndex < records.length; recordIndex += 1) {
    const record = records[recordIndex];
    // Old `date in daily` hashes the date before any window test.
    if (record.date_hashable !== true) return { error_kind: "type" };
    const offset = intOr(record.day_offset, -1);
    if (offset < 0 || offset >= days) continue;
    if (record.category_hashable !== true) return { error_kind: "type" };
    const entries = dayEntries[offset];
    const enumIndex = intOr(record.enum_index);
    const code = intOr(record.category_code);
    let entry = enumIndex >= 0
      ? entries[enumIndex]
      : entries.find((e) => e.enum_index < 0 && e.code === code);
    const existing = entry ? entry.value : INT_ZERO;
    const next = add(existing, parseNum(asObj(record.amount)));
    if (next.error) return { error_kind: next.error };
    if (!entry) {
      entry = { code, enum_index: -1, rep_index: recordIndex, value: INT_ZERO };
      entries.push(entry);
    }
    entry.code = code;
    entry.value = pyRound2(next.num);
  }
  return {
    error_kind: null,
    days_echo: daysBig <= 9007199254740991n && daysBig >= -9007199254740991n
      ? Number(daysBig)
      : 0,
    days: dayEntries.map((entries, offset) => ({
      offset,
      entries: entries.map((entry) => ({
        code: entry.code,
        enum_index: entry.enum_index,
        rep_index: entry.rep_index,
        value: encodeNum(entry.value),
      })),
    })),
  };
}

function periodOp(params: Obj): Record<string, unknown> {
  const records = asList(params.records);
  const grouped = breakdownGroups(records, intOr(params.period_code, 3));
  if (grouped.error) return { error_kind: grouped.error };
  const countFact = asObj(params.count);
  if (countFact.kind !== "ok" || typeof countFact.value !== "string") {
    return { error_kind: "type" };
  }
  let count: bigint;
  try {
    count = BigInt(countFact.value);
  } catch {
    return { error_kind: "type" };
  }
  const items = grouped.items;
  const len = BigInt(items.length);
  let start: bigint;
  if (count === 0n) start = 0n;
  else if (count > 0n) start = len - count > 0n ? len - count : 0n;
  else start = -count < len ? -count : len;
  const sliced = items.slice(Number(start));
  // Old total sums the rounded breakdown values.
  const roundedTotal = sumNums(sliced.map((item) => pyRound2(item.sum)));
  if (roundedTotal.error) return { error_kind: roundedTotal.error };
  return {
    error_kind: null,
    items: encodeItems(sliced),
    sliced_len: sliced.length,
    total: roundedEncoded(roundedTotal),
  };
}

function budgetsOp(params: Obj): Record<string, unknown> {
  const budgets = asList(params.budgets);
  const rows: Record<string, unknown>[] = [];
  for (const budget of budgets) {
    const amount = parseNum(asObj(budget.amount));
    const spent = parseNum(asObj(budget.spent));
    const remaining = sub(amount, spent);
    if (remaining.error) return { error_kind: remaining.error };
    const positive = amount.kind === "int"
      ? amount.v > 0n
      : amount.kind === "float"
        ? amount.v > 0
        : false;
    let pct: Num = INT_ZERO;
    if (positive) {
      // spent / amount * 100, Python true division.
      let quotient: Arith;
      if (spent.kind === "int" && amount.kind === "int") {
        quotient = intTrueDivide(spent.v, amount.v);
        if (quotient.error) return { error_kind: quotient.error };
      } else {
        const fs = spent.kind === "float" ? { num: spent, error: null } : intToFloat((spent as { v: bigint }).v);
        if (fs.error) return { error_kind: fs.error };
        const fa = amount.kind === "float" ? { num: amount, error: null } : intToFloat((amount as { v: bigint }).v);
        if (fa.error) return { error_kind: fa.error };
        quotient = {
          num: { kind: "float", v: (fs.num as { v: number }).v / (fa.num as { v: number }).v },
          error: null,
        };
      }
      pct = {
        kind: "float",
        v: (quotient.num as { v: number }).v * 100,
      };
    }
    rows.push({
      remaining: encodeNum(pyRound2(remaining.num)),
      pct_used: encodeNum(pyRound2(pct)),
    });
  }
  return { error_kind: null, rows };
}

function existenceOp(params: Obj, foundVerdict: string, missingVerdict: string) {
  if (params.name_hashable !== true) return { error_kind: "type", verdict: null };
  const existing = Array.isArray(params.existing_codes)
    ? params.existing_codes.filter(
        (v): v is number => typeof v === "number" && Number.isInteger(v),
      )
    : [];
  const found = existing.includes(intOr(params.name_code));
  return { error_kind: null, verdict: found ? foundVerdict : missingVerdict };
}

function alertsOp(params: Obj): Record<string, unknown> {
  const counts = Array.isArray(params.alert_counts)
    ? params.alert_counts.map((v) => intOr(v, 0))
    : [];
  const pairs: Record<string, unknown>[] = [];
  counts.forEach((count, budgetIndex) => {
    for (let alertIndex = 0; alertIndex < count; alertIndex += 1) {
      pairs.push({ budget: budgetIndex, alert: alertIndex });
    }
  });
  return { error_kind: null, pairs, total: pairs.length };
}

function forecastPrepareOp(params: Obj): Record<string, unknown> {
  const records = asList(params.records);
  const order: number[] = [];
  const byDate = new Map<number, { sum: Num; rank: number }>();
  for (const record of records) {
    if (record.date_hashable !== true) return { error_kind: "type" };
    const code = intOr(record.date_code);
    const next = add(byDate.get(code)?.sum ?? INT_ZERO, parseNum(asObj(record.amount)));
    if (next.error) return { error_kind: next.error };
    if (!byDate.has(code)) {
      order.push(code);
      byDate.set(code, { sum: next.num, rank: intOr(record.date_rank) });
    } else {
      (byDate.get(code) as { sum: Num }).sum = next.num;
    }
  }
  if (params.sort_error === true && order.length > 1) {
    return { error_kind: "type" };
  }
  const sorted = [...order].sort(
    (a, b) => (byDate.get(a)?.rank ?? 0) - (byDate.get(b)?.rank ?? 0),
  );
  return {
    error_kind: null,
    values: sorted.map((code) => encodeNum((byDate.get(code) as { sum: Num }).sum)),
  };
}

function forecastFinalizeOp(params: Obj): Record<string, unknown> {
  const hasValues = params.has_values === true;
  const projectedFacts = Array.isArray(params.projected) ? params.projected : [];
  const rounded = hasValues
    ? projectedFacts.map((fact) => pyRound2(parseNum(asObj(fact))))
    : [];
  const total = sumNums(rounded);
  if (total.error) return { error_kind: total.error };
  const avg = parseNum(asObj(params.historical_avg));
  return {
    error_kind: null,
    projected: rounded.map(encodeNum),
    total: roundedEncoded(total),
    avg_daily: encodeNum(pyRound2(avg)),
  };
}

// --- dispatch -------------------------------------------------------

export interface CostCliRequest {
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

export function dispatchCostCli(
  request: CostCliRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.cost_cli_space_id);
  switch (request.method) {
    case "overview":
      return overviewOp(params);
    case "breakdown":
      return breakdownOp(params);
    case "daily":
      return dailyOp(params);
    case "period":
      return periodOp(params);
    case "budgets":
      return budgetsOp(params);
    case "create_budget":
      return existenceOp(params, "exists", "create");
    case "add_alert":
      return existenceOp(params, "found", "missing");
    case "alerts":
      return alertsOp(params);
    case "forecast_prepare":
      return forecastPrepareOp(params);
    case "forecast_finalize":
      return forecastFinalizeOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown cost cli method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CostCliRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCostCli(request),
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
