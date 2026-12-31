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
  // exchange-sweep 2026-12-26: same-currency rate != 1,
  // out-of-band magnitude, non-integer max_age refuse.
  assert.throws(() => convert({ to_currency: "USD",
    snapshot_to: "USD", rate: "2" }), MoneyTimeCoreError);
  assert.equal(convert({ to_currency: "USD",
    snapshot_to: "USD", rate: "1.00" }).minor, "10000");
  for (const rate of ["1e10000", "1e-10000",
    "10000000000", "0.0000000001", "9".repeat(5000)]) {
    assert.throws(() => convert({ rate }),
      MoneyTimeCoreError);
  }
  for (const max_age_seconds of [-1, 3600.5, 86400 * 31]) {
    assert.throws(() => convert({ max_age_seconds }),
      MoneyTimeCoreError);
  }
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

// exchange-check 2026-12-27: bounded facts, no echo,
// exact space claim.
test("exchange residual shapes refuse", () => {
  assert.throws(() => convert({ minor: "9".repeat(100000) }),
    MoneyTimeCoreError);
  assert.throws(() => convert(
    { rate: " ".repeat(100000) + "7.2" }), MoneyTimeCoreError);
  assert.throws(() => dispatchMoneyTime({
    space_id: "global_legacy", method: "convert",
    params: { space_id: ["other_space"] },
  }), MoneyTimeCoreError);
  assert.throws(() => dispatchMoneyTime({
    space_id: "x".repeat(100000), method: "convert",
    params: {},
  }), MoneyTimeCoreError);
  try {
    convert({ to_currency: "sk-" + "a".repeat(40),
      snapshot_to: "sk-" + "a".repeat(40) });
    assert.fail("secret currency must refuse");
  } catch (error) {
    assert.ok(!String((error as Error).message)
      .includes("sk-"));
  }
});
