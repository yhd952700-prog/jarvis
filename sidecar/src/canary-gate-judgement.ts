// Canary-gate judgement core: the deterministic
// verdict behind the grey-release promotion gate in
// src/common/canary_gate.py -- rollout_pct must be a
// non-bool number in 0..100, then error_rate /
// max_error_rate / samples / min_samples must each
// be a non-bool number >= 0 (validated in that
// legacy order), then insufficient samples holds,
// an error rate above the gate rolls back, and
// everything else promotes; bypasses_release_gate
// is always false, the verdict only advises and
// execution stays with the existing upgrade
// authority. The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python keeps
// the probes (metrics.get calls in legacy order,
// isinstance kind, exact stored numeric value) as
// the
// data plane, passing typed facts only (phase,
// numeric kind/class, exact rational value as
// numerator/denominator decimal strings,
// probe-error source); channel names never cross
// IPC and pass through locally. A core outage
// fails closed: no verdict is fabricated and no
// promotion is advised on a fabricated pass. Cold
// path only: release promotion checks, never a
// render or request loop.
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
// judgement): the rule is JARVIS's own canary
// promotion gate, moved here verbatim, checks in
// legacy order with the first refusal winning.
// Quirks preserved: a NaN rollout refuses (the
// legacy 0 <= nan <= 100 chain is false) while a
// NaN in any of the four decide fields passes the
// >= 0 gate (nan < 0 is false) and then never
// holds or rolls back on its own comparison;
// +inf passes >= 0, -inf refuses; bool is refused
// even though bool is an int subclass; a metrics
// get error beats every decide-field refusal
// because the legacy code performed all four gets
// before validating any of them, while a rollout
// refusal beats the later gets because the legacy
// code validated rollout first; numeric comparison
// is exact rational arithmetic, so a huge int
// samples value compares against a float
// min_samples exactly as Python compared them.
// Probe errors captured by the adapter (get calls,
// isinstance kind, conversion) raise only where
// the legacy code raised them. Narrowing
// registered: the adapter extracts the exact
// stored numeric value (unbound as_integer_ratio)
// and this core compares those exact values, so
// an overridden __int__/__float__/rich-comparison
// on a numeric subclass is not honoured where
// the legacy comparisons would have called it
// (absent such overrides the legacy comparisons
// read the same stored value); refusal messages
// are built
// locally from the check name, not re-read
// through evil properties.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (a canary gate carries
// no Space data); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CanaryGateCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CanaryGateCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CanaryGateCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

type Fact =
  | { kind: "bool" | "other" }
  | { kind: "int" | "float"; cls: "nan" | "inf" | "-inf" }
  | { kind: "int" | "float"; cls: "finite"; num: bigint; den: bigint };

const DECIMAL = /^-?(0|[1-9][0-9]*)$/;

function parseFact(
  params: Record<string, unknown>,
  key: string,
): Fact | null {
  const raw = params[key];
  if (raw === null || raw === undefined) return null;
  const obj = asObj(raw);
  const kind = obj.kind;
  if (kind === "bool" || kind === "other") return { kind };
  if (kind !== "int" && kind !== "float") {
    return fail(
      "bad_facts",
      `canary gate fact ${key} has unknown kind: ${String(kind)}`,
    );
  }
  const cls = obj.cls;
  if (cls === "nan" || cls === "inf" || cls === "-inf") {
    return { kind, cls };
  }
  if (cls !== "finite") {
    return fail(
      "bad_facts",
      `canary gate fact ${key} has unknown class: ${String(cls)}`,
    );
  }
  const num = obj.num;
  const den = obj.den;
  if (
    typeof num !== "string" ||
    typeof den !== "string" ||
    !DECIMAL.test(num) ||
    !DECIMAL.test(den) ||
    BigInt(den) <= 0n
  ) {
    return fail(
      "bad_facts",
      `canary gate fact ${key} is not an exact rational`,
    );
  }
  return { kind, cls, num: BigInt(num), den: BigInt(den) };
}

function isNumeric(fact: Fact): boolean {
  return fact.kind === "int" || fact.kind === "float";
}

// Exact comparison a ? b for numeric facts, Python
// semantics: any comparison with NaN is false, so
// callers test the specific operator they need.
function compare(a: Fact, b: Fact): number | null {
  if (!isNumeric(a) || !isNumeric(b)) return null;
  const fa = a as Exclude<Fact, { kind: "bool" | "other" }>;
  const fb = b as Exclude<Fact, { kind: "bool" | "other" }>;
  if (fa.cls === "nan" || fb.cls === "nan") return null;
  const rank = (f: typeof fa): number =>
    f.cls === "-inf" ? -1 : f.cls === "inf" ? 1 : 0;
  const ra = rank(fa);
  const rb = rank(fb);
  if (ra !== 0 || rb !== 0) {
    if (ra === rb) return 0;
    return ra < rb ? -1 : 1;
  }
  const left = (fa as { num: bigint; den: bigint }).num *
    (fb as { num: bigint; den: bigint }).den;
  const right = (fb as { num: bigint; den: bigint }).num *
    (fa as { num: bigint; den: bigint }).den;
  return left < right ? -1 : left > right ? 1 : 0;
}

const ZERO: Fact = { kind: "int", cls: "finite", num: 0n, den: 1n };
const HUNDRED: Fact = {
  kind: "int",
  cls: "finite",
  num: 100n,
  den: 1n,
};

function errorSource(
  params: Record<string, unknown>,
  key: string,
  allowed: Set<string>,
): string | null {
  const value = params[key];
  if (value === null || value === undefined) return null;
  if (typeof value === "string" && allowed.has(value)) {
    return value;
  }
  return fail(
    "bad_facts",
    `unknown canary gate error source: ${String(value)}`,
  );
}

function rolloutGate(params: Record<string, unknown>): Verdict {
  const source = errorSource(
    params,
    "error_source",
    new Set(["rollout_get", "rollout_probe"]),
  );
  const rollout = parseFact(params, "rollout");
  if (rollout === null) {
    if (source === null) {
      return fail(
        "bad_facts",
        "canary gate rollout facts stop without a probe error",
      );
    }
    return { action: "raise", source };
  }
  if (source !== null) {
    return fail(
      "bad_facts",
      "canary gate probe error with complete rollout facts",
    );
  }
  // Legacy: not isinstance / bool / not 0<=v<=100.
  // NaN fails the chain; +-inf fail the bounds.
  const lo = compare(rollout, ZERO);
  const hi = compare(rollout, HUNDRED);
  if (
    !isNumeric(rollout) ||
    lo === null ||
    hi === null ||
    lo < 0 ||
    hi > 0
  ) {
    return { action: "refuse", check: "rollout_pct" };
  }
  return { action: "ok" };
}

const DECIDE_FIELDS = [
  "error_rate",
  "max_error_rate",
  "samples",
  "min_samples",
] as const;

function decide(params: Record<string, unknown>): Verdict {
  const getSource = errorSource(
    params,
    "get_error_source",
    new Set(DECIDE_FIELDS.map((f) => `${f}_get`)),
  );
  // Legacy performed all four gets before validating
  // any field: a get error beats every refusal.
  if (getSource !== null) {
    return { action: "raise", source: getSource };
  }
  const probeField = errorSource(
    params,
    "probe_error_field",
    new Set(DECIDE_FIELDS),
  );
  const facts = new Map<string, Fact>();
  for (const field of DECIDE_FIELDS) {
    const fact = parseFact(params, field);
    if (fact === null) {
      if (probeField === field) {
        return { action: "raise", source: `${field}_probe` };
      }
      return fail(
        "bad_facts",
        `canary gate fact ${field} missing without a probe error`,
      );
    }
    // Legacy validation order: first refusal wins,
    // later fields are never probed after it. A NaN
    // passes (nan < 0 is false); -inf refuses.
    const cmp = compare(fact, ZERO);
    if (!isNumeric(fact) || (cmp !== null && cmp < 0)) {
      return { action: "refuse", check: field };
    }
    facts.set(field, fact);
  }
  if (probeField !== null) {
    return fail(
      "bad_facts",
      "canary gate probe error with complete decide facts",
    );
  }
  const samplesCmp = compare(
    facts.get("samples") as Fact,
    facts.get("min_samples") as Fact,
  );
  if (samplesCmp !== null && samplesCmp < 0) {
    return {
      action: "decision",
      decision: "hold",
      reason: "insufficient samples",
      bypasses_release_gate: false,
    };
  }
  const errorCmp = compare(
    facts.get("error_rate") as Fact,
    facts.get("max_error_rate") as Fact,
  );
  if (errorCmp !== null && errorCmp > 0) {
    return {
      action: "decision",
      decision: "rollback",
      reason: "error rate above gate",
      bypasses_release_gate: false,
    };
  }
  return {
    action: "decision",
    decision: "promote",
    reason: "gates passed",
    bypasses_release_gate: false,
  };
}

function canaryGate(params: Record<string, unknown>): Verdict {
  switch (params.phase) {
    case "rollout_gate":
      return rolloutGate(params);
    case "decide":
      return decide(params);
    default:
      return fail(
        "bad_facts",
        `unknown canary gate phase: ${String(params.phase)}`,
      );
  }
}

export interface CanaryGateRequest {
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

export function dispatchCanaryGate(
  request: CanaryGateRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.canary_gate_space_id);
  switch (request.method) {
    case "canary_gate_judgement":
      return canaryGate(params);
    default:
      return fail(
        "unknown_method",
        `unknown canary gate method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CanaryGateRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCanaryGate(request),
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
