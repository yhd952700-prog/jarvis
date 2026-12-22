import assert from "node:assert/strict";
import test from "node:test";

import { dispatchIntervalChain } from "./interval-chain-judgement.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchIntervalChain({
    space_id: "global_legacy",
    method,
    params,
  });
}

const F = (value: number) => ({ kind: "float", value });

test("slot judgement", () => {
  assert.deepEqual(
    call("slot", { epoch: F(1700000000.5), interval: F(300) }),
    { slot: "5666666" },
  );
  assert.deepEqual(
    call("slot", { epoch: F(-1), interval: F(300) }),
    { slot: "-1" },
  );
  assert.deepEqual(call("slot", { epoch: F(10), interval: F(0) }), {
    action: "raise_zero_div",
  });
  assert.deepEqual(
    call("slot", { epoch: F(10), interval: { kind: "inf" } }),
    { slot: "0" },
  );
  assert.deepEqual(
    call("slot", { epoch: F(10), interval: { kind: "neg_inf" } }),
    { slot: "-1" },
  );
  assert.deepEqual(
    call("slot", { epoch: F(10), interval: { kind: "nan" } }),
    { action: "raise_value", message_kind: "nan_int" },
  );
});

test("key segment judgement (%g)", () => {
  assert.deepEqual(
    call("key", { interval: F(300), slot: { kind: "int", value: "42" } }),
    { suffix: "300:42" },
  );
  assert.deepEqual(
    call("key", { interval: F(33.3), slot: { kind: "int", value: "7" } }),
    { suffix: "33.3:7" },
  );
  assert.deepEqual(
    call("key", {
      interval: F(1234567),
      slot: { kind: "int", value: "7" },
    }),
    { suffix: "1.23457e+06:7" },
  );
  assert.deepEqual(
    call("key", { interval: F(0.00001), slot: { kind: "int", value: "7" } }),
    { suffix: "1e-05:7" },
  );
});

test("slot start and next slot judgement", () => {
  assert.deepEqual(
    call("slot_start", {
      slot: { kind: "int", value: "1000" },
      interval: F(33.3),
    }),
    { epoch: F(33300) },
  );
  const next = call("next_slot", {
    epoch: F(1700000000.5),
    naive_now_us: "1700000000500000",
    interval: F(300),
  });
  assert.equal(next.slot, "5666667");
});

test("eligible judgement", () => {
  assert.deepEqual(
    call("eligible_phase1", {
      payload_interval: F(300),
      interval: F(300),
    }),
    { action: "continue" },
  );
  assert.deepEqual(
    call("eligible_phase1", {
      payload_interval: F(60),
      interval: F(300),
    }),
    { eligible: false },
  );
  assert.deepEqual(
    call("eligible_phase2", {
      run_at_us: "1700000000000000",
      now_us: "1700000000000000",
      interval: F(300),
    }),
    { eligible: true },
  );
});

test("min gate judgement", () => {
  assert.deepEqual(
    call("min_gate", { interval: F(300), minimum: F(10), suffix_s: false }),
    { action: "accept" },
  );
  assert.deepEqual(
    call("min_gate", { interval: F(5), minimum: F(10), suffix_s: true }),
    { action: "raise_value", segment: "10", suffix_s: true },
  );
  // NaN passes the old gate (NaN < minimum is False).
  assert.deepEqual(
    call("min_gate", {
      interval: { kind: "nan" },
      minimum: F(10),
      suffix_s: false,
    }),
    { action: "accept" },
  );
});

test("space guard", () => {
  assert.throws(
    () =>
      dispatchIntervalChain({
        space_id: "global_legacy",
        method: "slot",
        params: { space_id: "other", epoch: F(1), interval: F(1) },
      }),
    /space/,
  );
});
