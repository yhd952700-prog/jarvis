// Life shopping judgement core: deterministic
// verdicts behind src/life/shopping.py --
// add_offer Space/qty/item/merchant/price/
// shipping/currency/source/recorded gates in
// legacy order, compare Space/currency/today
// gates, offer selection (same Space+item,
// other-currency excluded count), stale flags
// (age > 30 days), unit-landed ranking order
// and cheapest selection; auto_scraped and
// order_placed always false (manual prices
// only, spend stays Hughes-confirmed). Former
// Python judgement deleted; this core is ONE
// authority. Python keeps probes (_common
// coercions, Decimal totals, date parsing)
// and JSON store; typed facts only cross IPC
// (booleans, indices, age days, comparison
// matrix). Item/merchant/source/space text
// and amounts never cross IPC. Fail closed.
// Production caller: gateway/life_api.
// Validator form after Paperclip MIT
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
// packages/shared/src/validators/*; no
// enterprise/ee paths; upstream not copied.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class LifeShoppingCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(reason: string, message: string,
    params: Record<string, unknown> = {}) {
    super(message);
    this.name = "LifeShoppingCoreError";
    this.reason = reason;
    this.params = params;
  }
}
function fail(reason: string, message: string,
  params: Record<string, unknown> = {}): never {
  throw new LifeShoppingCoreError(reason, message, params);
}
type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;
const STALE_DAYS = 30;
const TEXT_LIMIT = 200;
function asObj(v: unknown): Facts {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Facts) : {};
}
function invalid(): never {
  return fail("invalid_facts",
    "life shopping facts carry no verdict");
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
function compareVerdict(p: Facts): Verdict {
  const e = probeError(p);
  if (e) return e;
  const sameSpace = boolArray(p.same_space);
  const sameItem = boolArray(p.same_item);
  const sameCurrency = boolArray(p.same_currency);
  const ages = p.age_days;
  const less = p.unit_less;
  if (!Array.isArray(ages) || !Array.isArray(less) ||
      ages.length !== sameSpace.length ||
      less.length !== sameSpace.length ||
      sameItem.length !== sameSpace.length ||
      sameCurrency.length !== sameSpace.length ||
      ages.some((a) => a !== null &&
        (typeof a !== "number" || !Number.isInteger(a)))) {
    return invalid();
  }
  const selected: number[] = [];
  let excluded = 0;
  for (let i = 0; i < sameSpace.length; i += 1) {
    if (!sameSpace[i] || !sameItem[i]) continue;
    if (!sameCurrency[i]) { excluded += 1; continue; }
    if (typeof ages[i] !== "number") return invalid();
    selected.push(i);
  }
  const order = [...selected].sort((a, b) => {
    const rowA = boolArray(less[a]);
    const rowB = boolArray(less[b]);
    if (rowA[b]) return -1;
    if (rowB[a]) return 1;
    return a - b;
  });
  return {
    action: "compare",
    order,
    stale: order.map(
      (i) => (ages[i] as number) > STALE_DAYS),
    excluded_other_currency: excluded,
    cheapest_index: order.length ? order[0] : null,
    auto_scraped: false,
    order_placed: false,
  };
}
function gate(p: Facts): Verdict {
  switch (p.phase) {
    case "space":
      return boolGate(p, "empty",
        { action: "refuse_space" }, { action: "proceed" });
    case "qty": {
      const e = probeError(p);
      if (e) return e;
      if (p.outcome === "invalid") {
        return { action: "refuse_qty_invalid" };
      }
      return boolGate(p, "below_one",
        { action: "refuse_qty_min" }, { action: "proceed" });
    }
    case "text":
      return boolGate(p, "empty",
        { action: "refuse_text", limit: TEXT_LIMIT },
        { action: "proceed", limit: TEXT_LIMIT });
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
    case "currency": {
      const e = probeError(p);
      if (e) return e;
      if (typeof p.length_ok !== "boolean" ||
          typeof p.alpha !== "boolean") return invalid();
      return p.length_ok && p.alpha
        ? { action: "proceed" }
        : { action: "refuse_currency" };
    }
    case "day": {
      const e = probeError(p);
      if (e) return e;
      if (p.outcome === "ok") return { action: "proceed" };
      if (p.outcome === "invalid") {
        return { action: "refuse_day" };
      }
      return invalid();
    }
    case "compare":
      return compareVerdict(p);
    default:
      return fail("unknown_phase",
        `unknown life shopping phase: ${String(p.phase)}`);
  }
}
export interface LifeShoppingRequest {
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
const METHODS = new Set(["add_offer", "compare"]);
export function dispatchLifeShopping(
  request: LifeShoppingRequest,
): Record<string, unknown> {
  const envelope =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelope) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelope, params.space_id);
  guardSpace(envelope, params.life_shopping_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail("unknown_method",
      `unknown life shopping method: ${String(request.method)}`);
  }
  return gate(params);
}
const invokedPath = process.argv[1];
if (invokedPath &&
    import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8")) as LifeShoppingRequest;
    process.stdout.write(JSON.stringify(
      { ok: true, result: dispatchLifeShopping(request) }));
  } catch (error) {
    const err = error as Error & {
      reason?: string; params?: Record<string, unknown> };
    process.stdout.write(JSON.stringify({ ok: false,
      error: { name: err.name, message: err.message,
        reason: err.reason, params: err.params } }));
    process.exitCode = 1;
  }
}
