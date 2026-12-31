import assert from "node:assert/strict";
import test from "node:test";
import { TotpCoreError, dispatchTotp }
  from "./totp-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchTotp(
    { space_id: "global_legacy", method, params });
}
function params(over: Record<string, unknown> = {}) {
  return {
    digits_is_int: true, digits_value: 6,
    period_is_int: true, period_value: 30, ...over,
  };
}
function secret(over: Record<string, unknown> = {}) {
  return {
    secret_is_str: true, body_len: 32,
    invalid_body_count: 0,
    has_internal_padding: false, padding_len: 0,
    decode_ok: true, decoded_len: 20, ...over,
  };
}

test("params gate bounds", () => {
  assert.deepEqual(call("params_gate", params()),
    { valid: true });
  for (const over of [
    { digits_value: 5 }, { digits_value: 9 },
    { digits_is_int: false },
    { period_value: 0 }, { period_value: 301 },
    { period_is_int: false },
  ]) {
    assert.deepEqual(
      call("params_gate", params(over)),
      { valid: false });
  }
  assert.deepEqual(call("params_gate", params(
    { digits_value: 8, period_value: 300 })),
    { valid: true });
});

test("secret gate shape", () => {
  assert.deepEqual(call("secret_gate", secret()),
    { valid: true });
  for (const over of [
    { secret_is_str: false }, { body_len: 0 },
    { invalid_body_count: 1 },
    { has_internal_padding: true },
    { padding_len: 7 }, { decode_ok: false },
    { decoded_len: 9 },
  ]) {
    assert.deepEqual(
      call("secret_gate", secret(over)),
      { valid: false });
  }
  assert.deepEqual(call("secret_gate", secret(
    { padding_len: 6, decoded_len: 10 })),
    { valid: true });
});

test("counter and verify gates", () => {
  assert.deepEqual(call("counter_gate", {
    counter_is_int: true, counter_sign: 1,
    counter_bit_length: 63 }), { valid: true });
  for (const over of [
    { counter_is_int: false },
    { counter_sign: -1 },
    { counter_bit_length: 64 },
  ]) {
    assert.deepEqual(call("counter_gate", {
      counter_is_int: true, counter_sign: 1,
      counter_bit_length: 63, ...over }),
      { valid: false });
  }
  const verify = {
    ...params(), code_is_str: true, code_len: 6,
    code_all_ascii_digit: true,
    window_is_int: true, window_value: 1,
  };
  assert.deepEqual(call("verify_gate", verify),
    { valid: true });
  for (const over of [
    { code_is_str: false }, { code_len: 5 },
    { code_all_ascii_digit: false },
    { window_value: 3 }, { window_is_int: false },
    { digits_value: 7 },
  ]) {
    assert.deepEqual(
      call("verify_gate", { ...verify, ...over }),
      { valid: false });
  }
  assert.throws(
    () => dispatchTotp({ space_id: "", method: "params_gate",
      params: params() }),
    (e: unknown) => e instanceof TotpCoreError &&
      e.reason === "space_missing");
});
