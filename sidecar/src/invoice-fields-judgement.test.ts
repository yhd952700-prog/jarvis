import assert from "node:assert/strict";
import test from "node:test";

import {
  InvoiceFieldsCoreError,
  dispatchInvoiceFields,
} from "./invoice-fields-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchInvoiceFields({
    space_id: "global_legacy",
    method: "invoice_fields",
    params: { phase: "parse", stop: null, ...params },
  });
}

const FIELD = {
  matched: false,
  value_nonempty: false,
  contains_marker: false,
  cut_nonempty: false,
};
const MONEY = { matched: false, cents_present: false };

function base(overrides: Record<string, unknown> = {}) {
  return {
    raw_nonempty: true,
    fields: Array.from({ length: 6 }, () => ({ ...FIELD })),
    tax_ids: [
      { present: false, format_ok: false },
      { present: false, format_ok: false },
    ],
    money: Array.from({ length: 3 }, () => ({ ...MONEY })),
    rate: { matched: false, parse_ok: false },
    all_money_present: false,
    total_mismatch: false,
    rate_check_applicable: false,
    rate_mismatch: false,
    invoice_number_present: true,
    ...overrides,
  };
}

test("stop verdicts and empty refusal", () => {
  assert.deepEqual(
    call({ stop: "error", error_source: "text_probe" }),
    { action: "raise", source: "text_probe" });
  assert.deepEqual(
    call({ stop: "refuse_empty" }),
    { action: "refuse_empty" });
  assert.deepEqual(
    call(base({ raw_nonempty: false })),
    { action: "refuse_empty" });
});

test("field acceptance and name truncation", () => {
  const fields = Array.from({ length: 6 }, () => ({ ...FIELD }));
  fields[0] = { ...FIELD, matched: true, value_nonempty: true };
  fields[2] = {
    matched: true, value_nonempty: true,
    contains_marker: true, cut_nonempty: true,
  };
  fields[3] = {
    matched: true, value_nonempty: true,
    contains_marker: true, cut_nonempty: false,
  };
  const out = call(base({ fields }));
  assert.deepEqual(out.fields, [
    "value", "none", "cut", "cut_none",
    "none", "none",
  ]);
  assert.equal(out.needs_review, true);
  assert.equal(out.auto_booked, false);
});

test("matched empty name stays value, skips truncation", () => {
  const fields = Array.from({ length: 6 }, () => ({ ...FIELD }));
  fields[2] = {
    matched: true, value_nonempty: false,
    contains_marker: true, cut_nonempty: false,
  };
  const out = call(base({ fields }));
  assert.equal((out.fields as string[])[2], "value");
});

test("warning order tax-id rate total rate-check number", () => {
  const out = call(base({
    tax_ids: [
      { present: true, format_ok: false },
      { present: true, format_ok: true },
    ],
    money: [
      { matched: true, cents_present: true },
      { matched: true, cents_present: false },
      { matched: true, cents_present: true },
    ],
    rate: { matched: true, parse_ok: false },
    all_money_present: true,
    total_mismatch: true,
    rate_check_applicable: true,
    rate_mismatch: true,
    invoice_number_present: false,
  }));
  assert.deepEqual(out.money, ["value", "none", "value"]);
  assert.equal(out.rate, "none");
  assert.deepEqual(out.warnings, [
    "buyer_tax_id_format",
    "rate_parse",
    "total_mismatch",
    "rate_mismatch",
    "invoice_number_missing",
  ]);
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () => dispatchInvoiceFields({
      space_id: "global_legacy",
      method: "invoice_fields",
      params: { phase: "parse", space_id: "other" },
    }),
    InvoiceFieldsCoreError);
  assert.throws(
    () => dispatchInvoiceFields({
      space_id: "global_legacy",
      method: "nope",
      params: { phase: "parse" },
    }),
    InvoiceFieldsCoreError);
  assert.throws(
    () => dispatchInvoiceFields({
      space_id: "",
      method: "invoice_fields",
      params: { phase: "parse" },
    }),
    InvoiceFieldsCoreError);
});
