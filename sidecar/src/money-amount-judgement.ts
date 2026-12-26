// Money amount judgement core: deterministic
// boundary verdict behind
// src/common/money_amount.py -- an amount is
// usable only when finite and non-negative
// (or strictly positive), never bool/None/
// malformed. NaN comparisons are all False, so
// a bare value < 0 check lets NaN/Inf caps and
// prices through: a NaN cap never triggers, an
// Inf price poisons every cost total. Former
// Python judgement deleted; this core is ONE
// authority. Python keeps probes only (value
// kind plus float() conversion to a repr
// string, so the exact IEEE double crosses IPC
// as text; original strings/objects never
// cross). An unavailable core is read by the
// caller as no usable amount (fail closed),
// never as a fabricated amount. Production
// callers: ai/budget, ai/employee,
// ai/ops_console, cost/cost_manager,
// cost/cost_tracker, gateway/a2a, gateway/a3s,
// gateway/account_usage, gateway/models,
// kernels/evaluation, kernels/resource,
// models/registry, voice/providers,
// workbench/advanced_config.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MoneyAmountCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "MoneyAmountCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new MoneyAmountCoreError(reason, message, params);
}
type Facts = Record<string, unknown>;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "money amount facts carry no verdict");
}
const KINDS = new Set(["none", "bool", "invalid", "value"]);
// Probed float fact: {kind, value}; only a finite
// in-range double carries a verdict amount.
function amount(f: Facts, positive: boolean): string | null {
  const o = asObj(f["value"]);
  const kind = o["kind"];
  if (typeof kind !== "string" || !KINDS.has(kind)) {
    return invalid();
  }
  if (kind !== "value") return null;
  const raw = o["value"];
  if (typeof raw !== "string" || raw.trim() === "") {
    return invalid();
  }
  const n = Number(raw);
  if (!Number.isFinite(n)) return null;
  if (positive ? n <= 0 : n < 0) return null;
  // Preserve negative zero exactly as probed.
  return Object.is(n, -0) ? "-0.0" : String(n);
}

export interface MoneyAmountRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}
function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const v = typeof claimed === "string" ? claimed.trim() : "";
  if (v && v !== envelope) {
    fail("space_mismatch",
      "payload space does not match envelope space");
  }
}
const METHODS = new Set(
  ["finite_nonnegative", "finite_positive"]);
export function dispatchMoneyAmount(
  request: MoneyAmountRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.money_amount_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown money amount method: ${String(request.method)}`);
  }
  return {
    amount: amount(params,
      request.method === "finite_positive"),
  };
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as MoneyAmountRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchMoneyAmount(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
