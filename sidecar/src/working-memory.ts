// Working memory core: the short-term attentional buffer
// judgement (priority weights / initial activation / decay
// rate tables; add capacity eviction order -- first clear
// below-threshold non-critical items, then force-evict the
// lowest weight*activation with critical protection; decay
// amount with the critical reprieve floor; active threshold
// filter + weight*activation sort + limit slice; focus /
// defocus / refresh / chunk activation boosts with caps;
// promote only to a strictly higher weight; maintenance
// rehearsal refreshing critical/high only; stats
// distributions / average / utilization rounding) as
// deterministic verdicts. This core stores nothing and
// reads nothing -- Python keeps the items (content, ids,
// tags, type names, source) as single truth and passes
// typed facts only: priority enum facts, activation /
// decay-rate / capacity / threshold / duration numeric
// facts, type/priority group indices and match booleans.
// Content, item ids, tags, type names and source never
// cross IPC; verdicts return indices / encoded activations
// and Python applies them locally, including the partial
// mutations the deleted Python judgement had already made
// before refusing (decay activations before a mid-loop
// TypeError, evictions before an unhashable new priority,
// a promoted priority before a bad activation, ...).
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
// src/ai/memory/working_memory.py): the rules are
// JARVIS's own judgement, moved here verbatim so working
// memory has ONE authority; the Python copy is deleted.
// Quirks preserved: weight defaults differ by site
// (active sort 1.0, evict/promote 0); a plain string
// priority matches the str-Enum member everywhere except
// stats, where .value raises AttributeError; search keeps
// nan-activation items (nan is not below threshold) while
// active/type/tag filters drop them; Python min/max nan
// semantics (min(1, nan)=1, max(0, nan)=0); limit 0/None
// means all items, negative limits slice from the end;
// decay intervals cap at 5 and critical items are floored
// at min_activation+0.01 instead of removed; stats
// rounding is Python round-half-even. Sidecar unavailable
// fails closed in Python: judged operations raise instead
// of adding, evicting or fabricating statistics.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// this module has no Space binding, so calls travel under
// the global_legacy bucket; a payload claiming a Space
// must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class WorkingMemoryCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "WorkingMemoryCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new WorkingMemoryCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

// Judgement refusal the deleted Python raised as a builtin
// (TypeError / ZeroDivisionError / AttributeError). It is
// returned as a verdict, not thrown, so the partial
// mutations already simulated travel back with it.
class Refusal {
  reason: string;
  errorIndex: number | null;
  constructor(reason: string, errorIndex: number | null = null) {
    this.reason = reason;
    this.errorIndex = errorIndex;
  }
}

function refuse(reason: string, errorIndex: number | null = null): never {
  throw new Refusal(reason, errorIndex);
}

// Numeric fact: {value: finite, integer}, {special:
// "nan"|"inf"|"-inf", integer}, {bool} (Python bool is
// int 1/0) or {other: true} (non-numeric; the deleted
// Python arithmetic/comparison raised TypeError).
interface Num {
  value: number;
  integer: boolean;
  other: boolean;
  // String activation/threshold facts carry a batch rank:
  // the deleted Python compared str < str lexicographically
  // (activation vs min_activation), while every arithmetic
  // use raised TypeError. Rank preserves the comparison
  // without the string content crossing IPC.
  strRank: number | null;
}

function num(raw: unknown): Num {
  const fact = asObj(raw);
  if (typeof fact.bool === "boolean") {
    return { value: fact.bool ? 1 : 0, integer: true, other: false, strRank: null };
  }
  if (fact.other === true) {
    return { value: 0, integer: false, other: true, strRank: null };
  }
  if (typeof fact.str_rank === "number") {
    return { value: 0, integer: false, other: false, strRank: fact.str_rank };
  }
  const integer = fact.integer === true;
  if (fact.special === "nan") return { value: NaN, integer, other: false, strRank: null };
  if (fact.special === "inf") {
    return { value: Infinity, integer, other: false, strRank: null };
  }
  if (fact.special === "-inf") {
    return { value: -Infinity, integer, other: false, strRank: null };
  }
  if (typeof fact.value === "number") {
    return { value: fact.value, integer, other: false, strRank: null };
  }
  return fail("invalid_fact", "numeric fact is malformed");
}

function need(value: Num, errorIndex: number | null = null): number {
  if (value.other || value.strRank !== null) {
    refuse("type_error", errorIndex);
  }
  return value.value;
}

// Python comparison between an activation and the
// threshold: str vs str is lexicographic (batch rank),
// str vs number raises, number vs number is numeric.
function compareLess(
  a: Num, b: Num, errorIndex: number | null = null,
): boolean {
  if (a.strRank !== null && b.strRank !== null) {
    return a.strRank < b.strRank;
  }
  return need(a, errorIndex) < need(b, errorIndex);
}

function compareGreaterEqual(
  a: Num, b: Num, errorIndex: number | null = null,
): boolean {
  if (a.strRank !== null && b.strRank !== null) {
    return a.strRank >= b.strRank;
  }
  return need(a, errorIndex) >= need(b, errorIndex);
}

// Float verdicts cross as strings so nan/inf/-0 survive
// JSON; Python float() of the string is the same double.
function encodeFloat(value: number): string {
  if (Number.isNaN(value)) return "nan";
  if (value === Infinity) return "inf";
  if (value === -Infinity) return "-inf";
  if (Object.is(value, -0)) return "-0.0";
  return String(value);
}

// Python min/max: min(a, b) is b if b < a else a;
// max(a, b) is b if b > a else a. NaN second argument
// therefore loses to the first (Math.min/max propagate).
function pyMin(a: number, b: number): number {
  return b < a ? b : a;
}
function pyMax(a: number, b: number): number {
  return b > a ? b : a;
}

// Python round(x, places): half-even on the exact binary
// value, via BigInt decomposition of the double.
function roundHalfEven(value: number, places: number): number {
  if (!Number.isFinite(value) || value === 0) return value;
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  const bits = view.getBigUint64(0);
  const sign = (bits >> 63n) === 1n ? -1n : 1n;
  const expBits = Number((bits >> 52n) & 0x7ffn);
  let mantissa = bits & ((1n << 52n) - 1n);
  let exp: number;
  if (expBits === 0) {
    exp = -1074;
  } else {
    mantissa |= 1n << 52n;
    exp = expBits - 1075;
  }
  let numerator = mantissa * 5n ** BigInt(places);
  let denominator = 1n;
  const shift = exp + places;
  if (shift >= 0) numerator <<= BigInt(shift);
  else denominator <<= BigInt(-shift);
  let quotient = numerator / denominator;
  const remainder = numerator % denominator;
  const twice = remainder * 2n;
  if (twice > denominator ||
      (twice === denominator && quotient % 2n === 1n)) {
    quotient += 1n;
  }
  return Number(sign * quotient) / 10 ** places;
}

// Priority fact: {kind: "text", text, is_enum,
// is_priority} for a MemoryPriority member or a plain
// string (the str-Enum member matched the plain string in
// the deleted Python dict lookups and equality checks; a
// different Enum with the same value did not, hence
// is_priority), {kind: "unhashable"} for list/dict/set
// (dict lookup raised TypeError), {kind: "other"} else.
interface Priority {
  text: string | null;
  isEnum: boolean;
  unhashable: boolean;
}

function priority(raw: unknown): Priority {
  const fact = asObj(raw);
  if (fact.kind === "text" && typeof fact.text === "string" &&
      (fact.is_priority === true || fact.is_enum !== true)) {
    return { text: fact.text, isEnum: fact.is_enum === true, unhashable: false };
  }
  return {
    text: null,
    isEnum: fact.is_enum === true,
    unhashable: fact.kind === "unhashable",
  };
}

const WEIGHTS: Record<string, number> = {
  critical: 10.0, high: 5.0, medium: 2.0, low: 1.0, fleeting: 0.3,
};
const INITIAL: Record<string, number> = {
  critical: 1.0, high: 0.8, medium: 0.6, low: 0.4, fleeting: 0.2,
};
const DECAY_RATES: Record<string, number> = {
  critical: 0.02, high: 0.05, medium: 0.1, low: 0.2, fleeting: 0.5,
};

function tableLookup(
  table: Record<string, number>,
  prio: Priority,
  fallback: number,
  errorIndex: number | null = null,
): number {
  if (prio.unhashable) refuse("type_error", errorIndex);
  if (prio.text !== null && prio.text in table) return table[prio.text];
  return fallback;
}

interface Row {
  index: number;
  priority: Priority;
  activation: Num;
  decayRate: Num;
  timeSince: Num;
  alive: boolean;
  match: string;
}

function rowsOf(params: Obj): Row[] {
  const raw = Array.isArray(params.rows) ? params.rows : [];
  return raw.map((entry, index) => {
    const row = asObj(entry);
    return {
      index,
      priority: priority(row.priority),
      activation: num(row.activation),
      decayRate: num(row.decay_rate),
      timeSince: num(row.time_since_ms),
      alive: true,
      match: typeof row.match === "string" ? row.match : "no",
    };
  });
}

interface Partial {
  decay_applied: boolean;
  activations: (string | null)[];
  removed_indices: number[];
  evict_indices: number[];
}

function newPartial(rowCount: number): Partial {
  return {
    decay_applied: false,
    activations: Array<string | null>(rowCount).fill(null),
    removed_indices: [],
    evict_indices: [],
  };
}

// Decay simulation shared by add/active/filter/decay.
// Mutates row activations and partial.activations as it
// goes; removals only land in partial after the whole
// loop succeeds (the deleted Python deleted after the
// loop, so a mid-loop refusal removed nothing).
function simulateDecay(
  rows: Row[],
  interval: Num,
  minActivation: Num,
  partial: Partial,
): void {
  const toRemove: Row[] = [];
  for (const row of rows) {
    if (!row.alive) continue;
    const timeSince = need(row.timeSince, row.index);
    const intervalMs = need(interval, row.index);
    if (intervalMs === 0) refuse("zero_division", row.index);
    const intervals = timeSince / intervalMs;
    const rate = need(row.decayRate, row.index);
    const decayAmount = rate * pyMin(intervals, 5.0);
    const activation = need(row.activation, row.index);
    let next = pyMax(0.0, activation - decayAmount);
    row.activation = { value: next, integer: false, other: false, strRank: null };
    partial.activations[row.index] = encodeFloat(next);
    if (compareLess(row.activation, minActivation, row.index)) {
      const threshold = need(minActivation, row.index);
      if (row.priority.text === "critical") {
        next = threshold + 0.01;
        row.activation = { value: next, integer: false, other: false, strRank: null };
        partial.activations[row.index] = encodeFloat(next);
      } else {
        toRemove.push(row);
      }
    }
  }
  for (const row of toRemove) {
    row.alive = false;
    partial.removed_indices.push(row.index);
  }
  partial.decay_applied = true;
}

function maybeDecay(
  rows: Row[],
  params: Obj,
  partial: Partial,
): void {
  const elapsed = num(params.elapsed_ms);
  const interval = num(params.decay_interval_ms);
  const elapsedMs = need(elapsed);
  const intervalMs = need(interval);
  if (elapsedMs >= intervalMs) {
    simulateDecay(rows, interval, num(params.min_activation), partial);
  }
}

function verdict(
  partial: Partial,
  extra: Record<string, unknown>,
): Record<string, unknown> {
  return { ok: true, ...partial, ...extra };
}

function refusalVerdict(
  partial: Partial,
  error: Refusal,
  extra: Record<string, unknown> = {},
): Record<string, unknown> {
  return {
    ok: false,
    reason: error.reason,
    error_index: error.errorIndex,
    ...partial,
    ...extra,
  };
}

function addVerdict(params: Obj): Record<string, unknown> {
  const rows = rowsOf(params);
  const partial = newPartial(rows.length);
  try {
    maybeDecay(rows, params, partial);
    const capacity = num(params.capacity);
    const minActivation = num(params.min_activation);
    const aliveCount = () => rows.filter((row) => row.alive).length;
    if (aliveCount() >= need(capacity)) {
      // Evict all below threshold (non-critical); the list
      // is built fully before any deletion lands.
      const threshold = minActivation;
      const toEvict: Row[] = [];
      for (const row of rows) {
        if (!row.alive) continue;
        if (compareLess(row.activation, threshold, row.index) &&
            row.priority.text !== "critical") {
          toEvict.push(row);
        }
      }
      for (const row of toEvict) {
        row.alive = false;
        partial.evict_indices.push(row.index);
      }
    }
    if (aliveCount() >= need(capacity)) {
      const alive = rows.filter((row) => row.alive);
      if (alive.length > 0) {
        const keys: (number | string)[] = alive.map((row) => {
          const weight = tableLookup(WEIGHTS, row.priority, 0, row.index);
          if (row.activation.strRank !== null) {
            // int 0 * str is "" in Python; float weight * str
            // raised TypeError.
            if (weight === 0) return "";
            refuse("type_error", row.index);
          }
          return weight * need(row.activation, row.index);
        });
        const keyLess = (a: number | string, b: number | string,
                         index: number): boolean => {
          if (typeof a !== typeof b) refuse("type_error", index);
          return a < b;
        };
        let best = 0;
        for (let i = 1; i < alive.length; i += 1) {
          if (keyLess(keys[i], keys[best], alive[i].index)) best = i;
        }
        if (alive[best].priority.text === "critical") {
          const nonCritical = alive
            .map((row, i) => ({ row, i }))
            .filter(({ row }) => row.priority.text !== "critical");
          if (nonCritical.length > 0) {
            let pick = nonCritical[0];
            for (const candidate of nonCritical.slice(1)) {
              if (keyLess(keys[candidate.i], keys[pick.i],
                          candidate.row.index)) {
                pick = candidate;
              }
            }
            best = pick.i;
          }
        }
        alive[best].alive = false;
        partial.evict_indices.push(alive[best].index);
      }
    }
    const newPriority = priority(params.new_priority);
    const initial = tableLookup(INITIAL, newPriority, 0.5);
    const decayRate = tableLookup(DECAY_RATES, newPriority, 0.1);
    return verdict(partial, {
      initial_activation: encodeFloat(initial),
      decay_rate: encodeFloat(decayRate),
    });
  } catch (error) {
    if (error instanceof Refusal) return refusalVerdict(partial, error);
    throw error;
  }
}

function decayVerdict(params: Obj): Record<string, unknown> {
  const rows = rowsOf(params);
  const partial = newPartial(rows.length);
  try {
    simulateDecay(
      rows,
      num(params.decay_interval_ms),
      num(params.min_activation),
      partial,
    );
    return verdict(partial, { removed_count: partial.removed_indices.length });
  } catch (error) {
    if (error instanceof Refusal) return refusalVerdict(partial, error);
    throw error;
  }
}

function limitSlice(
  ordered: number[],
  rawLimit: unknown,
): number[] {
  const fact = asObj(rawLimit);
  if (fact.kind === "none") return ordered;
  if (fact.kind === "other") {
    if (fact.truthy === true) refuse("type_error");
    return ordered;
  }
  const limit = num(rawLimit);
  if (!limit.other && limit.value === 0) return ordered;
  if (limit.other || !limit.integer ||
      Number.isNaN(limit.value)) {
    refuse("type_error");
  }
  if (limit.value === Infinity) return ordered;
  if (limit.value === -Infinity) return [];
  const count = limit.value;
  if (count >= 0) return ordered.slice(0, count);
  return ordered.slice(0, Math.max(0, ordered.length + count));
}

function activeVerdict(params: Obj): Record<string, unknown> {
  const rows = rowsOf(params);
  const partial = newPartial(rows.length);
  try {
    maybeDecay(rows, params, partial);
    const minActivation = num(params.min_activation);
    const kept: Row[] = [];
    for (const row of rows) {
      if (!row.alive) continue;
      if (compareGreaterEqual(row.activation, minActivation, row.index)) {
        kept.push(row);
      }
    }
    const keys = kept.map((row) => {
      const weight = tableLookup(WEIGHTS, row.priority, 1.0, row.index);
      return weight * need(row.activation, row.index);
    });
    const order = kept.map((row, i) => ({ index: row.index, key: keys[i], i }));
    order.sort((a, b) => {
      if (a.key < b.key) return 1;
      if (a.key > b.key) return -1;
      return a.i - b.i;
    });
    const ordered = limitSlice(order.map((entry) => entry.index), params.limit);
    return verdict(partial, { ordered_indices: ordered });
  } catch (error) {
    if (error instanceof Refusal) return refusalVerdict(partial, error);
    throw error;
  }
}

function filterVerdict(params: Obj): Record<string, unknown> {
  const rows = rowsOf(params);
  const partial = newPartial(rows.length);
  try {
    maybeDecay(rows, params, partial);
    const mode = typeof params.mode === "string" ? params.mode : "";
    const minActivation = num(params.min_activation);
    const kept: number[] = [];
    if (mode === "search") {
      if (params.query_valid !== true) refuse("attribute_error");
      for (const row of rows) {
        if (!row.alive) continue;
        if (compareLess(row.activation, minActivation, row.index)) {
          continue;
        }
        if (row.match === "error") refuse("type_error", row.index);
        if (row.match === "yes") kept.push(row.index);
      }
    } else {
      for (const row of rows) {
        if (!row.alive) continue;
        if (row.match === "error") refuse("type_error", row.index);
        if (row.match !== "yes") continue;
        if (compareGreaterEqual(
            row.activation, minActivation, row.index)) {
          kept.push(row.index);
        }
      }
    }
    return verdict(partial, { kept_indices: kept });
  } catch (error) {
    if (error instanceof Refusal) return refusalVerdict(partial, error);
    throw error;
  }
}

const BOOSTS: Record<string, { delta: number; cap: "min" | "max" }> = {
  refresh: { delta: 0.15, cap: "min" },
  focus: { delta: 0.5, cap: "min" },
  defocus: { delta: -0.3, cap: "max" },
  chunk: { delta: 0.1, cap: "min" },
};

function boosted(kind: string, activation: number): number {
  const boost = BOOSTS[kind];
  const next = activation + boost.delta;
  return boost.cap === "min" ? pyMin(1.0, next) : pyMax(0.0, next);
}

function boostVerdict(params: Obj): Record<string, unknown> {
  const kind = typeof params.kind === "string" ? params.kind : "";
  if (!(kind in BOOSTS)) {
    return fail("unknown_method", `unknown boost kind: ${kind}`);
  }
  try {
    // Order of the deleted Python side effects differs by
    // kind and is applied by the adapter from this verdict:
    // refresh = time, count, activation; focus = activation,
    // time, count; defocus = activation only. A non-numeric
    // access_count refuses at the count step.
    const count = params.access_count === undefined
      ? null
      : num(params.access_count);
    if (kind === "refresh" && count !== null && count.other) {
      return {
        ok: false, reason: "type_error", error_index: null,
        error_step: "count", activation: null,
      };
    }
    const activation = need(num(params.activation));
    const next = boosted(kind, activation);
    if (kind === "focus" && count !== null && count.other) {
      return {
        ok: false, reason: "type_error", error_index: null,
        error_step: "count", activation: encodeFloat(next),
      };
    }
    return { ok: true, activation: encodeFloat(next) };
  } catch (error) {
    if (error instanceof Refusal) {
      return {
        ok: false, reason: error.reason,
        error_index: error.errorIndex,
        error_step: "activation", activation: null,
      };
    }
    throw error;
  }
}

function promoteVerdict(params: Obj): Record<string, unknown> {
  try {
    const oldWeight = tableLookup(WEIGHTS, priority(params.priority), 0);
    const newWeight = tableLookup(WEIGHTS, priority(params.new_priority), 0);
    if (!(newWeight > oldWeight)) {
      return { ok: true, promoted: false, activation: null };
    }
    const activation = need(num(params.activation));
    return {
      ok: true, promoted: true,
      activation: encodeFloat(pyMin(1.0, activation + 0.2)),
    };
  } catch (error) {
    if (error instanceof Refusal) {
      // The deleted Python set the new priority before the
      // activation boost; promoted tells the adapter whether
      // that assignment had already landed. It had iff the
      // refusal came from the activation, which is only
      // reached after both weight lookups succeeded.
      const weightsOk = !priority(params.priority).unhashable &&
        !priority(params.new_priority).unhashable;
      let promoted = false;
      if (weightsOk) {
        promoted = tableLookup(WEIGHTS, priority(params.new_priority), 0) >
          tableLookup(WEIGHTS, priority(params.priority), 0);
      }
      return {
        ok: false, reason: error.reason,
        error_index: error.errorIndex, promoted, activation: null,
      };
    }
    throw error;
  }
}

function chunkVerdict(params: Obj): Record<string, unknown> {
  const raw = Array.isArray(params.rows) ? params.rows : [];
  const activations: (string | null)[] = Array(raw.length).fill(null);
  // Duplicate item ids boost cumulatively in the deleted
  // Python loop; group identifies the same item across
  // positions so each boost starts from the last value.
  const current = new Map<number, number>();
  try {
    raw.forEach((entry, position) => {
      const row = asObj(entry);
      if (row.tags_appendable !== true) {
        refuse("attribute_error", position);
      }
      const group = typeof row.group === "number" ? row.group : position;
      const activation = current.has(group)
        ? current.get(group) as number
        : need(num(row.activation), position);
      const next = boosted("chunk", activation);
      current.set(group, next);
      activations[position] = encodeFloat(next);
    });
    return { ok: true, activations };
  } catch (error) {
    if (error instanceof Refusal) {
      return {
        ok: false, reason: error.reason,
        error_index: error.errorIndex, activations,
      };
    }
    throw error;
  }
}

function maintenanceVerdict(params: Obj): Record<string, unknown> {
  const raw = Array.isArray(params.rows) ? params.rows : [];
  const activations: (string | null)[] =
    Array(raw.length).fill(null);
  const refreshed: number[] = [];
  try {
    raw.forEach((entry, index) => {
      const row = asObj(entry);
      const text = priority(row.priority).text;
      if (text !== "critical" && text !== "high") return;
      const count = num(row.access_count);
      if (count.other) {
        throw Object.assign(new Refusal("type_error", index),
          { step: "count" });
      }
      const activation = need(num(row.activation), index);
      activations[index] = encodeFloat(boosted("refresh", activation));
      refreshed.push(index);
    });
    return { ok: true, refreshed_indices: refreshed, activations };
  } catch (error) {
    if (error instanceof Refusal) {
      return {
        ok: false, reason: error.reason,
        error_index: error.errorIndex,
        error_step: (error as { step?: string }).step ?? "activation",
        refreshed_indices: refreshed, activations,
      };
    }
    throw error;
  }
}

function statsVerdict(params: Obj): Record<string, unknown> {
  const raw = Array.isArray(params.rows) ? params.rows : [];
  try {
    const priorityCounts = new Map<number, { first: number; count: number }>();
    const typeCounts = new Map<number, { first: number; count: number }>();
    let totalActivation = 0.0;
    raw.forEach((entry, index) => {
      const row = asObj(entry);
      if (row.priority_has_value !== true) {
        refuse("attribute_error", index);
      }
      if (row.priority_value_unhashable === true) {
        refuse("type_error", index);
      }
      const pGroup = typeof row.priority_group === "number"
        ? row.priority_group : -1;
      const pEntry = priorityCounts.get(pGroup) ??
        { first: index, count: 0 };
      pEntry.count += 1;
      priorityCounts.set(pGroup, pEntry);
      if (row.type_unhashable === true) refuse("type_error", index);
      const tGroup = typeof row.type_group === "number"
        ? row.type_group : -1;
      const tEntry = typeCounts.get(tGroup) ?? { first: index, count: 0 };
      tEntry.count += 1;
      typeCounts.set(tGroup, tEntry);
      totalActivation += need(num(row.activation), index);
    });
    const count = raw.length;
    const avgActivation = totalActivation / Math.max(1, count);
    const capacity = num(params.capacity);
    const capacityValue = need(capacity);
    const isFull = count >= capacityValue;
    if (capacityValue === 0) refuse("zero_division");
    const utilization = count / capacityValue;
    const pack = (counts: Map<number, { first: number; count: number }>) =>
      [...counts.entries()].map(([group, entry]) => ({
        group, first_index: entry.first, count: entry.count,
      }));
    return {
      ok: true,
      item_count: count,
      is_full: isFull,
      utilization: encodeFloat(roundHalfEven(utilization, 2)),
      avg_activation: encodeFloat(roundHalfEven(avgActivation, 3)),
      priority_counts: pack(priorityCounts),
      type_counts: pack(typeCounts),
    };
  } catch (error) {
    if (error instanceof Refusal) {
      return {
        ok: false, reason: error.reason, error_index: error.errorIndex,
      };
    }
    throw error;
  }
}

function isFullVerdict(params: Obj): Record<string, unknown> {
  try {
    const count = typeof params.count === "number" ? params.count : 0;
    return { ok: true, is_full: count >= need(num(params.capacity)) };
  } catch (error) {
    if (error instanceof Refusal) {
      return {
        ok: false, reason: error.reason, error_index: error.errorIndex,
      };
    }
    throw error;
  }
}

export interface WorkingMemoryRequest {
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

export function dispatchWorkingMemory(
  request: WorkingMemoryRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.working_memory_space_id);
  switch (request.method) {
    case "add":
      return addVerdict(params);
    case "decay":
      return decayVerdict(params);
    case "active":
      return activeVerdict(params);
    case "filter":
      return filterVerdict(params);
    case "boost":
      return boostVerdict(params);
    case "promote":
      return promoteVerdict(params);
    case "chunk":
      return chunkVerdict(params);
    case "maintenance":
      return maintenanceVerdict(params);
    case "stats":
      return statsVerdict(params);
    case "is_full":
      return isFullVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown working memory method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as WorkingMemoryRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchWorkingMemory(request),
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
