// Model pick core: the auto-pick judgement (a "pinned"
// grade normalises to "hard"; a light turn picks the
// cheapest priced candidate, ties keeping the first, or
// the first candidate when none is priced; a hard turn
// uses the default/reference model with no downgrade; the
// reference fallback is the most expensive priced
// candidate, else the first, else none; estimated savings
// are round((reference - picked) * tokens / 1000, 6) with
// an unknown price reported as unknown, never as zero; an
// empty pool is its own verdict) as deterministic
// verdicts. This core stores nothing and reads nothing --
// Python keeps the user text, the difficulty grading over
// that text (grade_turn keyword judgement), the token
// estimate, candidate discovery, the model config store
// and every model id/name as single truth and passes
// typed facts only: the difficulty enum, the estimated
// token count and per-candidate price facts (present /
// float() conversion error name / float kind+value). User
// text, model ids/names, paths and credentials never
// cross IPC; Python renders the reason/note text with the
// identity it kept.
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
// src/ai/auto_pick.py): the rules are JARVIS's own
// judgement, moved here verbatim so the verdict has ONE
// authority; the Python copy is deleted. Quirks
// preserved: Python min/max scan semantics (a NaN price
// first wins and is never displaced, a later NaN never
// displaces), float() conversion errors propagate only
// when the judgement path actually touches that price
// (light min touches every priced candidate in order,
// savings touches reference before picked, a hard turn
// never touches an unpicked candidate), a missing
// reference price wins the unknown-price note over a
// missing picked price, round-half-even at 6 decimals on
// the exact binary value (Python round), and -0.0 /
// inf / NaN savings survive as number facts. Candidate
// dicts are the typed surface; a non-dict candidate is
// encoded as a get_error fact and judged at the same
// scan point Python's priced-list comprehension hit it.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// model pick is process-global catalogue judgement, so
// calls travel under the global_legacy envelope bucket;
// the signed envelope Space must match the params Space
// (enforced in server.ts), and a payload claiming a
// Space must claim the envelope Space. Sidecar
// unavailable fails closed in Python: the call raises,
// no pick verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ModelPickCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ModelPickCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ModelPickCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

interface PriceFact {
  present: boolean;
  error: string | null;
  kind: string;
  value: number | null;
  getError: boolean;
}

function asPrice(raw: unknown): PriceFact {
  const obj = asObj(raw);
  return {
    present: obj.present === true,
    error: typeof obj.error === "string" ? obj.error : null,
    kind: typeof obj.kind === "string" ? obj.kind : "finite",
    value: typeof obj.value === "number" ? obj.value : null,
    getError: obj.get_error === true,
  };
}

function asPrices(raw: unknown): PriceFact[] {
  return Array.isArray(raw) ? raw.map(asPrice) : [];
}

function priceValue(fact: PriceFact): number {
  if (fact.kind === "nan") return NaN;
  if (fact.kind === "inf") return Infinity;
  if (fact.kind === "-inf") return -Infinity;
  return fact.value ?? 0;
}

interface NumFact {
  kind: string;
  value: number | null;
  neg_zero: boolean;
}

function numFact(value: number): NumFact {
  if (Number.isNaN(value)) return { kind: "nan", value: null, neg_zero: false };
  if (value === Infinity) return { kind: "inf", value: null, neg_zero: false };
  if (value === -Infinity) {
    return { kind: "-inf", value: null, neg_zero: false };
  }
  return {
    kind: "finite",
    value: value === 0 ? 0 : value,
    neg_zero: Object.is(value, -0),
  };
}

// Python round(value, 6): round-half-even on the exact
// binary value. Decompose the double into an exact
// BigInt rational, scale by 1e6, round to integer.
function round6(value: number): number {
  if (!Number.isFinite(value) || value === 0) return value;
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  const bits = view.getBigUint64(0);
  const sign = bits >> 63n === 1n ? -1n : 1n;
  const expBits = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  let mantissa: bigint;
  let exp: number;
  if (expBits === 0) {
    mantissa = frac;
    exp = -1074;
  } else {
    mantissa = frac | (1n << 52n);
    exp = expBits - 1075;
  }
  // scaled = |value| * 1e6 = mantissa * 15625 * 2^(exp+6)
  // (1e6 = 15625 * 64). Round scaled to an integer.
  const numerator = mantissa * 15625n;
  const shift = exp + 6;
  let rounded: bigint;
  if (shift >= 0) {
    rounded = numerator << BigInt(shift);
  } else {
    const drop = BigInt(-shift);
    const kept = numerator >> drop;
    const remainder = numerator - (kept << drop);
    const half = 1n << (drop - 1n);
    rounded =
      remainder > half || (remainder === half && (kept & 1n) === 1n)
        ? kept + 1n
        : kept;
  }
  if (rounded === 0n) return sign === -1n ? -0 : 0;
  return Number(sign * rounded) / 1e6;
}

function referenceVerdict(candidates: PriceFact[]): Obj {
  // Python: priced = [c for c in candidates if price is
  // not None] -- the comprehension touches every
  // candidate's .get before max() touches any float().
  for (const fact of candidates) {
    if (fact.getError) return { reference_index: null, error: "AttributeError" };
  }
  let best = -1;
  let bestValue = 0;
  for (let i = 0; i < candidates.length; i++) {
    const fact = candidates[i];
    if (!fact.present) continue;
    if (fact.error) return { reference_index: null, error: fact.error };
    const value = priceValue(fact);
    if (best === -1 || value > bestValue) {
      best = i;
      bestValue = value;
    }
  }
  if (best !== -1) return { reference_index: best, error: null };
  return {
    reference_index: candidates.length ? 0 : null,
    error: null,
  };
}

function pickVerdict(params: Obj): Obj {
  const rawDifficulty =
    typeof params.difficulty === "string" ? params.difficulty : "";
  const difficulty = rawDifficulty === "pinned" ? "hard" : rawDifficulty;
  const tokens =
    typeof params.estimated_tokens === "number"
      ? params.estimated_tokens
      : 0;
  const candidates = asPrices(params.candidates);
  const base: Obj = {
    difficulty,
    empty: false,
    picked_index: null,
    picked_is_reference: false,
    reference_index: null,
    reason_kind: "empty",
    savings: null,
    price_known: false,
    note_kind: "empty",
    error: null,
    error_stage: null,
  };
  if (candidates.length === 0) {
    return { ...base, empty: true };
  }
  // Reference: an explicit fact, or null meaning Python's
  // discovery returned None and the first candidate is
  // the reference (the old `reference = dict(pool[0])`).
  let reference: PriceFact;
  if (params.reference === null || params.reference === undefined) {
    reference = candidates[0];
    base.reference_index = 0;
  } else {
    reference = asPrice(params.reference);
  }

  let picked: PriceFact;
  if (difficulty === "light") {
    // Priced-list comprehension first (every .get), then
    // min() float() keys in candidate order.
    for (const fact of candidates) {
      if (fact.getError) return { ...base, error: "AttributeError", error_stage: "selection" };
    }
    let best = -1;
    let bestValue = 0;
    for (let i = 0; i < candidates.length; i++) {
      const fact = candidates[i];
      if (!fact.present) continue;
      if (fact.error) return { ...base, error: fact.error, error_stage: "selection" };
      const value = priceValue(fact);
      if (best === -1 || value < bestValue) {
        best = i;
        bestValue = value;
      }
    }
    if (best !== -1) {
      base.picked_index = best;
      base.reason_kind = "light_cheapest";
      picked = candidates[best];
    } else {
      base.picked_index = 0;
      base.reason_kind = "light_unpriced";
      picked = candidates[0];
    }
  } else {
    base.picked_is_reference = true;
    base.reason_kind = "hard_reference";
    picked = reference;
  }

  if (!reference.present || !picked.present) {
    base.note_kind = !reference.present
      ? "missing_reference"
      : "missing_picked";
    return base;
  }
  // Savings-stage conversion errors surface only after
  // Python renders the reason text (the old f-string ran
  // before the savings float() calls), so they carry
  // error_stage "savings" and the adapter raises them
  // after rendering.
  if (reference.error) {
    return { ...base, error: reference.error, error_stage: "savings" };
  }
  if (picked.error) {
    return { ...base, error: picked.error, error_stage: "savings" };
  }
  const savings = round6(
    ((priceValue(reference) - priceValue(picked)) * tokens) / 1000.0,
  );
  base.savings = numFact(savings);
  base.price_known = true;
  base.note_kind = "none";
  return base;
}

export interface ModelPickRequest {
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

export function dispatchModelPick(
  request: ModelPickRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.model_pick_space_id);
  switch (request.method) {
    case "pick":
      return pickVerdict(params);
    case "reference":
      return referenceVerdict(asPrices(params.candidates));
    default:
      return fail(
        "unknown_method",
        `unknown model pick method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ModelPickRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchModelPick(request),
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
