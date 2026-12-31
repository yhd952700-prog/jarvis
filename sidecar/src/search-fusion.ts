// Search fusion core: the hybrid-search reciprocal-rank
// fusion judgement (vector list 1/(k+rank), lexical list
// weight/(k+rank) with weight in (0, 1], rrf_k validation,
// duplicate accumulation, (-score, id) ordering; plain
// multi-list RRF with no k validation), as deterministic
// verdicts. This core stores nothing and reads nothing --
// Python keeps chunk ids as single truth and passes typed
// facts only: identity-encoded chunk codes with sort
// ranks, numeric value facts for rrf_k and lexical
// weights. Chunk ids, document text and credentials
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
// src/common/backend_suggest_a.py
// weighted_reciprocal_rank_fusion and
// src/knowledge/vector_store.py reciprocal_rank_fusion):
// - The rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; both
//   Python copies are deleted. Quirks preserved: weighted
//   mode validates rrf_k first (bool or int(k) < 1 is a
//   ValueError, int() conversion errors keep their Python
//   error class) yet the formula uses the original k (a
//   float k keeps its fraction, a string k that parses
//   as int then fails the formula with TypeError on the
//   first entry, empty lists return empty); lexical
//   weights convert with float() and must lie in (0, 1],
//   validated per entry after the vector list is scored;
//   plain mode validates nothing (k=0 scores 1/rank, a
//   zero denominator is a ZeroDivisionError, NaN k makes
//   every score NaN and ordering falls back to first
//   appearance); duplicate ids accumulate every
//   occurrence; ties break by chunk-id string order
//   (adapter sort rank). Integer k divides as Python
//   float/int does: the denominator converts to a double
//   first (OverflowError past the float range), then
//   IEEE division.
//   Scores return as decimal strings so the exact double
//   (including -0.0) survives.
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a
//   Space must claim the envelope Space. Calls travel
//   under the caller's Space when one is bound, else the
//   global_legacy bucket, which grants nothing. Sidecar
//   unavailable fails closed in Python: the call raises,
//   no fusion ordering is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class SearchFusionCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SearchFusionCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SearchFusionCoreError(reason, message, params);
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
// code propagated.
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

// digits with single underscores strictly between digits,
// 4300-digit conversion limit.
function parsePythonIntExact(raw: string): bigint | null {
  const chars = Array.from(raw);
  let lo = 0;
  let hi = chars.length;
  while (lo < hi && PY_WHITESPACE.has(chars[lo])) lo += 1;
  while (hi > lo && PY_WHITESPACE.has(chars[hi - 1])) hi -= 1;
  if (lo >= hi) return null;
  let sign = 1n;
  if (chars[lo] === "+" || chars[lo] === "-") {
    sign = chars[lo] === "-" ? -1n : 1n;
    lo += 1;
  }
  if (lo >= hi) return null;
  let digits = 0;
  let value = 0n;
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
    digits += 1;
    if (digits > 4300) return null;
    value = value * 10n + BigInt(digit);
    prevDigit = true;
  }
  if (!prevDigit) return null;
  return sign * value;
}

// Python int(value or 0): falsy short-circuits to 0 before
// any conversion; the error name is what the old outer
// except recorded as error:<name>.

type KValue =
  | { type: "bigint"; value: bigint }
  | { type: "float"; value: number }
  | { type: "typeerror" };

function kValue(fact: Fact): KValue {
  if (fact.kind === "bool") {
    return { type: "bigint", value: fact.value === true ? 1n : 0n };
  }
  if (fact.kind === "int" && typeof fact.value === "string") {
    try {
      return { type: "bigint", value: BigInt(fact.value) };
    } catch {
      return { type: "typeerror" };
    }
  }
  if (fact.kind === "float") {
    if (fact.value === "inf") return { type: "float", value: Infinity };
    if (fact.value === "-inf") return { type: "float", value: -Infinity };
    if (fact.value === "nan") return { type: "float", value: NaN };
    if (typeof fact.value === "number") {
      return { type: "float", value: fact.value };
    }
  }
  return { type: "typeerror" };
}

// Python int(rrf_k) for the weighted validation gate:
// the error name, or the integer value toward zero.
function pyIntOfK(fact: Fact): bigint | string {
  if (fact.kind === "int" && typeof fact.value === "string") {
    try {
      return BigInt(fact.value);
    } catch {
      return "ValueError";
    }
  }
  if (fact.kind === "float") {
    if (fact.value === "inf" || fact.value === "-inf") {
      return "OverflowError";
    }
    if (fact.value === "nan") return "ValueError";
    if (typeof fact.value === "number") {
      return BigInt(Math.trunc(fact.value));
    }
    return "ValueError";
  }
  if (fact.kind === "string" && typeof fact.value === "string") {
    return parsePythonIntExact(fact.value) ?? "ValueError";
  }
  if (fact.kind === "bytes" && typeof fact.value === "string") {
    if (/[^\x00-\x7f]/.test(fact.value)) return "ValueError";
    const ascii = fact.value.replace(/[\u0085\u00a0]/g, "\u0000");
    return parsePythonIntExact(ascii) ?? "ValueError";
  }
  return "TypeError";
}

// weight / denom for integer denom: Python float/int
// division converts the integer denominator to a double
// first (correctly rounded, OverflowError past the float
// range even when the quotient would underflow), then
// divides in IEEE double. Number(BigInt) is the same
// correctly rounded conversion; Infinity marks overflow.
function divideByBigInt(
  weight: number,
  denom: bigint,
): number | string {
  const converted = Number(denom);
  if (!Number.isFinite(converted)) return "OverflowError";
  return weight / converted;
}

function scoreText(score: number): string {
  if (score === 0 && 1 / score < 0) return "-0";
  return String(score);
}

function judge(params: Obj): Record<string, unknown> {
  const err = (error: string, message: string) => ({
    error,
    message,
    items: [] as unknown[],
  });
  const weighted = params.mode === "weighted";
  const kFact = asFact(params.rrf_k);
  if (weighted) {
    if (kFact.kind === "bool") {
      return err("ValueError", "rrf_k must be >= 1");
    }
    const intK = pyIntOfK(kFact);
    if (typeof intK === "string") {
      return err(intK, "rrf_k conversion failed");
    }
    if (intK < 1n) return err("ValueError", "rrf_k must be >= 1");
  }
  const k = kValue(kFact);
  const lists = Array.isArray(params.lists) ? params.lists : [];
  const scores = new Map<number, { score: number; rank: number }>();
  for (let li = 0; li < lists.length; li += 1) {
    const list = Array.isArray(lists[li]) ? (lists[li] as unknown[]) : [];
    for (let i = 0; i < list.length; i += 1) {
      const entry = asObj(list[i]);
      if (typeof entry.error === "string" &&
          entry.error_stage === "entry") {
        return err(entry.error, "malformed fusion entry");
      }
      const code = typeof entry.code === "number" ? entry.code : 0;
      const rank = typeof entry.rank === "number" ? entry.rank : code;
      let weight = 1;
      if (weighted && li === 1) {
        const converted = pyFloat(asFact(entry.weight));
        if (typeof converted === "string") {
          return err(converted, "lexical weight conversion failed");
        }
        weight = converted;
        if (!(weight > 0 && weight <= 1)) {
          return err("ValueError", "lexical weight must be in (0, 1]");
        }
        if (typeof entry.error === "string") {
          return err(entry.error, "unhashable chunk id");
        }
      }
      const position = i + 1;
      let term: number;
      if (k.type === "typeerror") {
        return err("TypeError", "rrf_k does not support addition");
      }
      if (k.type === "bigint") {
        const denom = k.value + BigInt(position);
        if (denom === 0n) {
          return err("ZeroDivisionError", "division by zero");
        }
        const divided = divideByBigInt(weight, denom);
        if (typeof divided === "string") {
          return err(divided, "integer division result too large for a float");
        }
        term = divided;
      } else {
        const denom = k.value + position;
        if (denom === 0) {
          return err("ZeroDivisionError", "float division by zero");
        }
        term = weight / denom;
      }
      const prior = scores.get(code);
      if (prior) prior.score += term;
      else scores.set(code, { score: 0 + term, rank });
    }
  }
  const items = [...scores.entries()]
    .sort((a, b) => {
      const sa = a[1].score;
      const sb = b[1].score;
      if (sa !== sb) {
        if (Number.isNaN(sa) || Number.isNaN(sb)) return 0;
        return sb - sa;
      }
      return a[1].rank - b[1].rank || a[0] - b[0];
    })
    .map(([code, value]) => ({ code, score: scoreText(value.score) }));
  return { error: null, message: null, items };
}

export interface SearchFusionRequest {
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

export function dispatchSearchFusion(
  request: SearchFusionRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.search_fusion_space_id);
  switch (request.method) {
    case "judge":
      return judge(params);
    default:
      return fail(
        "unknown_method",
        `unknown search fusion method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SearchFusionRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSearchFusion(request),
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
