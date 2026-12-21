// Gateway knowledge-injection gate judgement core: given the
// retrieval verdict facts, the legacy union signals, the hit score
// facts and the raw operator threshold environment values, judge
// whether knowledge fragments may be injected (authoritative
// no_relevant / inconsistent / score anomaly / legacy no_relevant /
// low_score / ambiguous / inject with the qualified indices).
// Deterministic judgement only: this core reads no environment,
// searches nothing and assembles no prompt -- Python keeps service
// search, Space scoping, env reading, text assembly, citation
// sources, logging and rendering as single truth and applies the
// verdict. Only typed facts cross IPC: status/reason enum code
// points, score facts (kind tag + numeric value or code points),
// marker truthiness booleans, env code points and indices -- never
// the query, fragment text, a document id, user text or a
// credential.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/gateway/knowledge_context.py):
// the authoritative-verdict normalization (status ok/no_relevant
// only, reason three-choice with below_threshold fallback), the
// legacy union signals, the score-anomaly veto, the gateway score
// gate (top/runner-up/min-score/min-margin, qualified filtering),
// the env threshold defaults (0.25/0.02) with Python float()
// parsing and fallback, and the zero-threshold escape judgement
// are JARVIS's own judgement, moved here verbatim so the gate has
// ONE authority; the Python copy is deleted. Quirks preserved:
// float() conversion order (a huge-int score overflows only when
// the scan reaches it; legacy signals and authoritative
// no_relevant short-circuit first), Python sort(reverse=True)
// ordering with nan scores (CPython timsort semantics), and
// truthiness-based score coercion in the legacy gate.
// Space guard layer + JSON dispatch are the JARVIS seam: gate
// judgement is process-global judgement over already-read facts,
// so calls travel under the global_legacy envelope bucket; the
// signed envelope Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim the
// envelope Space. Sidecar unavailable fails closed in Python: no
// injection verdict is fabricated and nothing is injected.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

const DEFAULT_MIN_SCORE = 0.25;
const DEFAULT_MIN_MARGIN = 0.02;
const ABSTAIN_REASONS = new Set([
  "empty_corpus",
  "below_threshold",
  "ambiguous",
]);
const NEGATIVE_STATUS = new Set([
  "no_relevant",
  "no_relevant_content",
  "no_match",
  "not_found",
  "not_relevant",
]);
const NEGATIVE_REASON_TOKENS = [
  "no_relevant",
  "no_related",
  "not_relevant",
  "no_match",
];

export class KnowledgeGateCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "KnowledgeGateCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(reason: string, message: string): never {
  throw new KnowledgeGateCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asArray(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

// CPython str.strip() whitespace set (str.isspace code points).
const PYTHON_WHITESPACE = new Set([
  0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x1c, 0x1d, 0x1e, 0x1f, 0x20, 0x85,
  0xa0, 0x1680, 0x2000, 0x2001, 0x2002, 0x2003, 0x2004, 0x2005,
  0x2006, 0x2007, 0x2008, 0x2009, 0x200a, 0x2028, 0x2029, 0x202f,
  0x205f, 0x3000,
]);

function codepointsOf(value: unknown): number[] {
  if (!Array.isArray(value)) return [];
  return value.filter(
    (item): item is number =>
      typeof item === "number" && Number.isInteger(item) &&
      item >= 0 && item <= 0x10ffff,
  );
}

function stripCodepoints(cps: number[]): number[] {
  let start = 0;
  let end = cps.length;
  while (start < end && PYTHON_WHITESPACE.has(cps[start])) start++;
  while (end > start && PYTHON_WHITESPACE.has(cps[end - 1])) end--;
  return cps.slice(start, end);
}

// Python str.strip().lower() over a code-point fact.
function stripLowerFact(fact: unknown): string {
  const obj = asObj(fact);
  if (obj.kind !== "str") return "";
  const cps = stripCodepoints(codepointsOf(obj.codepoints));
  return String.fromCodePoint(...cps).toLowerCase();
}

// Unicode Nd digit block starts (digit value = cp - start, 0..9).
const ND_STARTS = [
  0x30, 0x660, 0x6f0, 0x7c0, 0x966, 0x9e6, 0xa66, 0xae6, 0xb66,
  0xbe6, 0xc66, 0xce6, 0xd66, 0xde6, 0xe50, 0xed0, 0xf20, 0x1040,
  0x1090, 0x17e0, 0x1810, 0x1946, 0x19d0, 0x1a80, 0x1a90, 0x1b50,
  0x1bb0, 0x1c40, 0x1c50, 0xa620, 0xa8d0, 0xa900, 0xa9d0, 0xa9f0,
  0xaa50, 0xabf0, 0xff10, 0x104a0, 0x10d30, 0x11066, 0x110f0,
  0x11136, 0x111d0, 0x112f0, 0x11450, 0x114d0, 0x11650, 0x116c0,
  0x11730, 0x118e0, 0x11950, 0x11c50, 0x11d50, 0x11da0, 0x11f50,
  0x16a60, 0x16ac0, 0x16b50, 0x1d7ce, 0x1d7d8, 0x1d7e2, 0x1d7ec,
  0x1d7f6, 0x1e140, 0x1e2f0, 0x1e4f0, 0x1e950, 0x1fbf0,
];

function ndDigit(cp: number): number {
  let lo = 0;
  let hi = ND_STARTS.length - 1;
  let found = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (ND_STARTS[mid] <= cp) {
      found = mid;
      lo = mid + 1;
    } else {
      hi = mid - 1;
    }
  }
  if (found < 0) return -1;
  const digit = cp - ND_STARTS[found];
  return digit <= 9 ? digit : -1;
}

// Python float(text) over code points; null is the ValueError case.
// Surrounding Python whitespace, sign, inf/infinity/nan spellings
// (ASCII case-insensitive), Nd digits, digit-group underscores
// between digits only, decimal point and exponent.
export function pyFloatCodepoints(raw: unknown): number | null {
  const cps = stripCodepoints(codepointsOf(raw));
  if (cps.length === 0) return null;
  let index = 0;
  let sign = 1;
  if (cps[index] === 0x2b || cps[index] === 0x2d) {
    sign = cps[index] === 0x2d ? -1 : 1;
    index++;
  }
  const rest = cps.slice(index);
  const ascii = rest
    .map((cp) => (cp < 128 ? String.fromCharCode(cp).toLowerCase() : ""))
    .join("");
  if (rest.every((cp) => cp < 128)) {
    if (ascii === "inf" || ascii === "infinity") return sign * Infinity;
    if (ascii === "nan") return NaN;
  }
  // digitpart: digit (["_"] digit)*
  const digitpart = (): string | null => {
    let out = "";
    let previousDigit = false;
    while (index < cps.length) {
      const cp = cps[index];
      const digit = ndDigit(cp);
      if (digit >= 0) {
        out += String(digit);
        previousDigit = true;
        index++;
      } else if (cp === 0x5f && previousDigit &&
          index + 1 < cps.length && ndDigit(cps[index + 1]) >= 0) {
        previousDigit = false;
        index++;
      } else {
        break;
      }
    }
    return out ? out : null;
  };
  let text = sign < 0 ? "-" : "";
  const intPart = digitpart();
  let fracPart: string | null = null;
  let sawDot = false;
  if (index < cps.length && cps[index] === 0x2e) {
    sawDot = true;
    index++;
    fracPart = digitpart();
  }
  if (intPart === null && fracPart === null) return null;
  text += intPart ?? "0";
  if (sawDot) text += "." + (fracPart ?? "0");
  if (index < cps.length && (cps[index] === 0x65 || cps[index] === 0x45)) {
    index++;
    let expSign = "";
    if (index < cps.length && (cps[index] === 0x2b || cps[index] === 0x2d)) {
      expSign = cps[index] === 0x2d ? "-" : "+";
      index++;
    }
    const expPart = digitpart();
    if (expPart === null) return null;
    text += "e" + expSign + expPart;
  }
  if (index !== cps.length) return null;
  return Number(text);
}

interface EnvThreshold {
  value: number;
  invalid: boolean;
}

function envThreshold(raw: unknown, fallback: number): EnvThreshold {
  if (raw === null || raw === undefined) {
    return { value: fallback, invalid: false };
  }
  const cps = stripCodepoints(codepointsOf(raw));
  if (cps.length === 0) return { value: fallback, invalid: false };
  const value = pyFloatCodepoints(raw);
  if (value === null) return { value: fallback, invalid: true };
  return { value, invalid: false };
}

function floatFact(value: number): unknown {
  if (Number.isNaN(value)) return { special: "nan" };
  if (value === Infinity) return { special: "inf" };
  if (value === -Infinity) return { special: "-inf" };
  if (Object.is(value, -0)) return { special: "-0" };
  return value;
}

function thresholds(params: Obj): {
  minScore: EnvThreshold;
  minMargin: EnvThreshold;
} {
  return {
    minScore: envThreshold(params.min_score_env, DEFAULT_MIN_SCORE),
    minMargin: envThreshold(params.min_margin_env, DEFAULT_MIN_MARGIN),
  };
}

export function judgeConfig(params: Obj): Obj {
  const { minScore, minMargin } = thresholds(params);
  return {
    min_score: floatFact(minScore.value),
    min_margin: floatFact(minMargin.value),
    zero_threshold: minScore.value <= 0.0,
    env_invalid: [minScore.invalid, minMargin.invalid],
  };
}

// float(fact) conversion outcome. overflow is the OverflowError a
// huge int raises in Python (abs >= 2^1024 - 2^970 rounds to inf).
const INT_FLOAT_OVERFLOW = (1n << 1024n) - (1n << 970n);

interface FloatOutcome {
  ok: boolean;
  value: number;
  overflow: boolean;
}

function floatOfFact(fact: unknown): FloatOutcome {
  const obj = asObj(fact);
  switch (obj.kind) {
    case "bool":
      return { ok: true, value: obj.value === true ? 1 : 0, overflow: false };
    case "int": {
      let big: bigint;
      try {
        big = BigInt(String(obj.value ?? "0"));
      } catch {
        return { ok: false, value: 0, overflow: false };
      }
      const magnitude = big < 0n ? -big : big;
      if (magnitude >= INT_FLOAT_OVERFLOW) {
        return { ok: false, value: 0, overflow: true };
      }
      return { ok: true, value: Number(big), overflow: false };
    }
    case "float": {
      const raw = obj.value;
      if (typeof raw === "number") {
        return { ok: true, value: raw, overflow: false };
      }
      const special = asObj(raw).special;
      const value = special === "nan"
        ? NaN
        : special === "inf"
          ? Infinity
          : special === "-inf"
            ? -Infinity
            : special === "-0"
              ? -0
              : 0;
      return { ok: true, value, overflow: false };
    }
    case "str": {
      const value = pyFloatCodepoints(obj.codepoints);
      return value === null
        ? { ok: false, value: 0, overflow: false }
        : { ok: true, value, overflow: false };
    }
    default:
      return { ok: false, value: 0, overflow: false };
  }
}

// CPython list.sort(reverse=True) for floats, nan included:
// reverse, stable timsort ascending with < comparisons, reverse.
const MIN_GALLOP = 7;

function gallopLeft(
  key: number,
  a: number[],
  base: number,
  len: number,
  hint: number,
): number {
  let lastOfs = 0;
  let ofs = 1;
  if (key < a[base + hint]) {
    const maxOfs = hint + 1;
    while (ofs < maxOfs && key < a[base + hint - ofs]) {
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
    while (ofs < maxOfs && !(key < a[base + hint + ofs])) {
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
    if (key < a[base + mid]) ofs = mid;
    else lastOfs = mid + 1;
  }
  return ofs;
}

function gallopRight(
  key: number,
  a: number[],
  base: number,
  len: number,
  hint: number,
): number {
  let lastOfs = 0;
  let ofs = 1;
  if (a[base + hint] < key) {
    const maxOfs = len - hint;
    while (ofs < maxOfs && a[base + hint + ofs] < key) {
      lastOfs = ofs;
      ofs = (ofs << 1) + 1;
      if (ofs <= 0) ofs = maxOfs;
    }
    if (ofs > maxOfs) ofs = maxOfs;
    lastOfs += hint;
    ofs += hint;
  } else {
    const maxOfs = hint + 1;
    while (ofs < maxOfs && !(a[base + hint - ofs] < key)) {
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
    if (a[base + mid] < key) lastOfs = mid + 1;
    else ofs = mid;
  }
  return ofs;
}

interface SortState {
  a: number[];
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
      if (a[c2] < tmp[c1]) {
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
      if (tmp[c2] < a[c1]) {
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

export function pythonSortedReverse(input: number[]): number[] {
  const a = [...input].reverse();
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
    } else if (a[lo + 1] < a[lo]) {
      let end = lo + 2;
      while (end < n && a[end] < a[end - 1]) end++;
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
      while (end < n && !(a[end] < a[end - 1])) end++;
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
          if (pivot < a[mid]) right = mid;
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
  return a.reverse();
}

function legacySaysNoRelevant(containers: unknown[]): boolean {
  for (const raw of containers) {
    const container = asObj(raw);
    if (asArray(container.negative_flags).some((flag) => flag === true)) {
      return true;
    }
    if (asArray(container.has_false).some((flag) => flag === true)) {
      return true;
    }
    if (NEGATIVE_STATUS.has(stripLowerFact(container.status))) return true;
    const reason = stripLowerFact(container.reason);
    if (NEGATIVE_REASON_TOKENS.some((token) => reason.includes(token))) {
      return true;
    }
  }
  return false;
}

export function judgeGate(params: Obj): Obj {
  const { minScore, minMargin } = thresholds(params);
  const hits = asArray(params.hits);
  const base: Obj = {
    candidates: hits.length,
    min_score: floatFact(minScore.value),
    min_margin: floatFact(minMargin.value),
    env_invalid: [minScore.invalid, minMargin.invalid],
    qualified_indices: [],
    top_score: null,
    runner_up_score: null,
    verdict_status: null,
    verdict_reason: null,
    reason: null,
  };
  const retrieval = params.retrieval === null ||
      params.retrieval === undefined
    ? null
    : asObj(params.retrieval);
  const status = retrieval === null ? "" : stripLowerFact(retrieval.status);
  if (retrieval !== null && (status === "ok" || status === "no_relevant")) {
    let reason: string | null = null;
    if (status === "no_relevant") {
      const rawReason = asObj(retrieval.reason);
      const normalized = rawReason.kind === "none"
        ? null
        : stripLowerFact(retrieval.reason);
      reason = normalized !== null && ABSTAIN_REASONS.has(normalized)
        ? normalized
        : "below_threshold";
    }
    const verdict: Obj = {
      ...base,
      gate: "knowledge",
      verdict_status: status,
      verdict_reason: reason,
      top_score: retrieval.top_score ?? null,
      runner_up_score: retrieval.runner_up_score ?? null,
    };
    if (status === "no_relevant") {
      return { ...verdict, outcome: "authoritative_no_relevant", reason };
    }
    if (hits.length === 0) {
      return { ...verdict, outcome: "inconsistent" };
    }
    for (const hit of hits) {
      const outcome = floatOfFact(hit);
      if (outcome.overflow) {
        fail("score_overflow", "int too large to convert to float");
      }
      if (!outcome.ok || !Number.isFinite(outcome.value) ||
          outcome.value < 0) {
        return { ...verdict, outcome: "score_anomaly" };
      }
    }
    return {
      ...verdict,
      outcome: "inject",
      qualified_indices: hits.map((_, index) => index),
    };
  }

  const legacy: Obj = { ...base, gate: "gateway" };
  if (legacySaysNoRelevant(asArray(params.containers)) ||
      hits.length === 0) {
    return { ...legacy, outcome: "legacy_no_relevant" };
  }
  const scored: number[] = [];
  for (const hit of hits) {
    const fact = asObj(hit);
    if (fact.truthy !== true) {
      scored.push(0.0);
      continue;
    }
    const outcome = floatOfFact(hit);
    if (outcome.overflow) {
      fail("score_overflow", "int too large to convert to float");
    }
    scored.push(outcome.ok ? outcome.value : 0.0);
  }
  const ordered = pythonSortedReverse(scored);
  const top = ordered[0];
  const runnerUp = ordered.length > 1 ? ordered[1] : null;
  const diagnostics: Obj = {
    ...legacy,
    top_score: floatFact(top),
    runner_up_score: runnerUp === null ? null : floatFact(runnerUp),
  };
  if (top < minScore.value) {
    return { ...diagnostics, outcome: "low_score" };
  }
  if (runnerUp !== null && top - runnerUp < minMargin.value) {
    return { ...diagnostics, outcome: "ambiguous" };
  }
  const qualified = scored
    .map((score, index) => (score >= minScore.value ? index : -1))
    .filter((index) => index >= 0);
  if (qualified.length === 0) {
    return { ...diagnostics, outcome: "low_score" };
  }
  return { ...diagnostics, outcome: "inject", qualified_indices: qualified };
}

export interface KnowledgeGateRequest {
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

export function dispatchKnowledgeGate(
  request: KnowledgeGateRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.knowledge_gate_space_id);
  switch (request.method) {
    case "config":
      return judgeConfig(params);
    case "gate":
      return judgeGate(params);
    default:
      return fail(
        "unknown_method",
        `unknown knowledge gate method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as KnowledgeGateRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchKnowledgeGate(request) }),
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
