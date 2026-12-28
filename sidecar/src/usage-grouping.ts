// Usage grouping core: the usage-summary grouping
// judgement (task-key derivation precedence
// correlation_task > goal_session > chat_session >
// correlation > unknown, cost rollup with unpriced-model
// collection and round(..., 6) half-even, per-task and
// per-bot grouping with dominant-model tie-break by name
// order, cost-descending order with unpriced groups
// sinking last, workbench-session bot attribution,
// per-model grouping and call counts), as deterministic
// verdicts. This core stores nothing and reads nothing --
// Python keeps usage rows as single truth and passes
// typed facts only: identity-encoded task/bot/model
// candidate codes with sort ranks, classification
// booleans and numeric value facts. Task ids, bot ids,
// model names, session/correlation ids and credentials
// never cross IPC.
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
// src/gateway/usage_summary.py _task_key / _cost_rollup /
// _group_tasks / _group_bots / _event_bot_id): the rules
// are JARVIS's own judgement, moved here verbatim so the
// verdict has ONE authority; the Python copy is deleted.
// Quirks preserved: an unpriced row whose model name is
// empty collects no unknown model, so the rollup can
// still read priced/complete; tokens use int(x or 0)
// (falsy facts become 0 unconverted, conversion errors
// keep their Python error class, in event order, tokens
// before cost rollup); cost uses float(cost) per priced
// row in row order; unknown models dedup then sort by
// name; a group's source is its first row's source;
// dominant model ties break by name order; task order
// is (unpriced last, -cost-or-known-part, -calls, task
// id); bot order is bot id; model order is model name.
// Counts/tokens return as decimal strings so exact
// integers survive; money returns as decimal strings
// the adapter float()s back to the same double.
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a
//   Space must claim the envelope Space. Calls travel
//   under the explicit endpoint Space when given, else
//   the global_legacy bucket, which grants nothing.
//   Sidecar unavailable fails closed in Python: the call
//   raises, no grouping is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class UsageGroupingCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "UsageGroupingCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new UsageGroupingCoreError(reason, message, params);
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

type IntResult =
  | { ok: true; value: bigint }
  | { ok: false; error: string; message: string };

const PY_SPACE =
  /^[\s\u001c-\u001f\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+|[\s\u001c-\u001f\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+$/g;

function parsePyIntText(text: string): IntResult {
  const trimmed = text.replace(PY_SPACE, "");
  const match = /^([+-]?)([0-9](?:_?[0-9])*)$/.exec(trimmed);
  if (!match) {
    return {
      ok: false,
      error: "ValueError",
      message: `invalid literal for int(): ${text}`,
    };
  }
  const digits = match[2].replace(/_/g, "");
  return { ok: true, value: BigInt((match[1] === "-" ? "-" : "") + digits) };
}

// Python int(fact) with error class preserved.
function pyInt(fact: Fact): IntResult {
  switch (fact.kind) {
    case "bool":
      return { ok: true, value: fact.value === true ? 1n : 0n };
    case "int":
      return parsePyIntText(String(fact.value));
    case "float": {
      if (fact.value === "nan") {
        return {
          ok: false,
          error: "ValueError",
          message: "cannot convert float NaN to integer",
        };
      }
      if (fact.value === "inf" || fact.value === "-inf") {
        return {
          ok: false,
          error: "OverflowError",
          message: "cannot convert float infinity to integer",
        };
      }
      const num =
        typeof fact.value === "number" ? fact.value : Number(fact.value);
      return { ok: true, value: BigInt(Math.trunc(num)) };
    }
    case "string":
    case "bytes":
      return parsePyIntText(String(fact.value ?? ""));
    default:
      return {
        ok: false,
        error: "TypeError",
        message:
          "int() argument must be a string, a bytes-like object or a real number",
      };
  }
}

// Python int(fact or 0): falsy facts become 0 unconverted.
function pyIntOrZero(fact: Fact): IntResult {
  if (!fact.truthy) return { ok: true, value: 0n };
  return pyInt(fact);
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

// Python float(str), exact grammar (after balance-alerts core).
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
    const frac =
      dot + 1 < mantissaEnd ? digitPart(chars, dot + 1, mantissaEnd) : "";
    if (whole === null || frac === null) return null;
    if (whole === "" && frac === "") return null;
    mantissa = `${whole || "0"}.${frac || "0"}`;
  }
  return Number(`${sign}${mantissa}${exponent}`);
}

// Python float(value): error name is what the old code propagated.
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
    if (/[^\x00-\x7f]/.test(fact.value)) return "ValueError";
    const ascii = fact.value.replace(/[\u0085\u00a0]/g, "\u0000");
    return parsePythonFloat(ascii) ?? "ValueError";
  }
  return "TypeError";
}

// Python round(x, digits): half-even on the exact binary
// value, returned as a decimal string. Non-finite passes
// through. Exported for the usage-report core, which
// composes this authority instead of copying it.
export function roundDecimal(x: number, digits: number): string {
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
  const numerator = mantissa * 10n ** BigInt(digits);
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
  const text = scaled.toString().padStart(digits + 1, "0");
  const whole = text.slice(0, -digits);
  const fracDigits = text.slice(-digits).replace(/0+$/, "");
  const body = fracDigits ? `${whole}.${fracDigits}` : whole;
  return negative && scaled !== 0n ? `-${body}` : body;
}

function err(error: string, message: string): Record<string, unknown> {
  return { error, message };
}

interface EventFact {
  taskSeg: number;
  taskSegRank: number;
  segPresent: boolean;
  session: number;
  sessionRank: number;
  sessionGoal: boolean;
  sessionNonempty: boolean;
  correlation: number;
  correlationRank: number;
  correlationNonempty: boolean;
  unknown: number;
  unknownRank: number;
  botWorkbench: number;
  botWorkbenchRank: number;
  isWorkbench: boolean;
  actor: number;
  actorRank: number;
  model: number;
  modelRank: number;
  modelNonempty: boolean;
  tokensIn: Fact;
  tokensOut: Fact;
  cost: Fact | null;
}

function num(value: unknown): number {
  return typeof value === "number" && Number.isInteger(value) ? value : 0;
}

function eventsOf(params: Obj): EventFact[] {
  const rows = Array.isArray(params.events) ? params.events : [];
  return rows.map((raw) => {
    const e = asObj(raw);
    return {
      taskSeg: num(e.task_seg),
      taskSegRank: num(e.task_seg_rank),
      segPresent: e.seg_present === true,
      session: num(e.session),
      sessionRank: num(e.session_rank),
      sessionGoal: e.session_goal === true,
      sessionNonempty: e.session_nonempty === true,
      correlation: num(e.correlation),
      correlationRank: num(e.correlation_rank),
      correlationNonempty: e.correlation_nonempty === true,
      unknown: num(e.unknown),
      unknownRank: num(e.unknown_rank),
      botWorkbench: num(e.bot_workbench),
      botWorkbenchRank: num(e.bot_workbench_rank),
      isWorkbench: e.is_workbench === true,
      actor: num(e.actor),
      actorRank: num(e.actor_rank),
      model: num(e.model),
      modelRank: num(e.model_rank),
      modelNonempty: e.model_nonempty === true,
      tokensIn: asFact(e.tokens_in),
      tokensOut: asFact(e.tokens_out),
      cost: e.cost === null || e.cost === undefined ? null : asFact(e.cost),
    };
  });
}

function taskOf(e: EventFact): { code: number; rank: number; source: string } {
  if (e.segPresent) {
    return { code: e.taskSeg, rank: e.taskSegRank, source: "correlation_task" };
  }
  if (e.sessionGoal) {
    return { code: e.session, rank: e.sessionRank, source: "goal_session" };
  }
  if (e.sessionNonempty) {
    return { code: e.session, rank: e.sessionRank, source: "chat_session" };
  }
  if (e.correlationNonempty) {
    return {
      code: e.correlation,
      rank: e.correlationRank,
      source: "correlation",
    };
  }
  return { code: e.unknown, rank: e.unknownRank, source: "unknown" };
}

function botOf(e: EventFact): { code: number; rank: number; source: string } {
  if (e.isWorkbench) {
    return {
      code: e.botWorkbench,
      rank: e.botWorkbenchRank,
      source: "workbench_session",
    };
  }
  return { code: e.actor, rank: e.actorRank, source: "actor" };
}

interface Rollup {
  cost: string | null;
  costKnownPart: string;
  costKnownValue: number;
  costComplete: boolean;
  pricingStatus: string;
  unknownModels: number[];
}

type RollupResult =
  | { ok: true; rollup: Rollup }
  | { ok: false; error: string; message: string };

function round6(x: number): string {
  return roundDecimal(x, 6);
}

// Exported for the usage-report core: Python int(fact or 0)
// conversion judgement stays in this authority.
export function pyIntOrZeroFact(raw: unknown): IntResult {
  return pyIntOrZero(asFact(raw));
}

function rollupOf(rows: EventFact[]): RollupResult {
  let known = 0.0;
  const unknown: Array<{ code: number; rank: number }> = [];
  for (const row of rows) {
    if (row.cost === null) {
      if (
        row.modelNonempty &&
        !unknown.some((u) => u.code === row.model)
      ) {
        unknown.push({ code: row.model, rank: row.modelRank });
      }
    } else {
      const value = pyFloat(row.cost);
      if (typeof value === "string") {
        return {
          ok: false,
          error: value,
          message: `float() conversion failed: ${value}`,
        };
      }
      known += value;
    }
  }
  unknown.sort((a, b) => a.rank - b.rank);
  const complete = unknown.length === 0;
  const knownPart = round6(known);
  return {
    ok: true,
    rollup: {
      cost: complete ? knownPart : null,
      costKnownPart: knownPart,
      costKnownValue:
        knownPart === "inf"
          ? Infinity
          : knownPart === "-inf"
            ? -Infinity
            : knownPart === "nan"
              ? NaN
              : Number(knownPart),
      costComplete: complete,
      pricingStatus: complete ? "priced" : "unknown_price",
      unknownModels: unknown.map((u) => u.code),
    },
  };
}

function rollupOut(rollup: Rollup): Record<string, unknown> {
  return {
    cost: rollup.cost,
    cost_known_part: rollup.costKnownPart,
    cost_complete: rollup.costComplete,
    pricing_status: rollup.pricingStatus,
    unknown_models: rollup.unknownModels,
  };
}

interface Bucket {
  code: number;
  rank: number;
  source: string;
  rows: EventFact[];
  calls: number;
  tokensIn: bigint;
  tokensOut: bigint;
  models: Map<number, { rank: number; count: number }>;
}

type GroupResult =
  | { ok: true; buckets: Bucket[] }
  | { ok: false; error: string; message: string };

function groupOf(
  events: EventFact[],
  keyOf: (e: EventFact) => { code: number; rank: number; source: string },
): GroupResult {
  const buckets = new Map<number, Bucket>();
  for (const e of events) {
    const key = keyOf(e);
    let bucket = buckets.get(key.code);
    if (!bucket) {
      bucket = {
        code: key.code,
        rank: key.rank,
        source: key.source,
        rows: [],
        calls: 0,
        tokensIn: 0n,
        tokensOut: 0n,
        models: new Map(),
      };
      buckets.set(key.code, bucket);
    }
    bucket.rows.push(e);
    bucket.calls += 1;
    const tin = pyIntOrZero(e.tokensIn);
    if (!tin.ok) return tin;
    bucket.tokensIn += tin.value;
    const tout = pyIntOrZero(e.tokensOut);
    if (!tout.ok) return tout;
    bucket.tokensOut += tout.value;
    const model = bucket.models.get(e.model);
    if (model) model.count += 1;
    else bucket.models.set(e.model, { rank: e.modelRank, count: 1 });
  }
  return { ok: true, buckets: [...buckets.values()] };
}

function groupTasks(params: Obj): Record<string, unknown> {
  const grouped = groupOf(eventsOf(params), taskOf);
  if (!grouped.ok) return err(grouped.error, grouped.message);
  const items: Array<Record<string, unknown> & { sortCost: number }> = [];
  for (const bucket of grouped.buckets) {
    const rolled = rollupOf(bucket.rows);
    if (!rolled.ok) return err(rolled.error, rolled.message);
    const modelEntries = [...bucket.models.entries()].map(
      ([code, m]) => ({ code, rank: m.rank, count: m.count }),
    );
    const dominant = [...modelEntries].sort(
      (a, b) => b.count - a.count || a.rank - b.rank,
    )[0];
    const models = [...modelEntries]
      .sort((a, b) => a.rank - b.rank)
      .map((m) => m.code);
    items.push({
      task: bucket.code,
      task_rank: bucket.rank,
      source: bucket.source,
      model: dominant.code,
      models,
      calls: bucket.calls,
      tokens_in: bucket.tokensIn.toString(),
      tokens_out: bucket.tokensOut.toString(),
      total_tokens: (bucket.tokensIn + bucket.tokensOut).toString(),
      ...rollupOut(rolled.rollup),
      sortCost: rolled.rollup.costKnownValue,
      cost_is_null: rolled.rollup.cost === null,
    });
  }
  items.sort((a, b) => {
    const aNull = a.cost_is_null ? 1 : 0;
    const bNull = b.cost_is_null ? 1 : 0;
    if (aNull !== bNull) return aNull - bNull;
    if (a.sortCost !== b.sortCost) return b.sortCost - a.sortCost;
    if (a.calls !== b.calls) return (b.calls as number) - (a.calls as number);
    return (a.task_rank as number) - (b.task_rank as number);
  });
  for (const item of items) {
    delete item.sortCost;
    delete item.cost_is_null;
    delete item.task_rank;
  }
  return { error: null, message: null, items };
}

function groupBots(params: Obj): Record<string, unknown> {
  const grouped = groupOf(eventsOf(params), botOf);
  if (!grouped.ok) return err(grouped.error, grouped.message);
  const items: Array<Record<string, unknown> & { rank: number }> = [];
  for (const bucket of grouped.buckets) {
    const rolled = rollupOf(bucket.rows);
    if (!rolled.ok) return err(rolled.error, rolled.message);
    const models = [...bucket.models.entries()]
      .map(([code, m]) => ({ code, rank: m.rank }))
      .sort((a, b) => a.rank - b.rank)
      .map((m) => m.code);
    items.push({
      bot: bucket.code,
      rank: bucket.rank,
      source: bucket.source,
      calls: bucket.calls,
      tokens_in: bucket.tokensIn.toString(),
      tokens_out: bucket.tokensOut.toString(),
      total_tokens: (bucket.tokensIn + bucket.tokensOut).toString(),
      models,
      ...rollupOut(rolled.rollup),
    });
  }
  items.sort((a, b) => a.rank - b.rank);
  for (const item of items) delete item.rank;
  return { error: null, message: null, items };
}

function rollup(params: Obj): Record<string, unknown> {
  const rolled = rollupOf(eventsOf(params));
  if (!rolled.ok) return err(rolled.error, rolled.message);
  return { error: null, message: null, ...rollupOut(rolled.rollup) };
}

function botIds(params: Obj): Record<string, unknown> {
  return {
    error: null,
    message: null,
    bots: eventsOf(params).map((e) => botOf(e).code),
  };
}

function modelCalls(params: Obj): Record<string, unknown> {
  const counts = new Map<number, number>();
  for (const e of eventsOf(params)) {
    counts.set(e.model, (counts.get(e.model) ?? 0) + 1);
  }
  return {
    error: null,
    message: null,
    items: [...counts.entries()].map(([model, calls]) => ({ model, calls })),
  };
}

function modelGroup(params: Obj): Record<string, unknown> {
  const events = eventsOf(params);
  // Old Space-branch order: whole rollup, token sums, then
  // per-model grouping (tokens in event order, rollup per
  // model in first-seen order), finally model-name order.
  const whole = rollupOf(events);
  if (!whole.ok) return err(whole.error, whole.message);
  let tokensIn = 0n;
  for (const e of events) {
    const converted = pyIntOrZero(e.tokensIn);
    if (!converted.ok) return err(converted.error, converted.message);
    tokensIn += converted.value;
  }
  let tokensOut = 0n;
  for (const e of events) {
    const converted = pyIntOrZero(e.tokensOut);
    if (!converted.ok) return err(converted.error, converted.message);
    tokensOut += converted.value;
  }
  interface ModelBucket {
    code: number;
    rank: number;
    calls: number;
    tokensIn: bigint;
    tokensOut: bigint;
    rows: EventFact[];
  }
  const buckets = new Map<number, ModelBucket>();
  for (const e of events) {
    let bucket = buckets.get(e.model);
    if (!bucket) {
      bucket = {
        code: e.model,
        rank: e.modelRank,
        calls: 0,
        tokensIn: 0n,
        tokensOut: 0n,
        rows: [],
      };
      buckets.set(e.model, bucket);
    }
    bucket.calls += 1;
    const tin = pyIntOrZero(e.tokensIn);
    if (!tin.ok) return err(tin.error, tin.message);
    bucket.tokensIn += tin.value;
    const tout = pyIntOrZero(e.tokensOut);
    if (!tout.ok) return err(tout.error, tout.message);
    bucket.tokensOut += tout.value;
    bucket.rows.push(e);
  }
  const byModel: Array<Record<string, unknown> & { rank: number }> = [];
  for (const bucket of buckets.values()) {
    const rolled = rollupOf(bucket.rows);
    if (!rolled.ok) return err(rolled.error, rolled.message);
    byModel.push({
      model: bucket.code,
      rank: bucket.rank,
      calls: bucket.calls,
      tokens_in: bucket.tokensIn.toString(),
      tokens_out: bucket.tokensOut.toString(),
      ...rollupOut(rolled.rollup),
    });
  }
  byModel.sort((a, b) => a.rank - b.rank);
  for (const item of byModel) delete item.rank;
  return {
    error: null,
    message: null,
    calls: events.length,
    tokens_in: tokensIn.toString(),
    tokens_out: tokensOut.toString(),
    rollup: rollupOut(whole.rollup),
    by_model: byModel,
  };
}

export interface UsageGroupingRequest {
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

export function dispatchUsageGrouping(
  request: UsageGroupingRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.usage_grouping_space_id);
  switch (request.method) {
    case "group_tasks":
      return groupTasks(params);
    case "group_bots":
      return groupBots(params);
    case "rollup":
      return rollup(params);
    case "bot_ids":
      return botIds(params);
    case "model_calls":
      return modelCalls(params);
    case "model_group":
      return modelGroup(params);
    default:
      return fail(
        "unknown_method",
        `unknown usage grouping method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as UsageGroupingRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchUsageGrouping(request),
      }),
    );
  } catch (error) {
    const errObj = error as Error & {
      reason?: string;
      params?: Record<string, unknown>;
    };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: {
          name: errObj.name,
          message: errObj.message,
          reason: errObj.reason,
          params: errObj.params,
        },
      }),
    );
    process.exitCode = 1;
  }
}
