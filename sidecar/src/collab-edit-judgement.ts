// Collab edit judgement core: the deterministic
// verdicts behind src/common/collab_edit.py --
// version-vector shape/entry gates and the
// equal/ahead/behind/concurrent causality
// relation, plus presence space gate, same-Space
// selection (other Spaces counted, never echoed),
// last-seen numeric gate and TTL expiry. The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python keeps the probes staged
// in the legacy order (vector a check, vector b
// check, per-pair greater-than in legacy set
// order, space truthiness, per-peer presence)
// and extracts typed facts only: probe outcomes
// and exact numeric facts. Actor and Space names
// never cross IPC; online actor/last-seen values
// are refilled locally by index. A core outage
// fails closed: no causality or presence verdict
// is fabricated. Cold path only: tech cluster
// collab check route, never a request loop.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no enterprise/
// ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own collab
// contract, moved here verbatim. Quirks
// preserved: bool counts rejected, falsy actor
// rejected, missing actor counts as 0, presence
// other-Space peers counted without identity,
// non-numeric/bool last-seen counts expired,
// NaN last-seen/now/ttl comparisons are false so
// the peer counts expired, expiry is
// now - last <= ttl with CPython int/float
// arithmetic (exact int path, double path with
// int-to-float OverflowError), probe errors
// captured by the adapter raise only where
// legacy raised them, in legacy order. Numeric
// subclass overrides and non-int/float numeric
// types (Decimal/Fraction/complex) for
// now/ttl/last are not honoured (exact stored
// int/float/bool value, capacity-budget pattern).
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: compare travels under the
// global_legacy envelope, presence under its
// Space when non-blank; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CollabEditCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CollabEditCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CollabEditCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(params: Record<string, unknown>): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail("bad_facts", "collab edit error_source is not a string");
  }
  return value;
}

function raiseVerdict(source: string, extra: Verdict = {}): Verdict {
  return { action: "raise", source, ...extra };
}

interface NumericFact {
  kind: string;
  cls: string | null;
  num: bigint | null;
  den: bigint | null;
  value: string | null;
  typeName: string;
}

function numericFact(raw: unknown, key: string): NumericFact {
  const fact = asObj(raw);
  const kind = fact.kind;
  if (
    kind !== "none" && kind !== "bool" && kind !== "int" &&
    kind !== "float" && kind !== "other"
  ) {
    return fail("bad_facts", `collab edit fact ${key} kind invalid`);
  }
  const cls = fact.cls === null || fact.cls === undefined
    ? null
    : String(fact.cls);
  let num: bigint | null = null;
  let den: bigint | null = null;
  if (fact.num !== null && fact.num !== undefined) {
    if (typeof fact.num !== "string" || !/^-?\d+$/.test(fact.num)) {
      return fail("bad_facts", `collab edit fact ${key} num invalid`);
    }
    num = BigInt(fact.num);
  }
  if (fact.den !== null && fact.den !== undefined) {
    if (typeof fact.den !== "string" || !/^\d+$/.test(fact.den)) {
      return fail("bad_facts", `collab edit fact ${key} den invalid`);
    }
    den = BigInt(fact.den);
    if (den <= 0n) {
      return fail("bad_facts", `collab edit fact ${key} den invalid`);
    }
  }
  const value = fact.value === null || fact.value === undefined
    ? null
    : String(fact.value);
  const typeName = typeof fact.type_name === "string" && fact.type_name
    ? fact.type_name
    : String(kind);
  return { kind, cls, num, den, value, typeName };
}

// Exact rational of a finite double.
function doubleRational(x: number): [bigint, bigint] {
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, x);
  const bits = view.getBigUint64(0);
  const sign = (bits >> 63n) === 1n ? -1n : 1n;
  const exp = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  if (exp === 0) return [sign * frac, 1n << 1074n];
  const mantissa = frac | (1n << 52n);
  const shift = exp - 1075;
  if (shift >= 0) return [sign * mantissa * (1n << BigInt(shift)), 1n];
  return [sign * mantissa, 1n << BigInt(-shift)];
}

// CPython a > b for int/float/bool facts; null
// when legacy raises TypeError (other kinds).
function greaterThan(a: NumericFact, b: NumericFact): boolean | null {
  const numeric = (f: NumericFact) =>
    f.kind === "int" || f.kind === "float" || f.kind === "bool";
  if (!numeric(a) || !numeric(b)) return null;
  if (a.cls === "nan" || b.cls === "nan") return false;
  if (a.cls === "inf") return b.cls !== "inf";
  if (b.cls === "inf") return false;
  if (a.cls === "-inf") return false;
  if (b.cls === "-inf") return true;
  const left = (a.num as bigint) * (b.den as bigint);
  const right = (b.num as bigint) * (a.den as bigint);
  return left > right;
}

function checkPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  if (params.is_dict !== true) {
    if (params.is_dict === false) {
      return { action: "error", code: "vector_dict" };
    }
    return fail("bad_facts", "collab edit is_dict fact invalid");
  }
  const entries = params.entries;
  if (!Array.isArray(entries)) {
    return fail("bad_facts", "collab edit entries fact invalid");
  }
  for (const raw of entries) {
    const entry = asObj(raw);
    const bad = entry.actor_truthy !== true ||
      entry.count_kind !== "int" ||
      entry.count_negative !== false;
    if (bad) return { action: "error", code: "vector_entries" };
  }
  return { action: "proceed" };
}

function pairPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const a = numericFact(params.a, "a");
  const b = numericFact(params.b, "b");
  const gt = params.direction === "b"
    ? greaterThan(b, a)
    : params.direction === "a"
    ? greaterThan(a, b)
    : fail("bad_facts", "collab edit pair direction invalid");
  if (gt === null) {
    const left = params.direction === "b" ? b : a;
    const right = params.direction === "b" ? a : b;
    return raiseVerdict("gt_type", {
      left_type: left.typeName,
      right_type: right.typeName,
    });
  }
  return { action: "pair", gt };
}

function relationPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const aGt = params.a_gt === true;
  const bGt = params.b_gt === true;
  const relation = aGt && bGt
    ? "concurrent"
    : aGt
    ? "ahead"
    : bGt
    ? "behind"
    : "equal";
  return { action: "relation", relation };
}

function spacePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  if (params.space_truthy !== true) {
    if (params.space_truthy === false) {
      return { action: "error", code: "space_required" };
    }
    return fail("bad_facts", "collab edit space fact invalid");
  }
  return { action: "proceed" };
}

// CPython (now - last) <= ttl for int/float/bool
// facts. Returns the verdict string, or a raise
// verdict for legacy TypeError/OverflowError.
function expiryVerdict(
  now: NumericFact,
  last: NumericFact,
  ttl: NumericFact,
): Verdict {
  const numeric = (f: NumericFact) =>
    f.kind === "int" || f.kind === "float" || f.kind === "bool";
  if (!numeric(now)) {
    return raiseVerdict("sub_type", {
      left_type: now.typeName,
      right_type: last.typeName,
    });
  }
  const floatPath = now.kind === "float" || last.kind === "float";
  let diffFloat: number | null = null;
  let diffInt: bigint | null = null;
  if (floatPath) {
    const toDouble = (f: NumericFact): number | null => {
      if (f.cls === "nan") return Number.NaN;
      if (f.cls === "inf") return Number.POSITIVE_INFINITY;
      if (f.cls === "-inf") return Number.NEGATIVE_INFINITY;
      if (f.kind === "float") return Number(f.value);
      const converted = Number(f.num as bigint);
      return Number.isFinite(converted) ? converted : null;
    };
    const nowDouble = toDouble(now);
    const lastDouble = toDouble(last);
    if (nowDouble === null || lastDouble === null) {
      return raiseVerdict("sub_overflow");
    }
    diffFloat = nowDouble - lastDouble;
  } else {
    diffInt = (now.num as bigint) - (last.num as bigint);
  }
  if (!numeric(ttl)) {
    return raiseVerdict("le_type", {
      left_type: floatPath ? "float" : "int",
      right_type: ttl.typeName,
    });
  }
  let online: boolean;
  if (diffFloat !== null) {
    if (Number.isNaN(diffFloat) || ttl.cls === "nan") {
      online = false;
    } else if (ttl.cls === "inf") {
      online = true;
    } else if (ttl.cls === "-inf") {
      online = diffFloat === Number.NEGATIVE_INFINITY;
    } else if (ttl.kind === "float") {
      online = diffFloat <= Number(ttl.value);
    } else if (!Number.isFinite(diffFloat)) {
      online = diffFloat < 0;
    } else {
      const [dNum, dDen] = doubleRational(diffFloat);
      online = dNum <= (ttl.num as bigint) * dDen;
    }
  } else {
    const diff = diffInt as bigint;
    if (ttl.cls === "nan") {
      online = false;
    } else if (ttl.cls === "inf") {
      online = true;
    } else if (ttl.cls === "-inf") {
      online = false;
    } else {
      online = diff * (ttl.den as bigint) <= (ttl.num as bigint);
    }
  }
  return { action: "peer", verdict: online ? "online" : "expired" };
}

function peerPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  if (params.match === false) {
    return { action: "peer", verdict: "other" };
  }
  if (params.match !== true) {
    return fail("bad_facts", "collab edit match fact invalid");
  }
  const last = numericFact(params.last, "last");
  if (last.kind !== "int" && last.kind !== "float") {
    return { action: "peer", verdict: "expired" };
  }
  const now = numericFact(params.now, "now");
  const ttl = numericFact(params.ttl, "ttl");
  return expiryVerdict(now, last, ttl);
}

function finalPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const verdicts = params.verdicts;
  if (!Array.isArray(verdicts)) {
    return fail("bad_facts", "collab edit verdicts fact invalid");
  }
  const onlineIndices: number[] = [];
  let expired = 0;
  let other = 0;
  verdicts.forEach((verdict, index) => {
    if (verdict === "online") onlineIndices.push(index);
    else if (verdict === "expired") expired += 1;
    else if (verdict === "other") other += 1;
    else fail("bad_facts", "collab edit verdict fact invalid");
  });
  return {
    action: "final",
    online_indices: onlineIndices,
    expired,
    other_space: other,
  };
}

function judge(method: string, params: Record<string, unknown>): Verdict {
  if (method === "compare_version_vectors") {
    switch (params.phase) {
      case "check":
        return checkPhase(params);
      case "pair":
        return pairPhase(params);
      case "relation":
        return relationPhase(params);
      default:
        return fail(
          "bad_facts",
          `unknown collab edit phase: ${String(params.phase)}`,
        );
    }
  }
  switch (params.phase) {
    case "space":
      return spacePhase(params);
    case "peer":
      return peerPhase(params);
    case "final":
      return finalPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown collab edit phase: ${String(params.phase)}`,
      );
  }
}

export interface CollabEditRequest {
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

export function dispatchCollabEdit(
  request: CollabEditRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.collab_space_id);
  switch (request.method) {
    case "compare_version_vectors":
    case "presence_status":
      return judge(request.method, params);
    default:
      return fail(
        "unknown_method",
        `unknown collab edit method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CollabEditRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCollabEdit(request),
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
