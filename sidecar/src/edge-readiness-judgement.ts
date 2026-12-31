// Edge readiness judgement core: the deterministic
// verdicts behind src/common/edge_readiness.py --
// target gate (local / cloud_edge needing Hughes
// approval / unknown refused), model weight
// licence allowlist, numeric field validity
// (non-bool int/float, not negative; NaN and
// +Infinity legacy-valid, -Infinity invalid),
// disk headroom, and RAM >= 1.5x weight size with
// CPython float multiplication semantics. The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python keeps the probes staged
// in the legacy order (target equality, licence,
// size/ram/disk gets) and extracts typed facts
// only: probe outcomes, the licence name sha256
// (the name itself never crosses IPC), and exact
// rational numeric facts. Reason text is rendered
// locally. A core outage fails closed: no ready
// verdict is fabricated either way, egress stays
// false. Cold path only: tech cluster readiness
// route, never a request loop.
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
// judgement): the rules are JARVIS's own edge
// readiness contract, moved here verbatim.
// Quirks preserved: cloud_edge short-circuits
// before any model/device probe and always
// requires Hughes approval with egress false;
// unknown target refuses; licence allowlist is
// exact-match (sha256 of the name); missing /
// bool / string / negative numeric fields are
// invalid in size, ram, disk order; NaN size is
// valid and every comparison against it is
// false; disk/RAM checks run only when no
// earlier reason exists; RAM threshold is the
// CPython double size * 1.5 (int size converts
// to double first, huge int overflows); probe
// errors captured by the adapter raise only
// where legacy raised them, in legacy order.
// Numeric subclass overrides are not honoured
// (exact stored value, capacity-budget pattern).
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: the public Python API carries no
// Space, so calls travel under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class EdgeReadinessCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "EdgeReadinessCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new EdgeReadinessCoreError(reason, message, params);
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
    return fail("bad_facts", "edge readiness error_source is not a string");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

// sha256 of each allowed weight licence name; the
// name itself never crosses IPC.
const ALLOWED_LICENSE_SHA256 = new Set([
  "e5dcffe836b6ec8a58e492419b550e65fb8cbdc308503979e5dacb33ac7ea3b7", // MIT
  "2af71558e438db0b73a20beab92dc278a94e1bbe974c00c1a33e3ab62d53a608", // Apache-2.0
  "248dd895a2f89e28813b4c8c0a7d21806a35699102e4f6e32f47784b82730428", // BSD-2-Clause
  "118dbcd2d5c9f9b296a9ede9fcc469c5840f7b98ad2c88461055bf2ceda38037", // BSD-3-Clause
  "7d47300ad7583a7dad5c9f7cbfed040ccd6e960c2a7694cc692b2d831b90d9bc", // CC-BY-4.0
  "6e237c55b0583cb7bba05562316c54b0a105aba04775017e2253237b9a64613c", // CC0-1.0
]);

interface NumericFact {
  kind: string;
  cls: string | null;
  num: bigint | null;
  den: bigint | null;
  value: string | null;
}

function numericFact(raw: unknown, key: string): NumericFact {
  const fact = asObj(raw);
  const kind = fact.kind;
  if (
    kind !== "none" && kind !== "bool" && kind !== "int" &&
    kind !== "float" && kind !== "other"
  ) {
    return fail("bad_facts", `edge readiness fact ${key} kind invalid`);
  }
  const cls = fact.cls === null || fact.cls === undefined
    ? null
    : String(fact.cls);
  let num: bigint | null = null;
  let den: bigint | null = null;
  if (fact.num !== null && fact.num !== undefined) {
    if (typeof fact.num !== "string" || !/^-?\d+$/.test(fact.num)) {
      return fail("bad_facts", `edge readiness fact ${key} num invalid`);
    }
    num = BigInt(fact.num);
  }
  if (fact.den !== null && fact.den !== undefined) {
    if (typeof fact.den !== "string" || !/^\d+$/.test(fact.den)) {
      return fail("bad_facts", `edge readiness fact ${key} den invalid`);
    }
    den = BigInt(fact.den);
    if (den <= 0n) {
      return fail("bad_facts", `edge readiness fact ${key} den invalid`);
    }
  }
  const value = fact.value === null || fact.value === undefined
    ? null
    : String(fact.value);
  return { kind, cls, num, den, value };
}

function isInvalid(fact: NumericFact): boolean {
  if (fact.kind !== "int" && fact.kind !== "float") return true;
  if (fact.cls === "-inf") return true;
  if (fact.cls === "finite" && fact.num !== null && fact.num < 0n) {
    return true;
  }
  return false;
}

// CPython a > b for int/float facts: NaN compares
// false, infinities order, finite values compare
// as exact rationals.
function greaterThan(a: NumericFact, b: NumericFact): boolean {
  if (a.cls === "nan" || b.cls === "nan") return false;
  if (a.cls === "inf") return b.cls !== "inf";
  if (b.cls === "inf") return false;
  if (a.cls === "-inf") return false;
  if (b.cls === "-inf") return true;
  const left = (a.num as bigint) * (b.den as bigint);
  const right = (b.num as bigint) * (a.den as bigint);
  return left > right;
}

// Exact rational of a finite double, for comparing
// an exact int ram against the double threshold.
function doubleRational(x: number): [bigint, bigint] {
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, x);
  const bits = view.getBigUint64(0);
  const sign = (bits >> 63n) === 1n ? -1n : 1n;
  const exp = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  if (exp === 0) {
    return [sign * frac, 1n << 1074n];
  }
  const mantissa = frac | (1n << 52n);
  const shift = exp - 1075;
  if (shift >= 0) return [sign * mantissa * (1n << BigInt(shift)), 1n];
  return [sign * mantissa, 1n << BigInt(-shift)];
}

// CPython ram < size * 1.5. Returns null on the
// int-to-float OverflowError legacy raises.
function ramBelowThreshold(
  size: NumericFact,
  ram: NumericFact,
): boolean | null {
  let sizeDouble: number;
  if (size.cls === "nan") {
    sizeDouble = Number.NaN;
  } else if (size.cls === "inf") {
    sizeDouble = Number.POSITIVE_INFINITY;
  } else if (size.cls === "-inf") {
    sizeDouble = Number.NEGATIVE_INFINITY;
  } else if (size.kind === "int") {
    sizeDouble = Number(size.num as bigint);
    if (!Number.isFinite(sizeDouble)) return null;
  } else {
    sizeDouble = Number(size.value);
  }
  const threshold = sizeDouble * 1.5;
  if (Number.isNaN(threshold)) return false;
  if (ram.cls === "nan") return false;
  if (ram.cls === "inf") return false;
  if (ram.cls === "-inf") return true;
  if (!Number.isFinite(threshold)) {
    // threshold +Infinity: every finite ram is below.
    return threshold > 0;
  }
  if (ram.kind === "float") {
    return Number(ram.value) < threshold;
  }
  const [tNum, tDen] = doubleRational(threshold);
  const left = (ram.num as bigint) * tDen;
  const right = tNum * (ram.den as bigint);
  return left < right;
}

function targetPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  if (params.cloud_eq === true) return { action: "cloud" };
  if (params.cloud_eq === false && params.local_neq === true) {
    return { action: "unknown_target" };
  }
  if (params.cloud_eq === false && params.local_neq === false) {
    return { action: "proceed" };
  }
  return fail("bad_facts", "edge readiness target facts invalid");
}

function assessPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const reasons: string[] = [];
  const digest = params.license_sha256;
  if (typeof digest !== "string" || !/^[0-9a-f]{64}$/.test(digest)) {
    return fail("bad_facts", "edge readiness license digest invalid");
  }
  if (!ALLOWED_LICENSE_SHA256.has(digest)) {
    reasons.push("license_not_allowed");
  }
  const size = numericFact(params.size, "size");
  const ram = numericFact(params.ram, "ram");
  const disk = numericFact(params.disk, "disk");
  if (isInvalid(size)) reasons.push("size_invalid");
  if (isInvalid(ram)) reasons.push("ram_invalid");
  if (isInvalid(disk)) reasons.push("disk_invalid");
  if (reasons.length === 0) {
    if (greaterThan(size, disk)) reasons.push("disk_insufficient");
    const below = ramBelowThreshold(size, ram);
    if (below === null) return raiseVerdict("ram_threshold_overflow");
    if (below) reasons.push("ram_insufficient");
  }
  return { action: "verdict", ready: reasons.length === 0, reasons };
}

function judge(params: Record<string, unknown>): Verdict {
  switch (params.phase) {
    case "target":
      return targetPhase(params);
    case "assess":
      return assessPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown edge readiness phase: ${String(params.phase)}`,
      );
  }
}

export interface EdgeReadinessRequest {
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

export function dispatchEdgeReadiness(
  request: EdgeReadinessRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.edge_readiness_space_id);
  switch (request.method) {
    case "assess_edge_readiness":
      return judge(params);
    default:
      return fail(
        "unknown_method",
        `unknown edge readiness method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as EdgeReadinessRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchEdgeReadiness(request),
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
