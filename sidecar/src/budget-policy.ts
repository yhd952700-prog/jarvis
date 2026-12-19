// Budget policy core: policy validation, window bounds, evaluation
// (status/threshold/unpriced/incident/recommended action), incident
// resolution validation and USD->micro conversion.
//
// Upstream provenance: ported from Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/types/budget.ts (BudgetPolicy /
// BudgetPolicySummary / BudgetIncident shapes),
// packages/shared/src/validators/budget.ts (amount int in
// [0, 2^31-1], warnPercent int in [1, 99], defaults metric=
// billed_cents / windowKind=calendar_month_utc, incident resolution
// raise_budget_and_resume requires amount),
// packages/shared/src/constants.ts (budget enums) and the pure
// judgement helpers of server/src/services/budgets.ts
// (currentUtcMonthWindow / resolveWindow, budgetStatusFromObserved,
// hardStopReached, unpricedUsageBlocks). See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. No enterprise/ee code exists in
// these paths; the whole upstream tree at the pin is MIT.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python engine in src/integrations/paperclip/
// budget_policy.py, whose judgement this core replaces):
// - Scopes company/agent/project become space/agent/department,
//   keyed by immutable IDs; every policy carries space_id (upstream
//   companyId). A space policy's scope_id must equal its space_id;
//   empty space_id means explicitly unbound and travels under the
//   global_legacy envelope bucket (routines precedent).
// - Hughes soft boundary: Jarvis wiring constructs
//   hard_stop_enabled=false, so over-limit is WARNING (soft
//   reminder + approval suggestion), never a pause/block by this
//   core; hard_stop remains for explicitly constructed policies
//   (user-set employee/cap limits own their hard execution).
// - Unpriced usage surfaces as a soft WARNING, never silently ok
//   and never counted as 0; unpriced_usage_blocked still reports
//   the upstream BLOCK-policy verdict.
// - Metrics tokens / billed_micro_usd are Jarvis adaptations
//   (monthly_token_limit, sub-cent float-USD limits); their amount
//   bound is 10^18 instead of the upstream validator bound.
//   Amounts cross the wire as decimal strings and are judged as
//   BigInt, so 10^18-scale values never lose precision in JSON.
// - Window kinds rolling_24h/72h/7d and lifetime-null bounds are
//   Jarvis adaptations (upstream resolveWindow: month or
//   1970..9999 lifetime); the Python API contract is preserved.
// - utilization_percent rounds half-even to 4 decimals (the former
//   Python round() contract), computed on the exact rational.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling; envelope/policy mismatch
//   refuses, fail closed, no Python fallback judgement).

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const MAX_AMOUNT = 2_147_483_647n;
const JARVIS_METRIC_MAX = 10n ** 18n;
export const GLOBAL_SPACE = "global_legacy";

const SCOPE_TYPES = new Set(["space", "agent", "department"]);
const METRICS = new Set([
  "billed_cents",
  "attempted_runs",
  "tokens",
  "billed_micro_usd",
]);
const JARVIS_METRICS = new Set(["tokens", "billed_micro_usd"]);
const WINDOW_KINDS = new Set([
  "calendar_month_utc",
  "lifetime",
  "rolling_24h",
  "rolling_72h",
  "rolling_7d",
]);
const ROLLING_MS: Record<string, number> = {
  rolling_24h: 24 * 3_600_000,
  rolling_72h: 72 * 3_600_000,
  rolling_7d: 7 * 24 * 3_600_000,
};
const RESOLUTION_ACTIONS = new Set([
  "keep_paused",
  "raise_budget_and_resume",
]);

export class BudgetPolicyError extends Error {
  reason: string;
  constructor(reason: string, message: string) {
    super(message);
    this.name = "BudgetPolicyError";
    this.reason = reason;
  }
}

function bad(message: string): BudgetPolicyError {
  return new BudgetPolicyError("bad_policy", message);
}

// Wire integers are decimal strings (BigInt-safe). A JSON number is
// accepted only when it is a safe integer, so precision can never
// be silently lost at the seam.
function requireBigInt(value: unknown, name: string): bigint {
  if (typeof value === "string" && /^-?\d+$/.test(value.trim())) {
    return BigInt(value.trim());
  }
  if (typeof value === "number" && Number.isSafeInteger(value)) {
    return BigInt(value);
  }
  throw bad(`${name} must be an integer`);
}

function optionalBigInt(
  value: unknown,
  name: string,
): bigint | null {
  if (value === undefined || value === null) return null;
  return requireBigInt(value, name);
}

function requireBool(value: unknown, name: string, fallback: boolean): boolean {
  if (value === undefined || value === null) return fallback;
  if (typeof value !== "boolean") throw bad(`${name} must be a boolean`);
  return value;
}

function requireEnum(
  value: unknown,
  name: string,
  allowed: Set<string>,
  fallback: string,
): string {
  if (value === undefined || value === null) return fallback;
  if (typeof value !== "string" || !allowed.has(value)) {
    throw bad(`${name} is not a known value: ${String(value)}`);
  }
  return value;
}

export interface NormalizedPolicy {
  policy_id: string;
  scope_type: string;
  scope_id: string;
  space_id: string;
  metric: string;
  window_kind: string;
  amount: string;
  warn_percent: number;
  hard_stop_enabled: boolean;
  unpriced_usage_policy: string;
  notify_enabled: boolean;
  is_active: boolean;
  reservation_cents: string | null;
}

// Upstream upsertBudgetPolicySchema bounds + JARVIS scope rules.
// Returns the normalized policy (trimmed ids, space scope_id
// mirrored into space_id); refuses anything out of bounds.
export function validatePolicy(raw: unknown): NormalizedPolicy {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    throw bad("policy must be an object");
  }
  const p = raw as Record<string, unknown>;
  const scopeType = requireEnum(p.scope_type, "scope_type", SCOPE_TYPES, "");
  if (!scopeType) throw bad("scope_type is required");
  const metric = requireEnum(p.metric, "metric", METRICS, "billed_cents");
  const windowKind = requireEnum(
    p.window_kind,
    "window_kind",
    WINDOW_KINDS,
    "calendar_month_utc",
  );
  const unpriced = requireEnum(
    p.unpriced_usage_policy,
    "unpriced_usage_policy",
    new Set(["block", "allow"]),
    "allow",
  );
  const amount = requireBigInt(p.amount, "amount");
  const amountMax = JARVIS_METRICS.has(metric) ? JARVIS_METRIC_MAX : MAX_AMOUNT;
  if (amount < 0n || amount > amountMax) {
    throw bad(`amount must be in [0, ${amountMax.toString()}]`);
  }
  const warnRaw = p.warn_percent === undefined || p.warn_percent === null
    ? 80
    : p.warn_percent;
  if (typeof warnRaw !== "number" || !Number.isInteger(warnRaw)) {
    throw bad("warn_percent must be an integer");
  }
  if (warnRaw < 1 || warnRaw > 99) {
    throw bad("warn_percent must be in [1, 99]");
  }
  const reservation = optionalBigInt(p.reservation_cents, "reservation_cents");
  if (reservation !== null && reservation < 0n) {
    throw bad("reservation_cents must be nonnegative");
  }
  const scopeId = typeof p.scope_id === "string" ? p.scope_id.trim() : "";
  let spaceId = typeof p.space_id === "string" ? p.space_id.trim() : "";
  if (!scopeId || scopeId === "global") {
    // "global" was the pre-fusion scope that dropped the Space
    // dimension; never accept it as an id again.
    throw bad(
      `scope_id (immutable ${scopeType} id) is required for scope_type=${scopeType}`,
    );
  }
  if (scopeType === "space") {
    if (spaceId && spaceId !== scopeId) {
      throw bad("space policy scope_id must equal space_id");
    }
    spaceId = scopeId;
  }
  return {
    policy_id: typeof p.policy_id === "string" ? p.policy_id : "",
    scope_type: scopeType,
    scope_id: scopeId,
    space_id: spaceId,
    metric,
    window_kind: windowKind,
    amount: amount.toString(),
    warn_percent: warnRaw,
    hard_stop_enabled: requireBool(p.hard_stop_enabled, "hard_stop_enabled", false),
    unpriced_usage_policy: unpriced,
    notify_enabled: requireBool(p.notify_enabled, "notify_enabled", true),
    is_active: requireBool(p.is_active, "is_active", true),
    reservation_cents: reservation === null ? null : reservation.toString(),
  };
}

// Upstream currentUtcMonthWindow/resolveWindow, extended with the
// JARVIS rolling windows; lifetime is unbounded (null, null).
export function windowBounds(
  windowKind: string,
  nowMs: number,
): { window_start_ms: number | null; window_end_ms: number | null } {
  if (!WINDOW_KINDS.has(windowKind)) {
    throw bad(`window_kind is not a known value: ${windowKind}`);
  }
  if (!Number.isFinite(nowMs)) throw bad("now_ms must be a finite number");
  if (windowKind === "lifetime") {
    return { window_start_ms: null, window_end_ms: null };
  }
  if (windowKind === "calendar_month_utc") {
    const now = new Date(nowMs);
    const start = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), 1);
    const end = Date.UTC(now.getUTCFullYear(), now.getUTCMonth() + 1, 1);
    return { window_start_ms: start, window_end_ms: end };
  }
  const delta = ROLLING_MS[windowKind] as number;
  return { window_start_ms: nowMs - delta, window_end_ms: nowMs };
}

// Exact-rational utilization, half-even at 4 decimals (former
// Python round(observed * 100.0 / amount, 4) contract).
function utilizationPercent(observed: bigint, amount: bigint): number | null {
  if (amount <= 0n) return null;
  const scaled = observed * 1_000_000n; // percent * 10^4
  let quotient = scaled / amount;
  const remainder = scaled % amount;
  const twice = remainder * 2n;
  if (twice > amount || (twice === amount && quotient % 2n === 1n)) {
    quotient += 1n;
  }
  return Number(quotient) / 10_000;
}

export interface BudgetEvaluationOutcome {
  policy_id: string;
  scope_type: string;
  scope_id: string;
  space_id: string;
  metric: string;
  window_kind: string;
  amount: string;
  observed_amount: string;
  remaining_amount: string;
  utilization_percent: number | null;
  warn_percent: number;
  hard_stop_enabled: boolean;
  unpriced_usage_policy: string;
  unpriced_event_count: string;
  unpriced_usage_blocked: boolean;
  is_active: boolean;
  status: string;
  threshold_type: string | null;
  window_start_ms: number | null;
  window_end_ms: number | null;
  recommended_action: string;
  incident: Record<string, unknown> | null;
}

// Upstream budgetStatusFromObserved / hardStopReached /
// unpricedUsageBlocks under the JARVIS soft adaptations above.
export function evaluateBudget(
  rawPolicy: unknown,
  observedRaw: unknown,
  unpricedRaw: unknown,
  nowMs: number,
): BudgetEvaluationOutcome {
  const policy = validatePolicy(rawPolicy);
  const observed = requireBigInt(observedRaw, "observed_amount");
  if (observed < 0n) throw bad("observed_amount must be nonnegative");
  const unpriced = unpricedRaw === undefined || unpricedRaw === null
    ? 0n
    : requireBigInt(unpricedRaw, "unpriced_event_count");
  if (unpriced < 0n) throw bad("unpriced_event_count must be nonnegative");
  const amount = BigInt(policy.amount);
  const bounds = windowBounds(policy.window_kind, nowMs);
  const utilization = utilizationPercent(observed, amount);
  const unpricedBlocked = Boolean(
    policy.is_active &&
      policy.unpriced_usage_policy === "block" &&
      unpriced > 0n,
  );
  let status = "ok";
  let threshold: string | null = null;
  if (policy.is_active) {
    const overLimit = observed >= amount && (amount > 0n || observed > 0n);
    if (overLimit && policy.hard_stop_enabled) {
      status = "hard_stop";
      threshold = "hard";
    } else if (
      overLimit ||
      (utilization !== null && utilization >= policy.warn_percent)
    ) {
      status = "warning";
      threshold = "soft";
    } else if (unpriced > 0n) {
      status = "warning";
      threshold = "soft";
    }
  }
  let recommended = "none";
  if (!policy.is_active) {
    recommended = "none_inactive";
  } else if (status === "hard_stop") {
    recommended = "request_approval_to_pause_or_raise_budget";
  } else if (status === "warning") {
    const overLimit = observed >= amount && (amount > 0n || observed > 0n);
    if (overLimit) recommended = "request_approval_soft_limit";
    else if (unpriced > 0n) recommended = "request_approval_unpriced_usage";
    else recommended = "notify";
  }
  const incident = threshold === null
    ? null
    : {
        policy_id: policy.policy_id,
        scope_type: policy.scope_type,
        scope_id: policy.scope_id,
        space_id: policy.space_id,
        metric: policy.metric,
        window_kind: policy.window_kind,
        threshold_type: threshold,
        amount_limit: policy.amount,
        amount_observed: observed.toString(),
        window_start_ms: bounds.window_start_ms,
        window_end_ms: bounds.window_end_ms,
        status: "open",
      };
  return {
    policy_id: policy.policy_id,
    scope_type: policy.scope_type,
    scope_id: policy.scope_id,
    space_id: policy.space_id,
    metric: policy.metric,
    window_kind: policy.window_kind,
    amount: policy.amount,
    observed_amount: observed.toString(),
    remaining_amount: (amount - observed).toString(),
    utilization_percent: utilization,
    warn_percent: policy.warn_percent,
    hard_stop_enabled: policy.hard_stop_enabled,
    unpriced_usage_policy: policy.unpriced_usage_policy,
    unpriced_event_count: unpriced.toString(),
    unpriced_usage_blocked: unpricedBlocked,
    is_active: policy.is_active,
    status,
    threshold_type: threshold,
    window_start_ms: bounds.window_start_ms,
    window_end_ms: bounds.window_end_ms,
    recommended_action: recommended,
    incident,
  };
}

// USD decimal string -> micro-USD, HALF_UP away from zero (the
// former Python Decimal(str(value)) contract; the adapter sends
// the Python repr so the decimal text is identical).
export function usdToMicro(raw: unknown): bigint {
  if (typeof raw !== "string") throw bad("usd amount must be a decimal string");
  const match = /^([+-]?)(\d*)(?:\.(\d*))?(?:[eE]([+-]?\d+))?$/.exec(raw.trim());
  if (!match || ((match[2] ?? "") === "" && (match[3] ?? "") === "")) {
    throw bad(`usd amount is not a decimal: ${raw}`);
  }
  const sign = match[1] === "-" ? -1n : 1n;
  const digits = `${match[2] ?? ""}${match[3] ?? ""}`.replace(/^0+(?=\d)/, "");
  const exponent = Number(match[4] ?? "0") - (match[3] ?? "").length + 6;
  const value = BigInt(digits || "0");
  let micro: bigint;
  if (exponent >= 0) {
    micro = value * 10n ** BigInt(exponent);
  } else {
    const divisor = 10n ** BigInt(-exponent);
    const quotient = value / divisor;
    const remainder = value % divisor;
    micro = remainder * 2n >= divisor ? quotient + 1n : quotient;
  }
  return sign * micro;
}

// Upstream resolveBudgetIncidentSchema superRefine rule.
export function validateIncidentResolution(
  action: unknown,
  amountRaw: unknown,
): string {
  if (typeof action !== "string" || !RESOLUTION_ACTIONS.has(action)) {
    throw bad(`action is not a known value: ${String(action)}`);
  }
  if (action === "raise_budget_and_resume") {
    if (amountRaw === undefined || amountRaw === null) {
      throw bad("amount is required when raising a budget");
    }
    const amount = requireBigInt(amountRaw, "amount");
    if (amount < 0n || amount > MAX_AMOUNT) {
      throw bad(`amount must be in [0, ${MAX_AMOUNT.toString()}]`);
    }
  }
  return action;
}

// ---------------------------------------------------------------------------
// JARVIS dispatch seam: {space_id, method, params} -> outcome object.
// space_id is the signed envelope Space. A policy with a space_id
// must match it exactly; an explicitly unbound policy (space_id "")
// travels only under the global_legacy bucket. Anything else is a
// cross-Space refusal, never a silent re-scope.
// ---------------------------------------------------------------------------

export interface BudgetPolicyRequest {
  space_id: string;
  method: string;
  params?: Record<string, unknown>;
}

function guardSpace(
  envelopeSpace: string,
  policySpace: unknown,
): void {
  const claimed = typeof policySpace === "string" ? policySpace.trim() : "";
  if (claimed) {
    if (claimed !== envelopeSpace) {
      throw new BudgetPolicyError(
        "cross_space",
        "policy space_id does not match the envelope Space",
      );
    }
  } else if (envelopeSpace !== GLOBAL_SPACE) {
    throw new BudgetPolicyError(
      "cross_space",
      "unbound policy must travel under the global_legacy envelope",
    );
  }
}

function policyOf(params: Record<string, unknown>): Record<string, unknown> {
  const policy = params.policy;
  if (!policy || typeof policy !== "object" || Array.isArray(policy)) {
    throw bad("policy must be an object");
  }
  return policy as Record<string, unknown>;
}

function nowMsOf(params: Record<string, unknown>): number {
  const value = params.now_ms;
  if (value === undefined || value === null) return Date.now();
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw bad("now_ms must be a finite number");
  }
  return value;
}

export function dispatchBudgetPolicy(
  request: BudgetPolicyRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) {
    throw new BudgetPolicyError("space_missing", "space_id is required");
  }
  const params = request.params ?? {};
  switch (request.method) {
    case "validate_policy": {
      const policy = policyOf(params);
      guardSpace(envelopeSpace, policy.space_id);
      return { policy: validatePolicy(policy) };
    }
    case "evaluate": {
      const policy = policyOf(params);
      guardSpace(envelopeSpace, policy.space_id);
      return {
        evaluation: evaluateBudget(
          policy,
          params.observed_amount,
          params.unpriced_event_count,
          nowMsOf(params),
        ),
      };
    }
    case "evaluate_usd": {
      guardSpace(envelopeSpace, params.space_id);
      const limit = usdToMicro(params.limit_usd);
      const observed = usdToMicro(params.observed_usd);
      const unpriced = params.unpriced_event_count;
      const policy = {
        scope_type: params.scope_type,
        scope_id: params.scope_id,
        space_id: typeof params.space_id === "string" ? params.space_id : "",
        amount: (limit > 0n ? limit : 0n).toString(),
        metric: "billed_micro_usd",
        window_kind: params.window_kind ?? "calendar_month_utc",
        warn_percent: params.warn_percent ?? 80,
        hard_stop_enabled: params.hard_stop_enabled ?? false,
        is_active: params.is_active ?? true,
        policy_id: typeof params.policy_id === "string" ? params.policy_id : "",
      };
      return {
        evaluation: evaluateBudget(
          policy,
          (observed > 0n ? observed : 0n).toString(),
          typeof unpriced === "number" && unpriced > 0
            ? String(Math.trunc(unpriced))
            : "0",
          nowMsOf(params),
        ),
      };
    }
    case "window_bounds": {
      guardSpace(envelopeSpace, params.space_id);
      const kind = typeof params.window_kind === "string"
        ? params.window_kind
        : "";
      return { ...windowBounds(kind, nowMsOf(params)) };
    }
    case "validate_incident_resolution": {
      guardSpace(envelopeSpace, params.space_id);
      return {
        action: validateIncidentResolution(params.action, params.amount),
      };
    }
    case "usd_to_micro": {
      guardSpace(envelopeSpace, params.space_id);
      return { micro: usdToMicro(params.usd).toString() };
    }
    default:
      throw new BudgetPolicyError(
        "method_unknown",
        `unknown budget policy method: ${String(request.method)}`,
      );
  }
}

// One-shot JSON entry: `echo '<request>' | node sidecar/src/budget-policy.ts`
// prints { ok: true, result } or { ok: false, error: { name, message, reason } }.
// The persistent sidecar host imports dispatchBudgetPolicy instead.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as BudgetPolicyRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchBudgetPolicy(request) }),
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
