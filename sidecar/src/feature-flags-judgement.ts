// Feature flag judgement core: the deterministic
// verdicts behind src/common/feature_flags.py --
// define key/percentage gates, undefined-flag,
// missing-context, allowlist, Space-scope,
// full-rollout, space-scope/default-off selection
// and the deterministic percentage-bucket verdict.
// The former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and reads
// nothing -- Python keeps the registry and probes
// staged in the old order, extracting typed facts
// only: truthiness/membership booleans, the exact
// stored percentage value and the SHA-256 bucket
// prefix number. Flag keys, Space text (beyond the
// envelope), subject text, allowlist/Space-scope
// contents and exception text never cross IPC and
// are refilled locally. Registry storage, set
// construction and SHA-256 hashing stay Python
// probe/executor work. approval_required is a
// returned boolean fact echoed here and refilled
// exactly locally; it decides nothing and the
// approval authority is untouched -- a flag still
// never bypasses approval. A core outage fails
// closed: no verdict is fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python truthiness/membership/hash probes and
// exception formatting stay Python; only their
// typed facts enter IPC. The percentage fact is
// the exact stored numeric value (unbound
// as_integer_ratio in the adapter); overridden
// rich comparisons on a numeric subclass are not
// honoured. Quirks preserved: define checks the
// key gate before the percentage gate (bool
// percentage refused), evaluate checks undefined
// before missing-context before allowlist before
// Space scope before full-rollout before
// space-scope/default-off before the bucket, and
// the bucket is the SHA-256 prefix modulo 100
// compared strictly below the percentage.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: evaluate calls are Space-scoped under the
// caller true Space envelope; a blank or non-text
// Space claim (and define, which carries no Space)
// travels under global_legacy for the legacy
// verdict; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class FeatureFlagsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "FeatureFlagsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new FeatureFlagsCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `feature flag fact ${key} is not boolean`);
  }
  return value;
}

function nullableBoolFact(
  fact: Record<string, unknown>, key: string,
): boolean | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `feature flag fact ${key} is not boolean`);
  }
  return value;
}

function requiredBool(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = nullableBoolFact(fact, key);
  if (value === null) {
    return fail(
      "bad_facts", `feature flag ${key} fact missing`);
  }
  return value;
}

interface NumericFact {
  kind: string;
  cls: string | null;
  num: bigint | null;
  den: bigint | null;
}

function numericFact(
  fact: Record<string, unknown>, key: string,
): NumericFact {
  const raw = asObj(fact[key]);
  const kind = raw.kind;
  if (kind !== "bool" && kind !== "int"
      && kind !== "float" && kind !== "other") {
    return fail(
      "bad_facts", `feature flag fact ${key} has no kind`);
  }
  const cls = typeof raw.cls === "string" ? raw.cls : null;
  if (kind === "other" || raw.num === null
      || raw.num === undefined) {
    return { kind, cls, num: null, den: null };
  }
  if (typeof raw.num !== "string" || !/^-?\d+$/.test(raw.num)
      || typeof raw.den !== "string" || !/^\d+$/.test(raw.den)) {
    return fail(
      "bad_facts",
      `feature flag fact ${key} is not rational text`);
  }
  return { kind, cls, num: BigInt(raw.num), den: BigInt(raw.den) };
}

// Compare a rational fact against an integer bound:
// -1 below, 0 equal, 1 above. Caller guarantees the
// fact carries a value.
function compareBound(fact: NumericFact, bound: bigint): number {
  const num = fact.num as bigint;
  const den = fact.den as bigint;
  const scaled = bound * den;
  if (num < scaled) return -1;
  if (num > scaled) return 1;
  return 0;
}

function decimalFact(
  fact: Record<string, unknown>, key: string,
): bigint {
  const value = fact[key];
  if (typeof value !== "string" || !/^-?\d+$/.test(value)) {
    return fail(
      "bad_facts",
      `feature flag fact ${key} is not decimal text`);
  }
  return BigInt(value);
}

// Define gates in legacy order: key first, then
// percentage. Later facts may be null when staging
// stopped at the key gate.
function definePhase(
  params: Record<string, unknown>,
): Verdict {
  if (!boolFact(params, "key_truthy")
      || !requiredBool(params, "key_is_str")) {
    return { action: "refuse_key" };
  }
  const percentage = numericFact(params, "percentage");
  if (percentage.kind !== "int" || percentage.num === null
      || compareBound(percentage, 0n) < 0
      || compareBound(percentage, 100n) > 0) {
    return { action: "refuse_percentage" };
  }
  return { action: "define_ok" };
}

function evaluatePhase(
  params: Record<string, unknown>,
): Verdict {
  if (!boolFact(params, "flag_found")) {
    return {
      action: "verdict", enabled: false,
      reason: "undefined_flag", approval_required: false,
    };
  }
  const approval = boolFact(params, "approval_required");
  const verdict = (enabled: boolean, reason: string): Verdict => ({
    action: "verdict", enabled, reason,
    approval_required: approval,
  });
  if (!boolFact(params, "space_truthy")
      || !requiredBool(params, "subject_truthy")) {
    return verdict(false, "missing_context");
  }
  if (requiredBool(params, "subject_in_allowlist")) {
    return verdict(true, "allowlist");
  }
  const spacesTruthy = requiredBool(params, "spaces_truthy");
  if (spacesTruthy
      && !requiredBool(params, "space_in_spaces")) {
    return verdict(false, "space_out_of_scope");
  }
  const percentage = numericFact(params, "percentage");
  if (percentage.kind === "other") {
    // Legacy ``percentage >= 100`` raised TypeError
    // for a non-numeric stored percentage; the
    // adapter refills the exact message locally.
    return { action: "raise_percentage_compare" };
  }
  if (percentage.cls === "inf"
      || (percentage.num !== null
          && compareBound(percentage, 100n) >= 0)) {
    return verdict(true, "full_rollout");
  }
  if (percentage.cls === "-inf"
      || (percentage.num !== null
          && compareBound(percentage, 0n) <= 0)) {
    return spacesTruthy
      ? verdict(true, "space_scope")
      : verdict(false, "default_off");
  }
  const prefix = decimalFact(params, "hash_prefix_text");
  const bucket = prefix % 100n;
  // NaN reaches the bucket branch in legacy order
  // and ``bucket < NaN`` is false.
  const enabled = percentage.num !== null
    && compareBound(percentage, bucket) > 0;
  return verdict(
    enabled, enabled ? "percentage_bucket" : "outside_bucket");
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "feature_flags") {
    return fail(
      "unknown_method",
      `unknown feature flag method: ${method}`);
  }
  switch (params.phase) {
    case "define":
      return definePhase(params);
    case "evaluate":
      return evaluatePhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown feature flag phase: ${String(params.phase)}`,
      );
  }
}

export interface FeatureFlagsRequest {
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

export function dispatchFeatureFlags(
  request: FeatureFlagsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.feature_flags_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as FeatureFlagsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchFeatureFlags(request),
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
