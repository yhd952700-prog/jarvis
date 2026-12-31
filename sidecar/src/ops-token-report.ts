// Ops token report judgement core: per-Bot unit-cost buckets,
// weekly token aggregation with waste points, and the fleet
// ranking / downgrade suggestion. Deterministic judgement only:
// this core reads no files and stores nothing -- Python keeps the
// usage rows as single truth and applies the report. Bot and
// model names never cross IPC: Python identity-encodes them to
// integer codes (first-appearance order, plus a sort rank for the
// unit-cost Bot ordering) and day strings to lexicographic ranks,
// so only codes, ranks and numeric facts cross IPC; no name, no
// user content and no credential crosses IPC. Suggestions only:
// nothing here changes any real Bot.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/ai/ops_console.py):
// - The aggregation, thresholds (estimated share > 1/2, >= 3 calls
//   averaging > 20000 tokens, worst >= 3x best tokens-per-output),
//   sort orders and waste/suggestion texts are JARVIS's own
//   judgement, moved here verbatim so ops token reporting has ONE
//   authority; the Python copies are deleted. Rounding keeps
//   Python round-half-even (cost 6 places, tokens-per-output 2).
// - Inputs outside the judged domain fail closed here instead of
//   raising incidental Python TypeError/ValueError or poisoning
//   totals: bool / string / non-finite / beyond-safe-integer token
//   or cost facts are refused (the deleted Python coerced numeric
//   strings, counted bool as 1 and let NaN cost poison a bucket).
//   Missing (none / zero) total_tokens still falls back to
//   tokens_in + tokens_out, and a missing cost still marks the
//   bucket cost-incomplete with cost null, exactly as before --
//   unknown price is never reported as 0.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space. Ops report
//   callers are global judgements with no Space of their own, so
//   calls travel under the global_legacy bucket, which grants
//   nothing. Sidecar unavailable fails closed in Python: the
//   report call raises -- no report is fabricated locally and no
//   Python fallback decision path runs when the core is down.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class OpsTokenReportCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "OpsTokenReportCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new OpsTokenReportCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function roundHalfEven(value: number, places: number): number {
  // Python round() is round-half-even on the exact binary value.
  // Decompose the double exactly (mantissa x 2^exp) and round
  // value x 10^places to an integer with BigInt arithmetic, so
  // near-midpoint values never cross the boundary through
  // floating-point scaling error.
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
  // scaled = sign * mantissa * 5^places * 2^(exp+places)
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

interface Row {
  bot: number;
  botRank: number;
  model: number;
  dayRank: number;
  tokens: number;
  cost: number | null;
  estimated: boolean;
}

function codeOf(value: unknown, name: string): number {
  if (typeof value !== "number" || !Number.isInteger(value) || value < 0) {
    return fail("ops_report_invalid", `${name} must be a non-negative code`);
  }
  return value;
}

// Numeric fact -> Python int() truncation of a finite number.
// none / zero is the deleted Python `or` fallback trigger.
function tokenFact(value: unknown, name: string): number | null {
  const fact = asObj(value);
  if (fact.t === "none") return null;
  if (fact.t === "number" && typeof fact.v === "number" &&
      Number.isFinite(fact.v)) {
    if (fact.v === 0) return null;
    return Math.trunc(fact.v);
  }
  return fail(
    "ops_report_invalid",
    `${name} must be a finite number or missing`,
  );
}

function costFact(value: unknown): number | null {
  const fact = asObj(value);
  if (fact.t === "none") return null;
  if (fact.t === "number" && typeof fact.v === "number" &&
      Number.isFinite(fact.v)) {
    return fact.v;
  }
  return fail(
    "ops_report_invalid",
    "cost must be a finite number or missing",
  );
}

function rowsOf(params: Obj): Row[] {
  if (!Array.isArray(params.rows)) {
    return fail("ops_report_invalid", "rows must be a list");
  }
  return params.rows.map((raw) => {
    const row = asObj(raw);
    const total = tokenFact(row.total_tokens, "total_tokens");
    const tokensIn = tokenFact(row.tokens_in, "tokens_in") ?? 0;
    const tokensOut = tokenFact(row.tokens_out, "tokens_out") ?? 0;
    return {
      bot: codeOf(row.bot, "bot"),
      botRank: codeOf(row.bot_rank, "bot_rank"),
      model: codeOf(row.model, "model"),
      dayRank: codeOf(row.day_rank, "day_rank"),
      tokens: total ?? tokensIn + tokensOut,
      cost: costFact(row.cost),
      estimated: row.estimated === true,
    };
  });
}

interface UnitItem {
  bot: number;
  bot_rank: number;
  outputs: number;
  total_tokens: number;
  cost: number | null;
  cost_complete: boolean;
  tokens_per_output: number;
  cost_per_output: number | null;
}

function unitItems(rows: Row[]): UnitItem[] {
  const buckets = new Map<number, {
    botRank: number; outputs: number; tokens: number;
    cost: number; complete: boolean;
  }>();
  for (const row of rows) {
    let bucket = buckets.get(row.bot);
    if (!bucket) {
      bucket = {
        botRank: row.botRank, outputs: 0, tokens: 0,
        cost: 0, complete: true,
      };
      buckets.set(row.bot, bucket);
    }
    bucket.outputs += 1;
    bucket.tokens += row.tokens;
    if (row.cost === null) bucket.complete = false;
    else bucket.cost += row.cost;
  }
  const items: UnitItem[] = [];
  for (const [bot, bucket] of buckets) {
    const outputs = bucket.outputs || 1;
    items.push({
      bot,
      bot_rank: bucket.botRank,
      outputs: bucket.outputs,
      total_tokens: bucket.tokens,
      cost: bucket.complete ? roundHalfEven(bucket.cost, 6) : null,
      cost_complete: bucket.complete,
      tokens_per_output: roundHalfEven(bucket.tokens / outputs, 2),
      cost_per_output: bucket.complete
        ? roundHalfEven(bucket.cost / outputs, 6)
        : null,
    });
  }
  items.sort((a, b) => a.bot_rank - b.bot_rank);
  return items;
}

function unitCost(params: Obj): Record<string, unknown> {
  const items = unitItems(rowsOf(params));
  return { items, count: items.length };
}

function weekly(params: Obj): Record<string, unknown> {
  const startRank = codeOf(params.start_rank, "start_rank");
  const endRank = codeOf(params.end_rank, "end_rank");
  const rows = rowsOf(params).filter(
    (row) => startRank <= row.dayRank && row.dayRank <= endRank,
  );
  const byModel = new Map<number, { calls: number; tokens: number }>();
  const byBot = new Map<number, { calls: number; tokens: number }>();
  let estimated = 0;
  for (const row of rows) {
    for (const [buckets, key] of [[byModel, row.model], [byBot, row.bot]] as const) {
      let bucket = buckets.get(key);
      if (!bucket) {
        bucket = { calls: 0, tokens: 0 };
        buckets.set(key, bucket);
      }
      bucket.calls += 1;
      bucket.tokens += row.tokens;
    }
    if (row.estimated) estimated += 1;
  }
  const waste: Record<string, unknown>[] = [];
  if (rows.length > 0 && estimated / Math.max(1, rows.length) > 0.5) {
    waste.push({
      point: "estimated_usage_share_high",
      detail: "Over half of this week's usage rows are estimates, not provider-reported usage.",
      correction: "Prefer providers that return real usage so unit costs stay trustworthy.",
    });
  }
  for (const [bot, bucket] of byBot) {
    if (bucket.calls >= 3 && bucket.tokens / bucket.calls > 20000) {
      waste.push({
        point: "high_tokens_per_call",
        bot,
        detail: "This Bot averages very large calls.",
        correction: "Send summaries plus on-demand retrieval instead of full context (see docs/ops-context-discipline.md).",
      });
    }
  }
  const bucketList = (buckets: Map<number, { calls: number; tokens: number }>) =>
    [...buckets.entries()]
      .map(([code, bucket]) => ({
        code, calls: bucket.calls, total_tokens: bucket.tokens,
      }))
      .sort((a, b) => b.total_tokens - a.total_tokens);
  const modelList = bucketList(byModel);
  return {
    total_tokens: modelList.reduce((sum, b) => sum + b.total_tokens, 0),
    by_model: modelList,
    by_bot: bucketList(byBot),
    unit_cost: unitItems(rows),
    waste_points: waste,
  };
}

function ranking(params: Obj): Record<string, unknown> {
  const ranked = unitItems(rowsOf(params))
    .slice()
    .sort((a, b) => a.tokens_per_output - b.tokens_per_output);
  const suggestions: Record<string, unknown>[] = [];
  if (ranked.length >= 2) {
    const worst = ranked[ranked.length - 1];
    const best = ranked[0];
    if (best.tokens_per_output > 0 &&
        worst.tokens_per_output >= 3 * best.tokens_per_output) {
      suggestions.push({
        bot: worst.bot,
        suggestion: "review_for_downgrade_or_retire",
        reason: "Highest tokens per output in the fleet, at least 3x the most efficient Bot.",
        automatic_action_taken: false,
      });
    }
  }
  return { ranking: ranked, suggestions, automatic_action_taken: false };
}

export interface OpsTokenReportRequest {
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

export function dispatchOpsTokenReport(
  request: OpsTokenReportRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.ops_space_id);
  switch (request.method) {
    case "unit_cost":
      return unitCost(params);
    case "weekly":
      return weekly(params);
    case "ranking":
      return ranking(params);
    default:
      return fail(
        "unknown_method",
        `unknown ops token report method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OpsTokenReportRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOpsTokenReport(request),
      }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
