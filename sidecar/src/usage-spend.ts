// Usage spend core: the metrics usage-spend judgement
// (spend bucket known-part with unpriced rows never
// zero-filled, daily/ISO-week/monthly buckets in sorted
// key order plus the all-rows total, per-model cost
// share with unknown-price models at null share, and
// per-employee load with usage rollup), as a
// deterministic verdict. This core stores nothing and
// reads nothing -- Python keeps the usage/task ledger
// rows as single truth and passes typed facts only:
// per-row cost/token conversion outcomes (value or the
// Python error class+message, surfaced in the deleted
// evaluation order), opaque day/week/month/model/
// assignee indices with sort ranks, and task status
// category booleans. Model names, dates, assignee ids,
// ledger rows and credentials never cross IPC; strings
// refill locally in Python by index.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/common/metrics_registry.py _spend_bucket /
// _usage_spend / _model_share / _employee_load): the
// rules are JARVIS's own judgement, moved here verbatim
// so the verdict has ONE authority; the Python copy is
// deleted. Quirks preserved: unpriced (cost None) rows
// count separately and the bucket cost is null unless
// every row is priced, known part is the left-to-right
// double sum rounded half-even to 6 places; bucket
// evaluation order is cost loop, then len, then
// tokens_in sum, then tokens_out sum (conversion
// errors surface in that order, token sums are exact
// integers); spend buckets evaluate daily, weekly,
// monthly, then the all-rows total; model share total
// known sums priced rows in event order before any
// bucket, share uses the rounded known part over that
// total times 100 rounded to 2 places only when the
// model is fully priced and the total is positive, and
// the final model order is CPython timsort on
// (-(known part or 0), model name) with nan known parts
// comparing exactly as Python tuple keys do; employee
// load buckets evaluate in sorted assignee order and
// the final order is open descending then assignee id.
// Core unavailable fails closed in Python: the call
// raises -- no metrics verdict is fabricated locally
// and no Python fallback decision path runs when the
// core is down.
// - Space guard layer + JSON dispatch are the JARVIS
//   seam: the signed envelope Space must match the
//   params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space.
//   Calls travel under the global_legacy bucket, which
//   grants nothing.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { roundDecimal } from "./usage-grouping.ts";

export const GLOBAL_SPACE = "global_legacy";

export class UsageSpendCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "UsageSpendCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new UsageSpendCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function err(error: string, message: string): Obj {
  return { error, message };
}

function num(value: unknown): number {
  return typeof value === "number" && Number.isInteger(value) ? value : 0;
}

// Per-row conversion outcome facts captured in Python
// extraction: cost is unpriced / a double (finite, or
// "inf"/"-inf"/"nan") / the float() refusal; tokens are
// exact decimal integers or the int() refusal.
type CostFact =
  | { kind: "unpriced" }
  | { kind: "value"; value: number }
  | { kind: "error"; error: string; message: string };

type TokenFact =
  | { kind: "value"; value: bigint }
  | { kind: "error"; error: string; message: string };

interface RowFact {
  cost: CostFact;
  tokensIn: TokenFact;
  tokensOut: TokenFact;
  dayIndex: number;
  dayRank: number;
  weekIndex: number;
  weekRank: number;
  monthIndex: number;
  monthRank: number;
  modelIndex: number;
  modelRank: number;
  botIndex: number;
  botRank: number;
}

function errorFact(raw: Obj): { error: string; message: string } {
  return {
    error: typeof raw.class === "string" ? raw.class : "ValueError",
    message: typeof raw.message === "string" ? raw.message : "",
  };
}

function costFact(raw: unknown): CostFact {
  const fact = asObj(raw);
  if (fact.t === "error") return { kind: "error", ...errorFact(fact) };
  if (fact.t === "value") {
    const v = fact.v;
    if (typeof v === "number") return { kind: "value", value: v };
    if (v === "inf") return { kind: "value", value: Infinity };
    if (v === "-inf") return { kind: "value", value: -Infinity };
    if (v === "nan") return { kind: "value", value: NaN };
    return { kind: "value", value: NaN };
  }
  return { kind: "unpriced" };
}

function tokenFact(raw: unknown): TokenFact {
  const fact = asObj(raw);
  if (fact.t === "error") return { kind: "error", ...errorFact(fact) };
  const v = typeof fact.v === "string" ? fact.v : "0";
  try {
    return { kind: "value", value: BigInt(v) };
  } catch {
    return { kind: "value", value: 0n };
  }
}

function rowFact(raw: unknown): RowFact {
  const row = asObj(raw);
  return {
    cost: costFact(row.cost),
    tokensIn: tokenFact(row.tokens_in),
    tokensOut: tokenFact(row.tokens_out),
    dayIndex: num(row.day_index),
    dayRank: num(row.day_rank),
    weekIndex: num(row.week_index),
    weekRank: num(row.week_rank),
    monthIndex: num(row.month_index),
    monthRank: num(row.month_rank),
    modelIndex: num(row.model_index),
    modelRank: num(row.model_rank),
    botIndex: num(row.bot_index),
    botRank: num(row.bot_rank),
  };
}

function rowsOf(params: Obj, key: string): RowFact[] {
  const rows = Array.isArray(params[key]) ? params[key] : [];
  return rows.map(rowFact);
}

interface Bucket {
  calls: number;
  tokensIn: bigint;
  tokensOut: bigint;
  costKnownPart: string;
  knownValue: number;
  cost: string | null;
  costComplete: boolean;
  unpricedRows: number;
}

type BucketResult =
  | { ok: true; bucket: Bucket }
  | { ok: false; error: string; message: string };

// The deleted _spend_bucket, evaluation order verbatim:
// cost loop (unpriced counted, priced summed left to
// right), then len(rows), then tokens_in, then
// tokens_out. lenError is the captured len() refusal
// for iterator/unsized inputs, surfaced where the
// deleted dict literal evaluated len.
function bucketOf(rows: RowFact[], lenError?: Obj): BucketResult {
  let known = 0.0;
  let unpriced = 0;
  for (const row of rows) {
    if (row.cost.kind === "unpriced") unpriced += 1;
    else if (row.cost.kind === "error") {
      return { ok: false, error: row.cost.error, message: row.cost.message };
    } else known += row.cost.value;
  }
  if (lenError) {
    const refusal = errorFact(lenError);
    return { ok: false, ...refusal };
  }
  let tokensIn = 0n;
  for (const row of rows) {
    if (row.tokensIn.kind === "error") {
      return {
        ok: false,
        error: row.tokensIn.error,
        message: row.tokensIn.message,
      };
    }
    tokensIn += row.tokensIn.value;
  }
  let tokensOut = 0n;
  for (const row of rows) {
    if (row.tokensOut.kind === "error") {
      return {
        ok: false,
        error: row.tokensOut.error,
        message: row.tokensOut.message,
      };
    }
    tokensOut += row.tokensOut.value;
  }
  const knownPart = roundDecimal(known, 6);
  return {
    ok: true,
    bucket: {
      calls: rows.length,
      tokensIn,
      tokensOut,
      costKnownPart: knownPart,
      knownValue: decodeMoney(knownPart),
      cost: unpriced === 0 ? knownPart : null,
      costComplete: unpriced === 0,
      unpricedRows: unpriced,
    },
  };
}

function decodeMoney(text: string): number {
  if (text === "inf") return Infinity;
  if (text === "-inf") return -Infinity;
  if (text === "nan") return NaN;
  return Number(text);
}

function bucketOut(bucket: Bucket): Obj {
  return {
    calls: bucket.calls,
    tokens_in: bucket.tokensIn.toString(),
    tokens_out: bucket.tokensOut.toString(),
    cost_known_part: bucket.costKnownPart,
    cost: bucket.cost,
    cost_complete: bucket.costComplete,
    unpriced_rows: bucket.unpricedRows,
  };
}

function judgeBucket(params: Obj): Obj {
  const lenError = params.len_error ? asObj(params.len_error) : undefined;
  const result = bucketOf(rowsOf(params, "rows"), lenError);
  if (!result.ok) return err(result.error, result.message);
  return { error: null, ...bucketOut(result.bucket) };
}

function groupedBuckets(
  rows: RowFact[],
  indexOf: (row: RowFact) => number,
  rankOf: (row: RowFact) => number,
): Obj[] | Obj {
  const groups = new Map<number, { rank: number; rows: RowFact[] }>();
  for (const row of rows) {
    const index = indexOf(row);
    if (index < 0) continue;
    let group = groups.get(index);
    if (!group) {
      group = { rank: rankOf(row), rows: [] };
      groups.set(index, group);
    }
    group.rows.push(row);
  }
  const ordered = [...groups.entries()].sort((a, b) => a[1].rank - b[1].rank);
  const out: Obj[] = [];
  for (const [index, group] of ordered) {
    const result = bucketOf(group.rows);
    if (!result.ok) return err(result.error, result.message);
    out.push({ index, ...bucketOut(result.bucket) });
  }
  return out;
}

function judgeSpend(params: Obj): Obj {
  const rows = rowsOf(params, "rows");
  // Deleted evaluation order: daily, weekly, monthly,
  // rows_without_date, total.
  const daily = groupedBuckets(rows, (r) => r.dayIndex, (r) => r.dayRank);
  if (!Array.isArray(daily)) return daily;
  const weekly = groupedBuckets(rows, (r) => r.weekIndex, (r) => r.weekRank);
  if (!Array.isArray(weekly)) return weekly;
  const monthly = groupedBuckets(
    rows, (r) => r.monthIndex, (r) => r.monthRank);
  if (!Array.isArray(monthly)) return monthly;
  const noDate = rows.filter((r) => r.dayIndex < 0).length;
  const totalRows = params.total_empty === true ? [] : rows;
  const lenError = params.total_len_error
    ? asObj(params.total_len_error)
    : undefined;
  const total = bucketOf(totalRows, lenError);
  if (!total.ok) return err(total.error, total.message);
  return {
    error: null,
    daily,
    weekly,
    monthly,
    rows_without_date: noDate,
    total: bucketOut(total.bucket),
  };
}

interface ModelRow {
  index: number;
  rank: number;
  bucket: Bucket;
  sharePct: string | null;
  pricingStatus: string;
}

// Python tuple key (-(known part or 0), model name):
// nan is truthy in Python, so a nan known part keys as
// -nan and compares unequal to everything, deciding by
// < alone; -0.0/0.0 are falsy and key as 0.
function modelLess(a: ModelRow, b: ModelRow): boolean {
  const ka = a.bucket.knownValue === 0 ? 0 : -a.bucket.knownValue;
  const kb = b.bucket.knownValue === 0 ? 0 : -b.bucket.knownValue;
  if (ka === kb) return a.rank < b.rank;
  return ka < kb;
}

// CPython list.sort(key=...) for model rows, nan known
// parts included: stable timsort with < comparisons on
// the tuple key (same port as backup-retention.ts,
// keyed by modelLess).
const MIN_GALLOP = 7;

function gallopLeft(
  key: ModelRow,
  a: ModelRow[],
  base: number,
  len: number,
  hint: number,
): number {
  let lastOfs = 0;
  let ofs = 1;
  if (modelLess(key, a[base + hint])) {
    const maxOfs = hint + 1;
    while (ofs < maxOfs && modelLess(key, a[base + hint - ofs])) {
      lastOfs = ofs;
      ofs = (ofs << 1) + 1;
      if (ofs <= 0) ofs = maxOfs;
    }
    if (ofs > maxOfs) ofs = maxOfs;
    const tmp = lastOfs;
    lastOfs = hint - ofs + 1;
    ofs = hint - tmp + 1;
  } else {
    const maxOfs = len - hint;
    while (ofs < maxOfs && !modelLess(key, a[base + hint + ofs])) {
      lastOfs = ofs;
      ofs = (ofs << 1) + 1;
      if (ofs <= 0) ofs = maxOfs;
    }
    if (ofs > maxOfs) ofs = maxOfs;
    lastOfs += hint;
    ofs += hint;
  }
  while (lastOfs < ofs) {
    const mid = lastOfs + ((ofs - lastOfs) >> 1);
    if (modelLess(key, a[base + mid])) ofs = mid;
    else lastOfs = mid + 1;
  }
  return ofs;
}

function gallopRight(
  key: ModelRow,
  a: ModelRow[],
  base: number,
  len: number,
  hint: number,
): number {
  let lastOfs = 0;
  let ofs = 1;
  if (modelLess(a[base + hint], key)) {
    const maxOfs = len - hint;
    while (ofs < maxOfs && modelLess(a[base + hint + ofs], key)) {
      lastOfs = ofs;
      ofs = (ofs << 1) + 1;
      if (ofs <= 0) ofs = maxOfs;
    }
    if (ofs > maxOfs) ofs = maxOfs;
    lastOfs += hint;
    ofs += hint;
  } else {
    const maxOfs = hint + 1;
    while (ofs < maxOfs && !modelLess(a[base + hint - ofs], key)) {
      lastOfs = ofs;
      ofs = (ofs << 1) + 1;
      if (ofs <= 0) ofs = maxOfs;
    }
    if (ofs > maxOfs) ofs = maxOfs;
    const tmp = lastOfs;
    lastOfs = hint - ofs + 1;
    ofs = hint - tmp + 1;
  }
  while (lastOfs < ofs) {
    const mid = lastOfs + ((ofs - lastOfs) >> 1);
    if (modelLess(a[base + mid], key)) lastOfs = mid + 1;
    else ofs = mid;
  }
  return ofs;
}

interface SortState {
  a: ModelRow[];
  minGallop: number;
  stack: Array<{ start: number; len: number }>;
}

function mergeLo(
  state: SortState,
  base1: number,
  len1: number,
  base2: number,
  len2: number,
): void {
  const a = state.a;
  const tmp = a.slice(base1, base1 + len1);
  let dest = base1;
  let c1 = 0;
  let c2 = base2;
  a[dest++] = a[c2++];
  len2--;
  if (len2 === 0) {
    while (len1-- > 0) a[dest++] = tmp[c1++];
    return;
  }
  if (len1 === 1) {
    while (len2 > 0) {
      a[dest++] = a[c2++];
      len2--;
    }
    a[dest] = tmp[c1];
    return;
  }
  let minGallop = state.minGallop;
  for (;;) {
    let count1 = 0;
    let count2 = 0;
    for (;;) {
      if (modelLess(a[c2], tmp[c1])) {
        a[dest++] = a[c2++];
        count2++;
        count1 = 0;
        len2--;
        if (len2 === 0) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          while (len1-- > 0) a[dest++] = tmp[c1++];
          return;
        }
      } else {
        a[dest++] = tmp[c1++];
        count1++;
        count2 = 0;
        len1--;
        if (len1 === 1) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          while (len2 > 0) {
            a[dest++] = a[c2++];
            len2--;
          }
          a[dest] = tmp[c1];
          return;
        }
      }
      if ((count1 | count2) >= minGallop) break;
    }
    do {
      count1 = gallopLeft(a[c2], tmp, c1, len1, 0);
      if (count1 > 0) {
        for (let i = 0; i < count1; i++) a[dest++] = tmp[c1++];
        len1 -= count1;
        if (len1 === 1) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          while (len2 > 0) {
            a[dest++] = a[c2++];
            len2--;
          }
          a[dest] = tmp[c1];
          return;
        }
        if (len1 === 0) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          return;
        }
      }
      a[dest++] = a[c2++];
      len2--;
      if (len2 === 0) {
        state.minGallop = minGallop < 1 ? 1 : minGallop;
        while (len1-- > 0) a[dest++] = tmp[c1++];
        return;
      }
      count2 = gallopRight(tmp[c1], a, c2, len2, 0);
      if (count2 > 0) {
        for (let i = 0; i < count2; i++) a[dest++] = a[c2++];
        len2 -= count2;
        if (len2 === 0) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          while (len1-- > 0) a[dest++] = tmp[c1++];
          return;
        }
      }
      a[dest++] = tmp[c1++];
      len1--;
      if (len1 === 1) {
        state.minGallop = minGallop < 1 ? 1 : minGallop;
        while (len2 > 0) {
          a[dest++] = a[c2++];
          len2--;
        }
        a[dest] = tmp[c1];
        return;
      }
      minGallop--;
    } while (count1 >= MIN_GALLOP || count2 >= MIN_GALLOP);
    if (minGallop < 0) minGallop = 0;
    minGallop += 2;
  }
}

function mergeHi(
  state: SortState,
  base1: number,
  len1: number,
  base2: number,
  len2: number,
): void {
  const a = state.a;
  const tmp = a.slice(base2, base2 + len2);
  let dest = base2 + len2 - 1;
  let c1 = base1 + len1 - 1;
  let c2 = len2 - 1;
  a[dest--] = a[c1--];
  len1--;
  if (len1 === 0) {
    while (len2-- > 0) a[dest--] = tmp[c2--];
    return;
  }
  if (len2 === 1) {
    dest -= len1;
    c1 -= len1;
    a.slice(c1 + 1, c1 + 1 + len1).forEach((v, i) => { a[dest + 1 + i] = v; });
    a[dest] = tmp[c2];
    return;
  }
  let minGallop = state.minGallop;
  for (;;) {
    let count1 = 0;
    let count2 = 0;
    for (;;) {
      if (modelLess(tmp[c2], a[c1])) {
        a[dest--] = a[c1--];
        count1++;
        count2 = 0;
        len1--;
        if (len1 === 0) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          while (len2-- > 0) a[dest--] = tmp[c2--];
          return;
        }
      } else {
        a[dest--] = tmp[c2--];
        count2++;
        count1 = 0;
        len2--;
        if (len2 === 1) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          dest -= len1;
          c1 -= len1;
          a.slice(c1 + 1, c1 + 1 + len1).forEach((v, i) => { a[dest + 1 + i] = v; });
          a[dest] = tmp[c2];
          return;
        }
      }
      if ((count1 | count2) >= minGallop) break;
    }
    do {
      count1 = len1 - gallopLeft(tmp[c2], a, base1, len1, len1 - 1);
      if (count1 > 0) {
        dest -= count1;
        c1 -= count1;
        a.slice(c1 + 1, c1 + 1 + count1).forEach((v, i) => { a[dest + 1 + i] = v; });
        len1 -= count1;
        if (len1 === 0) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          while (len2-- > 0) a[dest--] = tmp[c2--];
          return;
        }
      }
      a[dest--] = tmp[c2--];
      len2--;
      if (len2 === 1) {
        state.minGallop = minGallop < 1 ? 1 : minGallop;
        dest -= len1;
        c1 -= len1;
        a.slice(c1 + 1, c1 + 1 + len1).forEach((v, i) => { a[dest + 1 + i] = v; });
        a[dest] = tmp[c2];
        return;
      }
      count2 = len2 - gallopRight(a[c1], tmp, 0, len2, len2 - 1);
      if (count2 > 0) {
        dest -= count2;
        c2 -= count2;
        for (let i = 0; i < count2; i++) a[dest + 1 + i] = tmp[c2 + 1 + i];
        len2 -= count2;
        if (len2 === 1) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          dest -= len1;
          c1 -= len1;
          a.slice(c1 + 1, c1 + 1 + len1).forEach((v, i) => { a[dest + 1 + i] = v; });
          a[dest] = tmp[c2];
          return;
        }
        if (len2 === 0) {
          state.minGallop = minGallop < 1 ? 1 : minGallop;
          return;
        }
      }
      a[dest--] = a[c1--];
      len1--;
      if (len1 === 0) {
        state.minGallop = minGallop < 1 ? 1 : minGallop;
        while (len2-- > 0) a[dest--] = tmp[c2--];
        return;
      }
      minGallop--;
    } while (count1 >= MIN_GALLOP || count2 >= MIN_GALLOP);
    if (minGallop < 0) minGallop = 0;
    minGallop += 2;
  }
}

function mergeAt(state: SortState, i: number): void {
  const stack = state.stack;
  const base1 = stack[i].start;
  let len1 = stack[i].len;
  const base2 = stack[i + 1].start;
  let len2 = stack[i + 1].len;
  stack[i].len = len1 + len2;
  if (i === stack.length - 3) {
    stack[i + 1] = stack[i + 2];
  }
  stack.pop();
  // Trim already-ordered heads/tails like CPython merge_at.
  const k = gallopLeft(state.a[base2], state.a, base1, len1, 0);
  const trimmedBase1 = base1 + k;
  len1 -= k;
  if (len1 === 0) return;
  len2 = gallopRight(
    state.a[trimmedBase1 + len1 - 1],
    state.a,
    base2,
    len2,
    len2 - 1,
  );
  if (len2 === 0) return;
  if (len1 <= len2) mergeLo(state, trimmedBase1, len1, base2, len2);
  else mergeHi(state, trimmedBase1, len1, base2, len2);
}

function mergeCollapse(state: SortState): void {
  const stack = state.stack;
  while (stack.length > 1) {
    let n = stack.length - 2;
    if (n > 0 && stack[n - 1].len <= stack[n].len + stack[n + 1].len) {
      if (stack[n - 1].len < stack[n + 1].len) n--;
      mergeAt(state, n);
    } else if (stack[n].len <= stack[n + 1].len) {
      mergeAt(state, n);
    } else {
      break;
    }
  }
}

function mergeForceCollapse(state: SortState): void {
  const stack = state.stack;
  while (stack.length > 1) {
    let n = stack.length - 2;
    if (n > 0 && stack[n - 1].len < stack[n + 1].len) n--;
    mergeAt(state, n);
  }
}

function pythonSortedModels(input: ModelRow[]): ModelRow[] {
  const a = [...input];
  const n = a.length;
  if (n < 2) return a;
  let minRun = n;
  let r = 0;
  while (minRun >= 64) {
    r |= minRun & 1;
    minRun >>= 1;
  }
  minRun += r;
  const state: SortState = { a, minGallop: MIN_GALLOP, stack: [] };
  let lo = 0;
  let remaining = n;
  while (remaining > 0) {
    // Count the next run; descending runs are reversed in place.
    let runLen: number;
    if (lo + 1 === n) {
      runLen = 1;
    } else if (modelLess(a[lo + 1], a[lo])) {
      let end = lo + 2;
      while (end < n && modelLess(a[end], a[end - 1])) end++;
      runLen = end - lo;
      let left = lo;
      let right = end - 1;
      while (left < right) {
        const tmp = a[left];
        a[left] = a[right];
        a[right] = tmp;
        left++;
        right--;
      }
    } else {
      let end = lo + 2;
      while (end < n && !(modelLess(a[end], a[end - 1]))) end++;
      runLen = end - lo;
    }
    if (runLen < minRun) {
      const force = Math.min(remaining, minRun);
      // Binary insertion sort a[lo:lo+force], first runLen sorted.
      for (let start = lo + runLen; start < lo + force; start++) {
        const pivot = a[start];
        let left = lo;
        let right = start;
        while (left < right) {
          const mid = (left + right) >> 1;
          if (modelLess(pivot, a[mid])) right = mid;
          else left = mid + 1;
        }
        for (let i = start; i > left; i--) a[i] = a[i - 1];
        a[left] = pivot;
      }
      runLen = force;
    }
    state.stack.push({ start: lo, len: runLen });
    mergeCollapse(state);
    lo += runLen;
    remaining -= runLen;
  }
  mergeForceCollapse(state);
  return a;
}

function judgeModelShare(params: Obj): Obj {
  const rows = rowsOf(params, "rows");
  // Deleted order: group by model, then total known
  // sums priced rows in event order (an iterator input
  // is exhausted by grouping, so its total is the empty
  // sum), then buckets in sorted model order.
  // The deleted total was Python sum() over floats:
  // Neumaier compensated summation, not a plain
  // left-to-right += (the bucket known part is the
  // plain loop; this total is not).
  let totalKnown = 0;
  let compensation = 0;
  if (params.total_empty !== true) {
    for (const row of rows) {
      if (row.cost.kind === "error") {
        return err(row.cost.error, row.cost.message);
      }
      if (row.cost.kind === "value") {
        const value = row.cost.value;
        const next = totalKnown + value;
        if (Math.abs(totalKnown) >= Math.abs(value)) {
          compensation += (totalKnown - next) + value;
        } else {
          compensation += (value - next) + totalKnown;
        }
        totalKnown = next;
      }
    }
    if (compensation !== 0 && Number.isFinite(totalKnown)) {
      totalKnown += compensation;
    }
  }
  const groups = new Map<number, { rank: number; rows: RowFact[] }>();
  for (const row of rows) {
    let group = groups.get(row.modelIndex);
    if (!group) {
      group = { rank: row.modelRank, rows: [] };
      groups.set(row.modelIndex, group);
    }
    group.rows.push(row);
  }
  const ordered = [...groups.entries()].sort((a, b) => a[1].rank - b[1].rank);
  const out: ModelRow[] = [];
  for (const [index, group] of ordered) {
    const result = bucketOf(group.rows);
    if (!result.ok) return err(result.error, result.message);
    const bucket = result.bucket;
    let sharePct: string | null = null;
    if (bucket.costComplete && totalKnown > 0) {
      sharePct = roundDecimal(bucket.knownValue / totalKnown * 100, 2);
    }
    out.push({
      index,
      rank: group.rank,
      bucket,
      sharePct,
      pricingStatus: bucket.costComplete ? "priced" : "unknown_price",
    });
  }
  const sorted = pythonSortedModels(out);
  return {
    error: null,
    models: sorted.map((row) => ({
      index: row.index,
      ...bucketOut(row.bucket),
      share_pct: row.sharePct,
      pricing_status: row.pricingStatus,
    })),
  };
}

interface LoadEntry {
  index: number;
  rank: number;
  open: number;
  running: number;
  completed: number;
  failed: number;
  totalTasks: number;
  usageRows: RowFact[];
}

function judgeEmployeeLoad(params: Obj): Obj {
  const entries = new Map<number, LoadEntry>();
  const entryOf = (index: number, rank: number): LoadEntry => {
    let entry = entries.get(index);
    if (!entry) {
      entry = {
        index, rank, open: 0, running: 0, completed: 0,
        failed: 0, totalTasks: 0, usageRows: [],
      };
      entries.set(index, entry);
    }
    return entry;
  };
  const tasks = Array.isArray(params.tasks) ? params.tasks : [];
  for (const raw of tasks) {
    const task = asObj(raw);
    const entry = entryOf(num(task.assignee_index), num(task.assignee_rank));
    entry.totalTasks += 1;
    if (task.open === true) entry.open += 1;
    if (task.running === true) entry.running += 1;
    if (task.completed === true) entry.completed += 1;
    if (task.failed === true) entry.failed += 1;
  }
  for (const row of rowsOf(params, "events")) {
    entryOf(row.botIndex, row.botRank).usageRows.push(row);
  }
  // Deleted order: usage buckets in sorted assignee
  // order, then final order open descending, id ascending.
  const ordered = [...entries.values()].sort((a, b) => a.rank - b.rank);
  const out: Obj[] = [];
  for (const entry of ordered) {
    const result = bucketOf(entry.usageRows);
    if (!result.ok) return err(result.error, result.message);
    const usage = result.bucket;
    out.push({
      index: entry.index,
      rank: entry.rank,
      open: entry.open,
      running: entry.running,
      completed: entry.completed,
      failed: entry.failed,
      total_tasks: entry.totalTasks,
      usage_calls: usage.calls,
      usage_tokens: (usage.tokensIn + usage.tokensOut).toString(),
      usage_cost_known_part: usage.costKnownPart,
      usage_unpriced_rows: usage.unpricedRows,
    });
  }
  out.sort((a, b) => {
    const byOpen = (b.open as number) - (a.open as number);
    return byOpen !== 0 ? byOpen : (a.rank as number) - (b.rank as number);
  });
  return { error: null, rows: out };
}

export interface UsageSpendRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Obj;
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

export function dispatchUsageSpend(
  request: UsageSpendRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.usage_spend_space_id);
  switch (request.method) {
    case "bucket":
      return judgeBucket(params);
    case "spend":
      return judgeSpend(params);
    case "model_share":
      return judgeModelShare(params);
    case "employee_load":
      return judgeEmployeeLoad(params);
    default:
      return fail(
        "unknown_method",
        `unknown usage spend method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as UsageSpendRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchUsageSpend(request),
      }),
    );
  } catch (error) {
    const errObj = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: errObj.name, message: errObj.message, reason: errObj.reason },
      }),
    );
    process.exitCode = 1;
  }
}
