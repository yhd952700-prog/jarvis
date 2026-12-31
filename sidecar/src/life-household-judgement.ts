// Life household judgement core: deterministic
// verdicts behind src/life/household.py --
// set_budget Space/account/expense-exists/
// month/cap gates in legacy order,
// monthly_report Space/month gates, budget
// selection (same Space+month), account
// ranking order and over-budget flags.
// Former Python judgement deleted; this core
// is ONE authority. Python keeps probes
// (Decimal, ledger reads, JSON store); typed
// facts only cross IPC (booleans, indices,
// comparison matrix). Account/month text and
// amounts never cross IPC. Fail closed.
// Production caller: gateway/life_api.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class LifeHouseholdCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "LifeHouseholdCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new LifeHouseholdCoreError(reason, message, params);
}
type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;
const TEXT_LIMIT = 200;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "life household facts carry no verdict");
}
function probeError(f: Facts): Verdict | null {
  if (f.outcome !== "error") return null;
  const s = f.error_stage;
  return typeof s === "string" && s
    ? { action: "raise", source: s } : invalid();
}
function boolGate(f: Facts, key: string,
  t: Verdict, fl: Verdict): Verdict {
  const e = probeError(f);
  if (e) return e;
  if (f[key] === true) return t;
  if (f[key] === false) return fl;
  return invalid();
}
function boolArray(v: unknown): boolean[] {
  if (!Array.isArray(v) ||
      v.some((x) => typeof x !== "boolean")) return invalid();
  return v as boolean[];
}
function reportVerdict(p: Facts): Verdict {
  const e = probeError(p);
  if (e) return e;
  const sameSpace = boolArray(p.same_space);
  const sameMonth = boolArray(p.same_month);
  const over = boolArray(p.spent_gt_cap);
  const less = p.account_less;
  if (!Array.isArray(less) ||
      less.length !== sameSpace.length ||
      sameMonth.length !== sameSpace.length ||
      over.length !== sameSpace.length) {
    return invalid();
  }
  const selected: number[] = [];
  for (let i = 0; i < sameSpace.length; i += 1) {
    if (sameSpace[i] && sameMonth[i]) selected.push(i);
  }
  const order = [...selected].sort((a, b) => {
    const rowA = boolArray(less[a]);
    const rowB = boolArray(less[b]);
    if (rowA[b]) return -1;
    if (rowB[a]) return 1;
    return a - b;
  });
  return {
    action: "report",
    order,
    over: order.map((i) => over[i]),
  };
}
function gate(p: Facts): Verdict {
  switch (p.phase) {
    case "space":
      return boolGate(p, "empty",
        { action: "refuse_space" }, { action: "proceed" });
    case "text":
      return boolGate(p, "empty",
        { action: "refuse_text", limit: TEXT_LIMIT },
        { action: "proceed", limit: TEXT_LIMIT });
    case "expense":
      return boolGate(p, "exists",
        { action: "proceed" }, { action: "refuse_expense" });
    case "month": {
      const e = probeError(p);
      if (e) return e;
      if (p.outcome === "ok") return { action: "proceed" };
      if (p.outcome === "invalid") {
        return { action: "refuse_month" };
      }
      return invalid();
    }
    case "money": {
      const e = probeError(p);
      if (e) return e;
      if (p.outcome === "invalid") {
        return { action: "refuse_money_invalid" };
      }
      if (p.outcome !== "ok" ||
          typeof p.negative !== "boolean" ||
          typeof p.zero !== "boolean" ||
          typeof p.allow_zero !== "boolean") return invalid();
      return p.negative || (p.zero && !p.allow_zero)
        ? { action: "refuse_money_positive" }
        : { action: "proceed" };
    }
    case "report":
      return reportVerdict(p);
    default:
      return fail("unknown_phase",
        `unknown life household phase: ${String(p.phase)}`);
  }
}
export interface LifeHouseholdRequest {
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
const METHODS = new Set(["set_budget", "monthly_report"]);
export function dispatchLifeHousehold(
  request: LifeHouseholdRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.life_household_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown life household method: ${String(request.method)}`);
  }
  return gate(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as LifeHouseholdRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchLifeHousehold(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
