// Invoice fields judgement core: the deterministic
// verdicts behind src/office/invoice_fields.py --
// labelled-field acceptance with buyer/seller name
// truncation at a swallowed tax-id label, tax-id
// format gates, money-field acceptance, tax-rate
// acceptance, subtotal+tax vs total and tax-rate
// consistency warnings in legacy order, the missing
// invoice-number warning, and needs_review /
// auto_booked constants. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python probes staged in the old order, extracting
// typed facts only: presence/truthiness booleans,
// format/consistency comparison booleans and probe
// error stages. Invoice text, names, tax ids,
// amounts, rates and exception text never cross
// IPC and are refilled locally; regex extraction,
// Decimal cents conversion, float parsing and
// arithmetic comparisons stay Python probe work. A
// core outage fails closed: no verdict is
// fabricated.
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
// Python truthiness/regex/Decimal/float/arithmetic
// probes and exception formatting stay Python; only
// their typed facts enter IPC. Quirks preserved: a
// matched name that strips to empty stays an empty
// string (not None) and skips truncation, name
// truncation only fires on a nonempty value
// containing the tax-id label and an empty
// truncation becomes None, tax-id format warnings
// precede the tax-rate parse warning, consistency
// warnings follow in total-then-rate order, the
// missing invoice-number warning is last,
// needs_review is always true and auto_booked
// always false (amounts/tax ids need human
// confirmation, never auto-booked).
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: invoice fields calls carry no Space of
// their own and travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class InvoiceFieldsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "InvoiceFieldsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new InvoiceFieldsCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `invoice fields fact ${key} is not boolean`);
  }
  return value;
}

// Labelled fields in legacy _PATTERNS order; the two
// name fields (indices 2 and 3) may cut at a
// swallowed tax-id label.
const NAME_INDICES = new Set([2, 3]);
const FIELD_COUNT = 6;
const MONEY_COUNT = 3;

function judgeParse(
  params: Record<string, unknown>,
): Verdict {
  if (params.stop === "error") {
    return { action: "raise", source: params.error_source };
  }
  if (params.stop === "refuse_empty") {
    return { action: "refuse_empty" };
  }
  if (!boolFact(params, "raw_nonempty")) {
    return { action: "refuse_empty" };
  }
  const rawFields = asArr(params.fields);
  if (rawFields.length !== FIELD_COUNT) {
    return fail("bad_facts", "invoice fields fact fields length");
  }
  const fields: string[] = [];
  rawFields.forEach((rawField, index) => {
    const field = asObj(rawField);
    if (!boolFact(field, "matched")) {
      fields.push("none");
      return;
    }
    if (NAME_INDICES.has(index)
        && boolFact(field, "value_nonempty")
        && boolFact(field, "contains_marker")) {
      fields.push(boolFact(field, "cut_nonempty")
        ? "cut"
        : "cut_none");
      return;
    }
    fields.push("value");
  });
  const warnings: string[] = [];
  const taxIds = asArr(params.tax_ids);
  if (taxIds.length !== 2) {
    return fail("bad_facts", "invoice fields fact tax_ids length");
  }
  taxIds.forEach((rawTaxId, index) => {
    const taxId = asObj(rawTaxId);
    if (boolFact(taxId, "present")
        && !boolFact(taxId, "format_ok")) {
      warnings.push(index === 0
        ? "buyer_tax_id_format"
        : "seller_tax_id_format");
    }
  });
  const rawMoney = asArr(params.money);
  if (rawMoney.length !== MONEY_COUNT) {
    return fail("bad_facts", "invoice fields fact money length");
  }
  const money = rawMoney.map((rawEntry) => {
    const entry = asObj(rawEntry);
    return boolFact(entry, "matched")
      && boolFact(entry, "cents_present")
      ? "value"
      : "none";
  });
  const rate = asObj(params.rate);
  const rateMatched = boolFact(rate, "matched");
  const rateOk = rateMatched && boolFact(rate, "parse_ok");
  if (rateMatched && !rateOk) {
    warnings.push("rate_parse");
  }
  if (boolFact(params, "all_money_present")
      && boolFact(params, "total_mismatch")) {
    warnings.push("total_mismatch");
  }
  if (boolFact(params, "rate_check_applicable")
      && boolFact(params, "rate_mismatch")) {
    warnings.push("rate_mismatch");
  }
  if (!boolFact(params, "invoice_number_present")) {
    warnings.push("invoice_number_missing");
  }
  return {
    action: "ok",
    fields,
    money,
    rate: rateOk ? "value" : "none",
    warnings,
    needs_review: true,
    auto_booked: false,
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "invoice_fields") {
    return fail(
      "unknown_method",
      `unknown invoice fields method: ${method}`);
  }
  switch (params.phase) {
    case "parse":
      return judgeParse(params);
    default:
      return fail(
        "unknown_phase",
        `unknown invoice fields phase: ${String(params.phase)}`);
  }
}

export interface InvoiceFieldsRequest {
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

export function dispatchInvoiceFields(
  request: InvoiceFieldsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.invoice_fields_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as InvoiceFieldsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchInvoiceFields(request),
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
