// UTF-16 slice core: the UTF-16-safe slicing/truncation
// judgement (trailing high-surrogate avoidance, negative
// indices counted in UTF-16 code units, surrogate pairs
// never split, math.floor limit, exceeds-limit check,
// marker reserve and Python rstrip trim, old weird-type
// error order) as a deterministic unit plan. This core
// stores nothing and reads nothing -- Python keeps the
// text itself and UTF-16 encode/decode as single truth
// and passes typed facts only: per-unit surrogate class,
// per-codepoint unit count and Python-whitespace class,
// index/limit kind and value. The text never crosses
// IPC; unit ranges map back locally.
//
// Upstream provenance: OpenClaw (openclaw/openclaw, MIT,
// commit 66c4daa as registered in
// src/integrations/openclaw/SBOM-openclaw.json)
// packages/normalization-core/src/utf16-slice.ts; root
// LICENSE MIT, no enterprise/ee/AGPL/BSL/SSPL paths.
// See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/integrations/openclaw/utf16_slice.py): the rules
// are the registered port's judgement, moved here
// verbatim so UTF-16 slicing has ONE authority; the
// Python copy is deleted. Quirks preserved: avoid
// returns end+1 when end-1 would not pass start, slice
// pair adjustments can empty the range, clip
// floors then clamps at zero, marker mode returns the
// whole value (marker/reserve unevaluated) when within
// limit, float/other index and limit TypeError order
// reproduced as error codes. Sidecar unavailable fails
// closed in Python: slicing raises instead of
// fabricating a result (the channel caller keeps its
// documented fail-open-to-original behaviour).
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// slicing judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class Utf16SliceCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "Utf16SliceCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new Utf16SliceCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function numArray(value: unknown): number[] {
  return Array.isArray(value)
    ? value.map((v) => (typeof v === "number" ? v : 0))
    : [];
}

// Per-unit classes from the Python fact extractor.
const CLS_OTHER = 0;
const CLS_HIGH = 1;
const CLS_LOW = 2;

interface Num {
  kind: string; // int | float | other | none
  text: string;
  type: string;
}

function asNum(value: unknown): Num {
  const o = asObj(value);
  return {
    kind: typeof o.kind === "string" ? o.kind : "other",
    text: typeof o.text === "string" ? o.text : "",
    type: typeof o.type === "string" ? o.type : "object",
  };
}

function floatOf(n: Num): number {
  if (n.text === "inf") return Infinity;
  if (n.text === "-inf") return -Infinity;
  if (n.text === "nan") return NaN;
  return Number(n.text);
}

// Compare a Num against a bigint: -1 | 0 | 1 | null (NaN).
function cmpBig(n: Num, b: bigint): number | null {
  if (n.kind === "int") {
    let v: bigint;
    try {
      v = BigInt(n.text);
    } catch {
      return null;
    }
    return v < b ? -1 : v > b ? 1 : 0;
  }
  const f = floatOf(n);
  if (Number.isNaN(f)) return null;
  if (f === Infinity) return 1;
  if (f === -Infinity) return -1;
  const bf = Number(b);
  return f < bf ? -1 : f > bf ? 1 : 0;
}

// Compare two Nums (both int/float): -1 | 0 | 1 | null (NaN).
function cmpNum(a: Num, b: Num): number | null {
  if (a.kind === "int" && b.kind === "int") {
    try {
      const x = BigInt(a.text);
      const y = BigInt(b.text);
      return x < y ? -1 : x > y ? 1 : 0;
    } catch {
      return null;
    }
  }
  // int vs float exactly, even past double range.
  const intFloat = (i: Num, fl: Num): number | null => {
    const f = floatOf(fl);
    if (Number.isNaN(f)) return null;
    if (f === Infinity) return -1;
    if (f === -Infinity) return 1;
    const v = BigInt(i.text);
    const t = BigInt(Math.trunc(f));
    if (v !== t) return v < t ? -1 : 1;
    const frac = f - Math.trunc(f);
    return frac > 0 ? -1 : frac < 0 ? 1 : 0;
  };
  if (a.kind === "int" && b.kind === "float") return intFloat(a, b);
  if (a.kind === "float" && b.kind === "int") {
    const r = intFloat(b, a);
    return r === null ? null : -r;
  }
  const x = floatOf(a);
  const y = floatOf(b);
  if (Number.isNaN(x) || Number.isNaN(y)) return null;
  return x < y ? -1 : x > y ? 1 : 0;
}

function isNum(n: Num): boolean {
  return n.kind === "int" || n.kind === "float";
}

interface Facts {
  units: number[];
  cpUnits: number[];
  cpSpace: number[];
  textOk: boolean;
  textType: string;
  textSized: boolean;
  textLen: number;
}

function facts(p: Obj): Facts {
  return {
    units: numArray(p.unit_classes),
    cpUnits: numArray(p.cp_units),
    cpSpace: numArray(p.cp_space),
    textOk: p.text_ok === true,
    textType: typeof p.text_type === "string" ? p.text_type : "object",
    textSized: p.text_sized === true,
    textLen: typeof p.text_len === "number" ? p.text_len : 0,
  };
}

type Plan = Record<string, unknown>;

function err(code: string): Plan {
  return { error: code };
}

function avoidVerdict(f: Facts, p: Obj): Plan {
  if (!f.textOk) return err("text_encode");
  const start = asNum(p.start);
  const end = asNum(p.end);
  const len = BigInt(f.units.length);
  // end <= start (opaque same-type values compare in
  // Python; the adapter supplies that comparison as a
  // typed fact, null when it raises TypeError).
  if (!isNum(end) || !isNum(start)) {
    if (p.avoid_le === true) return { action: "return_end" };
    if (p.avoid_le === false) return err("avoid_ge");
    return err("avoid_compare");
  }
  const c1 = cmpNum(end, start);
  if (c1 !== null && c1 <= 0) return { action: "return_end" };
  // end >= len(units)
  const c2 = cmpBig(end, len);
  if (c2 !== null && c2 >= 0) return { action: "return_end" };
  // units[end - 1] / units[end]: float index raises here.
  if (end.kind !== "int") return err("avoid_index");
  const e = Number(BigInt(end.text));
  // Python negative indexing: units[end - 1] first.
  const lenN = f.units.length;
  if (BigInt(end.text) - 1n < -(2n ** 63n)) return err("avoid_huge");
  const i1 = e - 1 < 0 ? lenN + e - 1 : e - 1;
  if (i1 < 0 || i1 >= lenN) return err("avoid_range");
  const i2 = e < 0 ? lenN + e : e;
  if (f.units[i1] !== CLS_HIGH) return { action: "return_end" };
  if (i2 < 0 || i2 >= lenN) return err("avoid_range");
  if (f.units[i2] !== CLS_LOW) {
    return { action: "return_end" };
  }
  // adjusted = end - 1; adjusted if adjusted > start else end + 1
  const adj: Num = { kind: "int", text: String(BigInt(end.text) - 1n), type: "int" };
  const c3 = cmpNum(adj, start);
  return c3 !== null && c3 > 0
    ? { action: "end_minus_1" }
    : { action: "end_plus_1" };
}

// Resolve a slice bound the Python way. Returns an int
// index, "float" when the bound stays a float inside the
// range (indexing/slicing then raises), or an error code.
function bound(
  n: Num,
  len: number,
  code: string,
): { value: number } | { floatBound: true } | { error: string } {
  if (!isNum(n)) return { error: code };
  const neg = cmpBig(n, 0n);
  if (neg !== null && neg < 0) {
    // max(length + n, 0)
    if (n.kind === "int") {
      const v = BigInt(len) + BigInt(n.text);
      return { value: v < 0n ? 0 : Number(v) };
    }
    const v = len + floatOf(n);
    // max(v, 0): v < 0 yields int 0, v == 0 keeps float 0.0.
    return v < 0 ? { value: 0 } : { floatBound: true };
  }
  // min(n, length); NaN: start < 0 false, min(nan, len) is nan
  // in Python (min returns first when comparison is false...
  // actually min(nan, len): len < nan is False, so nan wins).
  if (n.kind === "float" && Number.isNaN(floatOf(n))) {
    return { floatBound: true };
  }
  const c = cmpBig(n, BigInt(len));
  // min(n, length): float exactly length stays float.
  if (c !== null && c > 0) return { value: len };
  if (c === 0 && n.kind === "int") return { value: len };
  if (n.kind === "int") return { value: Number(BigInt(n.text)) };
  return { floatBound: true };
}

function sliceRange(
  units: number[],
  start: Num,
  end: Num | null,
): Plan {
  const len = units.length;
  const from = bound(start, len, "start_compare");
  if ("error" in from) return err(from.error);
  let to: { value: number } | { floatBound: true } | { error: string };
  if (end === null) {
    to = { value: len };
  } else {
    to = bound(end, len, "end_compare");
    if ("error" in to) return err(to.error);
  }
  // to_index <= from_index, with float bounds comparing
  // as their float values.
  const fromVal = "value" in from ? from.value : floatBoundValue(start, len);
  const toVal =
    "value" in to ? to.value : floatBoundValue(end as Num, len);
  if (toVal <= fromVal) return { action: "range", from: 0, to: 0 };
  let fromI: number;
  let toI: number;
  if ("floatBound" in from) {
    // units[from_index] raises only inside (0, length);
    // outside it the to-bound check runs next, then the
    // slice itself raises.
    if (fromVal > 0 && fromVal < len) return err("slice_index");
    if ("floatBound" in to && toVal > 0 && toVal < len) {
      return err("slice_index");
    }
    return err("slice_slice");
  }
  fromI = from.value;
  if (0 < fromI && fromI < len) {
    if (units[fromI] === CLS_LOW && units[fromI - 1] === CLS_HIGH) {
      fromI += 1;
    }
  }
  if ("floatBound" in to) {
    if (toVal > 0 && toVal < len) return err("slice_index");
    return err("slice_slice");
  }
  toI = to.value;
  if (0 < toI && toI < len) {
    if (units[toI - 1] === CLS_HIGH && units[toI] === CLS_LOW) {
      toI -= 1;
    }
  }
  return { action: "range", from: fromI, to: toI };
}

function floatBoundValue(n: Num, len: number): number {
  const v = floatOf(n);
  if (v < 0) return Math.max(len + v, 0);
  return Math.min(v, len);
}

function sliceVerdict(f: Facts, p: Obj): Plan {
  if (!f.textOk) return err("text_encode");
  const start = asNum(p.start);
  const end = p.end === null || p.end === undefined ? null : asNum(p.end);
  return sliceRange(f.units, start, end);
}

// _exceeds_utf16_limit with an int limit (bigint).
function exceedsInt(f: Facts, limit: bigint): boolean {
  if (BigInt(2 * f.cpUnits.length) <= limit) return false;
  // units in first limit+1 codepoints
  const take = limit + 1n > BigInt(f.cpUnits.length)
    ? f.cpUnits.length
    : Number(limit + 1n);
  let units = 0;
  for (let i = 0; i < take; i++) units += f.cpUnits[i];
  return BigInt(units) > limit;
}

function clipWithLimit(f: Facts, limit: bigint): Plan {
  if (!exceedsInt(f, limit)) return { action: "whole" };
  // slice_utf16_safe(text[:limit+1], 0, limit)
  const take = limit + 1n > BigInt(f.cpUnits.length)
    ? f.cpUnits.length
    : Number(limit + 1n);
  let prefixUnits = 0;
  for (let i = 0; i < take; i++) prefixUnits += f.cpUnits[i];
  const prefix = f.units.slice(0, prefixUnits);
  const plan = sliceRange(
    prefix,
    { kind: "int", text: "0", type: "int" },
    { kind: "int", text: limit.toString(), type: "int" },
  );
  return plan;
}

// math.floor(max_len) then max(0, ...): bigint limit or error.
function floorLimit(n: Num): { limit: bigint } | { error: string } {
  if (n.kind === "int") {
    const v = BigInt(n.text);
    return { limit: v < 0n ? 0n : v };
  }
  if (n.kind === "float") {
    const v = floatOf(n);
    if (Number.isNaN(v)) return { error: "floor_nan" };
    if (!Number.isFinite(v)) return { error: "floor_overflow" };
    const fl = BigInt(Math.floor(v));
    return { limit: fl < 0n ? 0n : fl };
  }
  return { error: "floor_type" };
}

function clipVerdict(f: Facts, p: Obj): Plan {
  const fl = floorLimit(asNum(p.max_len));
  if ("error" in fl) return err(fl.error);
  if (!f.textOk) {
    if (!f.textSized) return err("text_len");
    // _exceeds: 2*len <= limit returns the value itself;
    // otherwise encoding the slice raises AttributeError.
    return BigInt(2 * f.textLen) <= fl.limit
      ? { action: "whole" }
      : err("text_encode");
  }
  return clipWithLimit(f, fl.limit);
}

function markerVerdict(f: Facts, p: Obj): Plan {
  const maxLen = asNum(p.max_len);
  // _exceeds_utf16_limit(value, max_len): len first.
  if (!f.textOk && !f.textSized) return err("text_len");
  if (!isNum(maxLen)) return err("marker_compare");
  const cpLen = f.textOk ? f.cpUnits.length : f.textLen;
  const c = cmpBig(maxLen, BigInt(2 * cpLen));
  // 2*len <= max_len -> not exceeds
  if (c !== null && c >= 0) return { action: "whole" };
  if (maxLen.kind === "float") {
    // text[:max_len + 1] slice with float raises; NaN too
    // (2*len <= nan is False, so it reaches the slice).
    return err("marker_slice");
  }
  if (!f.textOk) return err("text_encode");
  if (!exceedsInt(f, BigInt(maxLen.text))) return { action: "whole" };
  // prefix = clip_utf16_safe(value, max_len - reserve)
  const reserve = asNum(p.reserve);
  if (!isNum(reserve)) return err("reserve_sub");
  let diff: Num;
  if (reserve.kind === "int") {
    diff = {
      kind: "int",
      text: (BigInt(maxLen.text) - BigInt(reserve.text)).toString(),
      type: "int",
    };
  } else {
    diff = {
      kind: "float",
      text: String(Number(BigInt(maxLen.text)) - floatOf(reserve)),
      type: "float",
    };
  }
  const fl = floorLimit(diff);
  if ("error" in fl) return err(fl.error);
  const plan = clipWithLimit(f, fl.limit);
  let to: number;
  const wholePrefix = plan.action === "whole";
  if (wholePrefix) {
    to = f.units.length;
  } else if (plan.action === "range") {
    to = plan.to as number;
  } else {
    return plan;
  }
  let cpTo = f.cpUnits.length;
  if (p.trim_end === true) {
    // prefix.rstrip(): drop trailing Python-space codepoints.
    // Map unit end back to codepoints.
    let cpEnd = 0;
    let acc = 0;
    while (cpEnd < f.cpUnits.length && acc + f.cpUnits[cpEnd] <= to) {
      acc += f.cpUnits[cpEnd];
      cpEnd += 1;
    }
    while (cpEnd > 0 && f.cpSpace[cpEnd - 1] === 1) {
      cpEnd -= 1;
      to -= f.cpUnits[cpEnd];
    }
    cpTo = cpEnd;
  }
  return { action: "marker", from: 0, to, whole_prefix: wholePrefix, cp_to: cpTo };
}

export interface Utf16SliceRequest {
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

export function dispatchUtf16Slice(
  request: Utf16SliceRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.utf16_slice_space_id);
  if (request.method !== "judge") {
    return fail(
      "unknown_method",
      `unknown utf16 slice method: ${String(request.method)}`,
    );
  }
  const f = facts(params);
  switch (params.mode) {
    case "avoid":
      return avoidVerdict(f, params);
    case "slice":
      return sliceVerdict(f, params);
    case "clip":
      return clipVerdict(f, params);
    case "marker":
      return markerVerdict(f, params);
    default:
      return fail(
        "unknown_mode",
        `unknown utf16 slice mode: ${String(params.mode)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as Utf16SliceRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchUtf16Slice(request),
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
