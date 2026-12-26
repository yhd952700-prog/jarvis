import assert from "node:assert/strict";
import test from "node:test";
import { MoneyTimeCoreError, dispatchMoneyTime }
  from "./money-time-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchMoneyTime(
    { space_id: "global_legacy", method, params });
}
const T0 = Date.UTC(2026, 11, 23, 9) * 1000;

test("validate and format money", () => {
  assert.deepEqual(call("validate_money",
    { minor_is_int: true, minor: "12345", currency: "USD" }),
    { exponent: 2, formatted: "USD 123.45" });
  assert.deepEqual(call("validate_money",
    { minor_is_int: true, minor: "-5", currency: "KWD" }),
    { exponent: 3, formatted: "KWD -0.005" });
  assert.deepEqual(call("validate_money",
    { minor_is_int: true, minor: "500", currency: "JPY" }),
    { exponent: 0, formatted: "JPY 500" });
  assert.throws(() => call("validate_money",
    { minor_is_int: false, minor: "0", currency: "USD" }),
    MoneyTimeCoreError);
  assert.throws(() => call("validate_money",
    { minor_is_int: true, minor: "100", currency: "XXX" }),
    MoneyTimeCoreError);
});

test("parse utc acceptance", () => {
  assert.deepEqual(call("parse_utc",
    { state: "ok", epoch_us: T0 }), { epoch_us: T0 });
  for (const state of ["required", "bad", "naive"]) {
    assert.throws(() => call("parse_utc",
      { state, epoch_us: null }), MoneyTimeCoreError);
  }
});

test("format zone acceptance", () => {
  assert.deepEqual(call("format_zone", {
    has_tz: true, zone_known: true,
    local_text: "2026-12-23 18:00:00",
    zone_name: "Asia/Shanghai",
  }), { formatted: "2026-12-23 18:00:00 Asia/Shanghai" });
  assert.throws(() => call("format_zone", {
    has_tz: false, zone_known: true,
    local_text: "", zone_name: "Asia/Shanghai",
  }), MoneyTimeCoreError);
  assert.throws(() => call("format_zone", {
    has_tz: true, zone_known: false,
    local_text: "", zone_name: "Not/AZone",
  }), MoneyTimeCoreError);
});

function convert(over: Record<string, unknown> = {}) {
  return call("convert", {
    minor: "10000", from_currency: "USD", to_currency: "CNY",
    snapshot_from: "USD", snapshot_to: "CNY",
    has_source: true,
    as_of_state: "ok", as_of_us: T0,
    now_state: "ok", now_us: T0 + 3600 * 1000000,
    max_age_seconds: 86400,
    rate_parse_ok: true, rate: "7.20",
    ...over,
  });
}

test("convert with half-even rounding", () => {
  assert.deepEqual(convert(),
    { minor: "72000", currency: "CNY",
      formatted: "CNY 720.00" });
  // 2.5 -> 2, 3.5 -> 4 (half-even), JPY exponent 0
  assert.equal(convert({ minor: "100", to_currency: "JPY",
    snapshot_to: "JPY", rate: "2.5" }).minor, "2");
  assert.equal(convert({ minor: "100", to_currency: "JPY",
    snapshot_to: "JPY", rate: "3.5" }).minor, "4");
  assert.equal(convert({ minor: "-100", to_currency: "JPY",
    snapshot_to: "JPY", rate: "2.5" }).minor, "-2");
});

test("convert refusals fail closed", () => {
  assert.throws(() => convert({ to_currency: "XXX" }),
    MoneyTimeCoreError);
  assert.throws(() => convert({ snapshot_to: "EUR" }),
    MoneyTimeCoreError);
  assert.throws(() => convert({ has_source: false }),
    MoneyTimeCoreError);
  assert.throws(() => convert(
    { now_us: T0 + 90000 * 1000000 }), MoneyTimeCoreError);
  assert.throws(() => convert({ now_us: T0 - 1 }),
    MoneyTimeCoreError);
  assert.throws(() => convert({ rate: "0" }),
    MoneyTimeCoreError);
  assert.throws(() => convert({ rate_parse_ok: false, rate: "" }),
    MoneyTimeCoreError);
});

test("space mismatch and unknown method refuse", () => {
  assert.throws(() => dispatchMoneyTime({
    space_id: "global_legacy", method: "parse_utc",
    params: { state: "ok", epoch_us: T0, space_id: "other" },
  }), MoneyTimeCoreError);
  assert.throws(() => call("nope"), MoneyTimeCoreError);
  assert.throws(() => dispatchMoneyTime({
    space_id: "", method: "parse_utc", params: {},
  }), MoneyTimeCoreError);
});
