// Context budget judgement core: the deterministic
// verdicts behind src/ai/context_budget.py --
// resolve_context_window env/config/known/default
// source precedence, deterministic_summary key-fact
// and dialogue-point layering with dedupe and
// character budget, trim_history turn grouping,
// budget filling, minimum-turn forced fitting,
// summary merge and shortening, and the
// ContextBudgetExceeded verdict. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing
// -- Python keeps the probes (estimate_tokens
// counting, env reading/parsing, sentence splitting,
// key-fact regex matching, equality/truthiness
// comparisons) staged in the legacy order and
// extracting typed facts only: outcome enums,
// numeric values, comparison/truthiness booleans,
// probe error stages, indices and lengths.
// System/current/history/summary text, provider
// and model text and exception text never cross
// IPC; values and error text are rendered locally.
// A core outage fails closed: no verdict is
// fabricated either way. Production callers:
// ai/jarvis dialogue trimming and
// ai/conversation_store deterministic summary.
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
// judgement): the rules are JARVIS's own context
// budget guard, moved here verbatim. Quirks
// preserved: env window beats config beats known
// family beats conservative default, invalid env
// falls back with a warning; key facts are
// collected before dialogue points and dedupe is
// on the full tagged text; history fills newest
// turn first up to keep_recent_turns, minimum
// turns are force-fitted message by message, and
// an early summary suppresses the summarize
// callback. Narrowing registered: evil coercion,
// equality, hash and truthiness hooks keep Python
// probes locally in legacy order, stopping at the
// first potential refusal; str-subclass hash/eq
// hooks are not reproduced beyond exact-string
// probes, int-subclass arithmetic hooks beyond
// value probes, and the invalid-env warning is
// emitted after probing with identical content.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: legacy calls carry no Space claim
// and travel under global_legacy; a payload claim
// that disagrees with the envelope is refused.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ContextBudgetCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ContextBudgetCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ContextBudgetCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;

const DEFAULT_WINDOW_TOKENS = 8192;
const KNOWN_WINDOWS = [
  128000, 128000, 128000, 200000, 65536, 32768, 32768,
  32768, 32768, 8192, 32768, 8192, 8192,
];

function asObj(value: unknown): Facts {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Facts)
    : {};
}

function invalid(): never {
  return fail("invalid_facts", "context budget facts carry no verdict");
}

function bool(value: unknown): boolean {
  if (typeof value !== "boolean") return invalid();
  return value;
}

function int(value: unknown): number {
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return invalid();
  }
  return value;
}

function num(value: unknown): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return invalid();
  }
  return value;
}

function big(value: unknown): bigint {
  if (typeof value !== "string" || !/^-?\d+$/.test(value)) {
    return invalid();
  }
  return BigInt(value);
}

function arr(value: unknown): unknown[] {
  if (!Array.isArray(value)) return invalid();
  return value;
}

function stopVerdict(params: Facts): Verdict | null {
  if (params.stop === "error") {
    return { action: "raise", source: String(params.error_source) };
  }
  if (params.stop !== null && params.stop !== undefined) {
    return invalid();
  }
  return null;
}

function resolveVerdict(params: Facts): Verdict {
  const envState = params.env_state;
  const warn = envState === "not_integer"
    ? "not_an_integer"
    : envState === "out_of_range" ? "out_of_range" : null;
  if (envState === "ok") {
    return { action: "window", source: "env", window: null, warn };
  }
  if (envState !== "absent" && envState !== "not_integer" &&
      envState !== "out_of_range") {
    return invalid();
  }
  if (bool(params.configured_is_int) &&
      bool(params.configured_positive)) {
    return { action: "window", source: "config", window: null, warn };
  }
  const hits = arr(params.prefix_hits);
  for (let i = 0; i < hits.length; i++) {
    if (bool(hits[i])) {
      if (i >= KNOWN_WINDOWS.length) return invalid();
      return {
        action: "window", source: "known",
        window: KNOWN_WINDOWS[i], warn,
      };
    }
  }
  if (hits.length !== KNOWN_WINDOWS.length) return invalid();
  return {
    action: "window", source: "default",
    window: DEFAULT_WINDOW_TOKENS, warn,
  };
}

function summaryVerdict(params: Facts): Verdict {
  const candidates = arr(params.candidates).map((c) => asObj(c));
  const kind = params.max_chars_kind;
  if (candidates.length === 0) {
    return { action: "summary", parts: [] };
  }
  if (kind !== "int" && kind !== "float") return invalid();
  const maxChars = kind === "int"
    ? Number(big(params.max_chars_value))
    : num(params.max_chars_value);
  const seen = new Set<number>();
  const parts: Verdict[] = [];
  let used = 0;
  let hasParts = false;
  let brokenMsg: number | null = null;
  // Returns false when the legacy _append would break
  // the inner sentence loop.
  const append = (index: number): boolean | "slice" => {
    const cand = candidates[index];
    const eq = int(cand.eq);
    if (seen.has(eq)) return true;
    const remaining = maxChars - used - (hasParts ? 1 : 0);
    if (remaining <= 0) return false;
    if (kind === "float" && !Number.isInteger(remaining)) {
      return "slice";
    }
    const len = int(cand.len);
    const take = Math.min(len, remaining);
    if (take <= 0) return false;
    parts.push({ i: index, take, layer: cand.layer });
    seen.add(eq);
    hasParts = true;
    used += take + 1;
    return used < maxChars;
  };
  for (let i = 0; i < candidates.length; i++) {
    const cand = candidates[i];
    if (cand.layer !== "key") continue;
    const msg = int(cand.msg);
    if (brokenMsg === msg) continue;
    const outcome = append(i);
    if (outcome === "slice") return { action: "raise_slice_type" };
    if (!outcome) brokenMsg = msg;
  }
  for (let i = 0; i < candidates.length; i++) {
    const cand = candidates[i];
    if (cand.layer !== "plain") continue;
    if (seen.has(int(cand.eq))) continue;
    const outcome = append(i);
    if (outcome === "slice") return { action: "raise_slice_type" };
  }
  return { action: "summary", parts };
}

function trimPlanVerdict(params: Facts): Verdict {
  const window = big(params.window);
  const reserve = big(params.reserve);
  const budget = big(params.budget);
  const base = big(params.base);
  const room = big(params.room);
  if (base > budget) {
    return {
      action: "exceeded", window: window.toString(),
      needed: (base + reserve).toString(),
    };
  }
  const items = arr(params.items).map((c) => asObj(c));
  const turns: number[][] = [];
  for (let i = 0; i < items.length; i++) {
    if (!bool(items[i].is_dict)) continue;
    const isUser = items[i].role_is_user;
    if (turns.length === 0 || isUser === true) {
      turns.push([i]);
    } else if (isUser === false) {
      turns[turns.length - 1].push(i);
    } else {
      return invalid();
    }
  }
  const costs = asObj(params.costs);
  const turnCost = (turn: number[]): bigint => {
    let total = 0n;
    for (const i of turn) {
      const cost = costs[String(i)];
      if (cost === undefined || cost === null) return invalid();
      total += BigInt(int(cost));
    }
    return total;
  };
  const keepValues = arr(params.keep_values);
  const selected: number[][] = [];
  let used = 0n;
  let iteration = 0;
  for (let t = turns.length - 1; t >= 0; t--, iteration++) {
    if (iteration >= keepValues.length) return invalid();
    const keep = num(keepValues[iteration]);
    if (selected.length >= keep) break;
    const cost = turnCost(turns[t]);
    if (used + cost > room) break;
    selected.unshift(turns[t]);
    used += cost;
  }
  const requiredRaw = num(params.required_raw);
  const required = Math.min(requiredRaw, turns.length);
  let fitted: number[][] | null = null;
  if (selected.length < required) {
    if (!Number.isInteger(required) || required < 0) {
      return invalid();
    }
    const forced = required === 0 ? [] : turns.slice(-required);
    const fitCosts = asObj(params.fit_costs);
    const keptTurns: number[][] = [];
    let keptTokens = 0n;
    for (const turn of forced) {
      const keptTurn: number[] = [];
      for (const i of turn) {
        const cost = fitCosts[String(i)];
        if (cost === undefined || cost === null) return invalid();
        const value = BigInt(int(cost));
        if (keptTokens + value <= room) {
          keptTurn.push(i);
          keptTokens += value;
        }
      }
      if (keptTurn.length === 0) {
        const minimal = big(params.minimal);
        return {
          action: "exceeded", window: window.toString(),
          needed: (base + minimal + reserve).toString(),
        };
      }
      keptTurns.push(keptTurn);
    }
    fitted = keptTurns;
    used = keptTokens;
  }
  const finalTurns = fitted ?? selected;
  const keptIndices = new Set<number>();
  for (const turn of finalTurns) {
    for (const i of turn) keptIndices.add(i);
  }
  const droppedTurns = turns.filter(
    (turn) => turn.some((i) => !keptIndices.has(i))).length;
  const second = arr(params.second_is_dict);
  const droppedIndices: number[] = [];
  for (let i = 0; i < second.length; i++) {
    if (!keptIndices.has(i) && bool(second[i])) {
      droppedIndices.push(i);
    }
  }
  // Summary mode, consuming early_summary truthiness
  // probes in legacy branch order (the first probe
  // is short-circuited when dropped messages exist).
  const earlySeq = arr(params.early_truthy).map((v) => bool(v));
  const summarizePresent = bool(params.summarize_present);
  const dropped = droppedIndices.length > 0;
  let mode = "none";
  let cursor = 0;
  const nextEarly = (): boolean => {
    if (cursor >= earlySeq.length) return invalid();
    return earlySeq[cursor++];
  };
  if (dropped || nextEarly()) {
    const hasEarly = nextEarly();
    if (dropped && summarizePresent) {
      const callback = !nextEarly();
      mode = hasEarly && callback ? "early_callback"
        : hasEarly ? "early_only"
        : callback ? "callback" : "empty_pieces";
    } else if (dropped) {
      mode = hasEarly ? "early_deterministic" : "deterministic";
    } else {
      mode = hasEarly ? "early_only" : "empty_pieces";
    }
  }
  return {
    action: "plan",
    window: window.toString(),
    reserve: reserve.toString(),
    budget: budget.toString(),
    base: base.toString(),
    room: room.toString(),
    used: used.toString(),
    selected_indices: finalTurns.flat(),
    kept_turns: finalTurns.length,
    dropped_turns: droppedTurns,
    dropped_indices: droppedIndices,
    summary_mode: mode,
  };
}

function trimFinishVerdict(params: Facts): Verdict {
  const allowed = big(params.allowed);
  const summaryTruthy = bool(params.summary_truthy);
  if (allowed <= 0n || !summaryTruthy) {
    return { action: "finish", mode: "empty", take: 0 };
  }
  const estimate = int(params.summary_estimate);
  if (BigInt(estimate) <= allowed) {
    return {
      action: "finish", mode: "full",
      take: int(params.summary_len),
    };
  }
  const probes = new Map<number, number>();
  for (const pair of arr(params.probes)) {
    const entry = arr(pair);
    probes.set(int(entry[0]), int(entry[1]));
  }
  let low = 0;
  let high = int(params.summary_len);
  while (low < high) {
    const mid = Math.floor((low + high + 1) / 2);
    const value = probes.get(mid);
    if (value === undefined) return invalid();
    if (BigInt(value) <= allowed) {
      low = mid;
    } else {
      high = mid - 1;
    }
  }
  return { action: "finish", mode: "cut", take: low };
}

function trimCountsVerdict(params: Facts): Verdict {
  const base = big(params.base);
  const used = big(params.used);
  const block = big(params.summary_block_estimate);
  return {
    action: "counts",
    estimated: (base + used + block).toString(),
    summary_tokens: block.toString(),
  };
}

function gate(method: string, params: Facts): Verdict {
  const stop = stopVerdict(params);
  if (stop) return stop;
  switch (method) {
    case "resolve_context_window":
      return resolveVerdict(params);
    case "deterministic_summary":
      return summaryVerdict(params);
    case "trim_plan":
      return trimPlanVerdict(params);
    case "trim_finish":
      return trimFinishVerdict(params);
    case "trim_counts":
      return trimCountsVerdict(params);
    default:
      return invalid();
  }
}

export interface ContextBudgetRequest {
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

const METHODS = new Set([
  "resolve_context_window", "deterministic_summary",
  "trim_plan", "trim_finish", "trim_counts",
]);

export function dispatchContextBudget(
  request: ContextBudgetRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.context_budget_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail(
      "unknown_method",
      `unknown context budget method: ${String(request.method)}`,
    );
  }
  return gate(request.method, params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ContextBudgetRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchContextBudget(request),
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
