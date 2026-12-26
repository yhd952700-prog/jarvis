// Supplier compare judgement core: the
// deterministic verdicts behind
// src/ai/supplier_compare.py (Space/label
// gates, Decimal amount validation and
// positivity, moq/lead floors, currency
// fallback/3-letter gate, supplier truncation,
// same Space+SKU+supplier overwrite
// selection, list filtering and
// sku/supplier ordering, compare qty gate,
// landed/total quantisation ROUND_HALF_UP,
// moq eligibility, eligible-first landed/
// lead ranking and best selection). The
// former Python judgement is deleted; this
// core is the ONE authority. It stores
// nothing and reads nothing -- Python probes
// only (str/strip, int conversion, equality
// tokens, ordering ranks, dict access) and
// extracts typed facts. Space, sku and
// supplier text never cross IPC; amount
// decimal text is a numeric fact. The
// adapter refills exact old values and error
// text locally per verdict. File IO, the
// lock, clocks and uuid stay Python. A core
// outage fails closed: no verdict is
// fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*;
// packages/shared package.json license=MIT,
// root LICENSE MIT; no enterprise/ee/AGPL/
// BSL/SSPL paths), upstream not checked out
// or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python probe execution stays Python; only
// typed facts enter IPC. Decimal arithmetic
// reproduces the Python decimal context
// (precision 28, ROUND_HALF_EVEN for add/
// multiply, ROUND_HALF_UP quantise) on digit
// strings, including Infinity/NaN branches.
// Narrowing registered: production inputs
// are the gateway-bounded plain str/int
// fields; store rows are the well-formed
// dicts record_offer writes (required keys,
// str amounts, int moq/lead). Quirks
// preserved: record strips space/sku/
// supplier but compare/list sku matches raw,
// supplier truncates to 200 only in the
// stored label while overwrite matching uses
// the full label, currency blank falls back
// to USD and non-3-letter refuses
// (currency-sweep 2026-12-26, was truncation),
// ineligible rows rank after
// eligible however cheap, best is the first
// eligible row in ranked order. Unknown
// methods and malformed facts are refused.
//
// Space guard: calls travel under the real
// Space envelope, or global_legacy when the
// Space claim is blank so this core renders
// the old refusal; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SupplierCompareCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SupplierCompareCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SupplierCompareCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function badFacts(fact: string): never {
  return fail("bad_facts",
    `supplier compare fact ${fact} is not valid`);
}

function boolFact(obj: Obj, name: string): boolean {
  const value = obj[name];
  if (typeof value !== "boolean") return badFacts(name);
  return value;
}

function intFact(obj: Obj, name: string): number {
  const value = obj[name];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return badFacts(name);
  }
  return value;
}

function textFact(obj: Obj, name: string): string {
  const value = obj[name];
  if (typeof value !== "string") return badFacts(name);
  return value;
}

function rowsFact(obj: Obj): Obj[] {
  const value = obj.rows;
  if (!Array.isArray(value)) return badFacts("rows");
  return value.map((row) => {
    if (!row || typeof row !== "object" || Array.isArray(row)) {
      return badFacts("rows");
    }
    return row as Obj;
  });
}

function guardSpace(envelope: string, claim: unknown): void {
  if (claim === undefined || claim === null) return;
  if (typeof claim !== "string" || claim.trim() !== envelope) {
    fail("space_mismatch",
      "payload space claim disagrees with envelope");
  }
}

// ---- Python Decimal reproduction (context prec 28) ----

type Dec =
  | { kind: "finite"; sign: number; digits: string; exp: number }
  | { kind: "inf"; sign: number }
  | { kind: "nan"; sign: number; payload: string; signaling: boolean };

const PREC = 28;

function parseDec(text: string): Dec | null {
  const t = text.trim();
  const m = /^([+-]?)(.*)$/.exec(t);
  if (!m) return null;
  const sign = m[1] === "-" ? -1 : 1;
  const rest = m[2];
  const low = rest.toLowerCase();
  if (low === "inf" || low === "infinity") {
    return { kind: "inf", sign };
  }
  const nan = /^(s?)nan(\d*)$/.exec(low);
  if (nan) {
    return {
      kind: "nan", sign, payload: nan[2],
      signaling: nan[1] === "s",
    };
  }
  const num = /^(\d(?:_?\d)*)?(?:\.(\d(?:_?\d)*)?)?(?:[eE]([+-]?\d(?:_?\d)*))?$/
    .exec(rest);
  if (!num || (num[1] === undefined && num[2] === undefined)) {
    return null;
  }
  const intPart = (num[1] ?? "").replace(/_/g, "");
  const fracPart = (num[2] ?? "").replace(/_/g, "");
  const expPart = num[3] === undefined
    ? 0 : Number(num[3].replace(/_/g, ""));
  if (!Number.isSafeInteger(expPart)) return null;
  let digits = (intPart + fracPart).replace(/^0+/, "");
  const exp = expPart - fracPart.length;
  if (digits === "") digits = "0";
  return { kind: "finite", sign, digits, exp };
}

function decToString(d: Dec): string {
  if (d.kind === "inf") return d.sign < 0 ? "-Infinity" : "Infinity";
  if (d.kind === "nan") {
    return (d.sign < 0 ? "-" : "")
      + (d.signaling ? "sNaN" : "NaN") + d.payload;
  }
  const digits = d.digits;
  const adjusted = d.exp + digits.length - 1;
  let body: string;
  if (d.exp <= 0 && adjusted >= -6) {
    if (d.exp === 0) {
      body = digits;
    } else {
      const point = digits.length + d.exp;
      if (point > 0) {
        body = digits.slice(0, point) + "." + digits.slice(point);
      } else {
        body = "0." + "0".repeat(-point) + digits;
      }
    }
  } else {
    body = digits[0]
      + (digits.length > 1 ? "." + digits.slice(1) : "")
      + "E" + (adjusted >= 0 ? "+" : "-")
      + String(Math.abs(adjusted));
  }
  return (d.sign < 0 ? "-" : "") + body;
}

function isZero(d: Dec): boolean {
  return d.kind === "finite" && d.digits === "0";
}

// Round a finite digit string to PREC significant digits,
// ROUND_HALF_EVEN, with a sticky epsilon below the last
// kept digit position (0 <= sticky < 1 dropped unit).
function roundPrec(
  sign: number, digitsIn: string, expIn: number, sticky: number,
): Dec {
  let digits = digitsIn.replace(/^0+/, "");
  let exp = expIn;
  if (digits === "") return { kind: "finite", sign, digits: "0", exp };
  if (digits.length > PREC) {
    const drop = digits.length - PREC;
    const kept = digits.slice(0, PREC);
    const dropped = digits.slice(PREC);
    const half = "5" + "0".repeat(drop - 1);
    let up = false;
    if (dropped > half) up = true;
    else if (dropped === half) {
      up = sticky > 0 || Number(kept[PREC - 1]) % 2 === 1;
    }
    exp += drop;
    if (up) {
      let n = BigInt(kept) + 1n;
      let s = n.toString();
      if (s.length > PREC) {
        s = s.slice(0, PREC);
        exp += 1;
      }
      digits = s;
    } else {
      digits = kept;
    }
  }
  return { kind: "finite", sign, digits, exp };
}

function addDec(a: Dec, b: Dec): Dec {
  if (a.kind === "nan" || b.kind === "nan") {
    const n = a.kind === "nan" ? a : b;
    if (n.signaling) {
      return { kind: "nan", sign: n.sign, payload: n.payload,
        signaling: true };
    }
    return { ...n, signaling: false };
  }
  if (a.kind === "inf" || b.kind === "inf") {
    if (a.kind === "inf" && b.kind === "inf" && a.sign !== b.sign) {
      return { kind: "nan", sign: 1, payload: "", signaling: false };
    }
    return a.kind === "inf" ? a : b;
  }
  if (isZero(a) && isZero(b)) {
    return {
      kind: "finite",
      sign: a.sign < 0 && b.sign < 0 ? -1 : 1,
      digits: "0",
      exp: Math.min(a.exp, b.exp),
    };
  }
  if (isZero(a) || isZero(b)) {
    const other = isZero(a) ? b : a;
    const zero = isZero(a) ? a : b;
    if (other.kind !== "finite" || zero.kind !== "finite") {
      return other;
    }
    const targetExp = Math.min(other.exp, zero.exp);
    const pad = other.exp - targetExp;
    if (pad <= 0) return other;
    const digits = other.digits + "0".repeat(Math.min(pad, 60));
    return roundPrec(other.sign, digits,
      other.exp - Math.min(pad, 60), pad > 60 ? 0 : 0);
  }
  const adjA = a.exp + a.digits.length - 1;
  const adjB = b.exp + b.digits.length - 1;
  const top = Math.max(adjA, adjB);
  const exp0 = Math.max(Math.min(a.exp, b.exp), top - 60);
  let sticky = 0;
  const term = (d: Dec & { kind: "finite" }): bigint => {
    const shift = d.exp - exp0;
    if (shift >= 0) {
      return BigInt(d.sign) * BigInt(d.digits) * 10n ** BigInt(shift);
    }
    // Operand below the alignment floor: only a sticky
    // epsilon survives (magnitude < 1 unit at exp0).
    sticky += d.sign;
    return 0n;
  };
  const sum = term(a) + term(b);
  if (sum === 0n) {
    // Exact cancellation (or sticky-only): Python gives
    // +0 at the smaller exponent for exact cancellation.
    if (sticky === 0) {
      return {
        kind: "finite", sign: 1, digits: "0",
        exp: Math.min(a.exp, b.exp),
      };
    }
    return {
      kind: "finite", sign: sticky < 0 ? -1 : 1,
      digits: "0", exp: exp0,
    };
  }
  const sign = sum < 0n ? -1 : 1;
  const digits = (sum < 0n ? -sum : sum).toString();
  // Sticky in the direction of the sum can only break a
  // half-even tie upward; against it, downward.
  const effSticky = sticky !== 0 && Math.sign(sticky) === sign ? 1 : 0;
  return roundPrec(sign, digits, exp0, effSticky);
}

function mulDecInt(a: Dec, n: bigint): Dec {
  if (a.kind === "nan") return { ...a, signaling: false };
  if (a.kind === "inf") {
    if (n === 0n) {
      return { kind: "nan", sign: 1, payload: "", signaling: false };
    }
    return { kind: "inf", sign: a.sign * (n < 0n ? -1 : 1) };
  }
  if (n === 0n || isZero(a)) {
    return {
      kind: "finite",
      sign: a.sign * (n < 0n ? -1 : 1),
      digits: "0",
      exp: a.exp,
    };
  }
  const sign = a.sign * (n < 0n ? -1 : 1);
  const coeff = BigInt(a.digits) * (n < 0n ? -n : n);
  return roundPrec(sign, coeff.toString(), a.exp, 0);
}

// quantize to target exponent, ROUND_HALF_UP; null means
// Python raises decimal.InvalidOperation.
function quantizeDec(a: Dec, targetExp: number): Dec | null {
  if (a.kind === "inf") return null;
  if (a.kind === "nan") {
    return a.signaling ? null : a;
  }
  const shift = a.exp - targetExp;
  let digits: string;
  if (shift >= 0) {
    if (isZero(a)) {
      digits = "0";
    } else {
      if (a.digits.length + shift > PREC) return null;
      digits = a.digits + "0".repeat(shift);
    }
  } else {
    const drop = -shift;
    if (drop > a.digits.length + 1) {
      digits = "0";
    } else if (drop === a.digits.length + 1) {
      digits = "0";
    } else if (drop === a.digits.length) {
      digits = a.digits[0] >= "5" ? "1" : "0";
    } else {
      const kept = a.digits.slice(0, a.digits.length - drop);
      const dropped = a.digits.slice(a.digits.length - drop);
      const half = "5" + "0".repeat(drop - 1);
      digits = dropped >= half
        ? (BigInt(kept) + 1n).toString()
        : kept;
    }
  }
  if (digits.replace(/^0+/, "").length > PREC) return null;
  if (digits !== "0") digits = digits.replace(/^0+(?=\d)/, "");
  return { kind: "finite", sign: a.sign, digits, exp: targetExp };
}

function cmpDec(a: Dec, b: Dec): number | null {
  if (a.kind === "nan" || b.kind === "nan") return null;
  if (a.kind === "inf" || b.kind === "inf") {
    if (a.kind === "inf" && b.kind === "inf") {
      return a.sign === b.sign ? 0 : a.sign < b.sign ? -1 : 1;
    }
    if (a.kind === "inf") return a.sign > 0 ? 1 : -1;
    return b.sign > 0 ? -1 : 1;
  }
  if (isZero(a) && isZero(b)) return 0;
  if (a.sign !== b.sign) return a.sign < b.sign ? -1 : 1;
  const adjA = a.exp + a.digits.length;
  const adjB = b.exp + b.digits.length;
  let cmp = 0;
  if (adjA !== adjB) cmp = adjA < adjB ? -1 : 1;
  else {
    const len = Math.max(a.digits.length, b.digits.length);
    const da = a.digits.padEnd(len, "0");
    const db = b.digits.padEnd(len, "0");
    cmp = da === db ? 0 : da < db ? -1 : 1;
  }
  return a.sign > 0 ? cmp : -cmp;
}

// ---- judgement ----

function judge(method: string, params: Obj): Verdict {
  switch (method) {
    case "space_gate": {
      return boolFact(params, "space_blank")
        ? { action: "raise", code: "space" }
        : { action: "ok" };
    }
    case "record_labels": {
      const skuBlank = boolFact(params, "sku_blank");
      const supplierBlank = boolFact(params, "supplier_blank");
      return skuBlank || supplierBlank
        ? { action: "raise", code: "labels" }
        : { action: "ok" };
    }
    case "record_amount": {
      const text = textFact(params, "text");
      const positive = boolFact(params, "positive");
      const dec = parseDec(text);
      if (dec === null) return { action: "raise", code: "invalid" };
      if (dec.kind === "nan") {
        return { action: "raise", code: "decimal_invalid" };
      }
      const negative = dec.sign < 0 && !isZero(dec);
      if (negative || (positive && isZero(dec))) {
        return { action: "raise", code: "positive" };
      }
      return { action: "ok", normalized: decToString(dec) };
    }
    case "record_normalize": {
      const moq = BigInt(textFact(params, "moq_text"));
      const lead = BigInt(textFact(params, "lead_text"));
      const currencyBlank = boolFact(params, "currency_blank");
      const currencyUpper = textFact(params, "currency_upper");
      const supplierLen = intFact(params, "supplier_len");
      // Currency judgement (currency-sweep 2026-12-26):
      // blank falls back to USD; anything else must be a
      // 3-letter code. Truncating "EURX" to EUR (or "123"
      // kept verbatim) silently stored a different currency
      // than asked.
      if (!currencyBlank && !/^[A-Z]{3}$/.test(currencyUpper)) {
        return { action: "raise", code: "currency_invalid" };
      }
      const currency = currencyBlank ? "USD" : currencyUpper;
      return {
        action: "ok",
        moq: (moq < 1n ? 1n : moq).toString(),
        lead_days: (lead < 0n ? 0n : lead).toString(),
        currency,
        supplier_keep: Math.min(supplierLen, 200),
      };
    }
    case "record_merge": {
      const rows = rowsFact(params);
      const spaceToken = intFact(params, "space_token");
      const skuToken = intFact(params, "sku_token");
      const supplierToken = intFact(params, "supplier_token");
      const keep: number[] = [];
      rows.forEach((row, index) => {
        const same = intFact(row, "space_token") === spaceToken
          && intFact(row, "sku_token") === skuToken
          && intFact(row, "supplier_token") === supplierToken;
        if (!same) keep.push(index);
      });
      return { action: "ok", keep };
    }
    case "list": {
      const rows = rowsFact(params);
      const spaceToken = intFact(params, "space_token");
      const skuNone = boolFact(params, "sku_none");
      const skuToken = intFact(params, "sku_token");
      const picked = rows
        .map((row, index) => ({ row, index }))
        .filter(({ row }) =>
          intFact(row, "space_token") === spaceToken
          && (skuNone || intFact(row, "sku_token") === skuToken));
      picked.sort((x, y) =>
        intFact(x.row, "sku_rank") - intFact(y.row, "sku_rank")
        || intFact(x.row, "supplier_rank")
          - intFact(y.row, "supplier_rank")
        || x.index - y.index);
      return { action: "ok", indices: picked.map((p) => p.index) };
    }
    case "compare_gate": {
      const qty = BigInt(textFact(params, "qty_text"));
      return qty <= 0n
        ? { action: "raise", code: "qty" }
        : { action: "ok", qty: qty.toString() };
    }
    case "compare_rows": {
      const qty = BigInt(textFact(params, "qty_text"));
      const rows = rowsFact(params);
      const spaceToken = intFact(params, "space_token");
      const skuToken = intFact(params, "sku_token");
      const picked = rows
        .map((row, index) => ({ row, index }))
        .filter(({ row }) =>
          intFact(row, "space_token") === spaceToken
          && intFact(row, "sku_token") === skuToken);
      picked.sort((x, y) =>
        intFact(x.row, "sku_rank") - intFact(y.row, "sku_rank")
        || intFact(x.row, "supplier_rank")
          - intFact(y.row, "supplier_rank")
        || x.index - y.index);
      type Out = {
        index: number; eligible: boolean;
        landed: string; total: string;
        landedDec: Dec; lead: bigint; order: number;
      };
      const out: Out[] = [];
      picked.forEach(({ row, index }, order) => {
        const unit = parseDec(textFact(row, "unit_text"));
        const freight = parseDec(textFact(row, "freight_text"));
        if (unit === null || freight === null) {
          out.push({
            index, eligible: false, landed: "", total: "",
            landedDec: { kind: "nan", sign: 1, payload: "",
              signaling: false },
            lead: 0n, order,
          });
          return;
        }
        const landedRaw = addDec(unit as Dec, freight as Dec);
        const moq = BigInt(textFact(row, "moq_text"));
        const eligible = qty >= moq;
        const landedQ = quantizeDec(landedRaw, -4);
        if (landedQ === null) {
          out.push({
            index, eligible, landed: "", total: "",
            landedDec: landedRaw, lead: 0n, order,
          });
          return;
        }
        const totalQ = quantizeDec(mulDecInt(landedRaw, qty), -2);
        if (totalQ === null) {
          out.push({
            index, eligible, landed: decToString(landedQ),
            total: "", landedDec: landedQ, lead: 0n, order,
          });
          return;
        }
        out.push({
          index,
          eligible,
          landed: decToString(landedQ),
          total: decToString(totalQ),
          landedDec: landedQ,
          lead: BigInt(textFact(row, "lead_text")),
          order,
        });
      });
      const failed = out.find((r) => r.landed === "" || r.total === "");
      if (failed) {
        return { action: "raise", code: "decimal_invalid" };
      }
      for (const eligible of [true, false]) {
        const group = out.filter((r) => r.eligible === eligible);
        if (group.length >= 2
          && group.some((r) => r.landedDec.kind === "nan")) {
          return { action: "raise", code: "decimal_invalid" };
        }
      }
      out.sort((x, y) => {
        if (x.eligible !== y.eligible) return x.eligible ? -1 : 1;
        const cmp = cmpDec(x.landedDec, y.landedDec) ?? 0;
        if (cmp !== 0) return cmp;
        if (x.lead !== y.lead) return x.lead < y.lead ? -1 : 1;
        return x.order - y.order;
      });
      const bestPos = out.findIndex((r) => r.eligible);
      return {
        action: "ok",
        rows: out.map((r) => ({
          index: r.index,
          eligible: r.eligible,
          landed_unit_cost: r.landed,
          total_cost: r.total,
        })),
        best_position: bestPos < 0 ? null : bestPos,
      };
    }
    default:
      return fail("unknown_method",
        `unknown supplier compare method: ${method}`);
  }
}

export interface SupplierCompareRequest {
  space_id: string;
  method: string;
  params?: Record<string, unknown>;
}

export function dispatchSupplierCompare(
  request: SupplierCompareRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.supplier_compare_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SupplierCompareRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true, result: dispatchSupplierCompare(request),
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
