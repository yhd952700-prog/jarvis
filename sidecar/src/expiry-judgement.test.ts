import assert from "node:assert/strict";
import test from "node:test";
import { ExpiryCoreError, dispatchExpiry }
  from "./expiry-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchExpiry(
    { space_id: "global_legacy", method, params });
}

test("finite echoes exact epoch, malformed is null", () => {
  assert.deepEqual(
    call("finite", { state: "finite", epoch: "1700000000.5" }),
    { epoch: "1700000000.5" });
  assert.deepEqual(call("finite", { state: "invalid" }),
    { epoch: null });
  assert.deepEqual(call("finite", { state: "unset" }),
    { epoch: null });
});

test("epoch expired: unset open, invalid closed, boundary", () => {
  assert.deepEqual(call("epoch_expired", { state: "unset" }),
    { expired: false });
  assert.deepEqual(call("epoch_expired", { state: "invalid" }),
    { expired: true });
  assert.deepEqual(call("epoch_expired",
    { state: "finite", epoch: "100.0", now: "100.0" }),
    { expired: true });
  assert.deepEqual(call("epoch_expired",
    { state: "finite", epoch: "100.5", now: "100.0" }),
    { expired: false });
});

test("not yet valid honours leeway, invalid rejects", () => {
  assert.deepEqual(call("not_yet_valid", { state: "unset" }),
    { not_yet: false });
  assert.deepEqual(call("not_yet_valid", { state: "invalid" }),
    { not_yet: true });
  assert.deepEqual(call("not_yet_valid",
    { state: "finite", epoch: "110.0", now: "100.0",
      leeway: "5.0" }),
    { not_yet: true });
  assert.deepEqual(call("not_yet_valid",
    { state: "finite", epoch: "105.0", now: "100.0",
      leeway: "5.0" }),
    { not_yet: false });
});

test("iso expired exact micros, naive/invalid closed", () => {
  assert.deepEqual(call("iso_expired", { state: "unset" }),
    { expired: false });
  assert.deepEqual(call("iso_expired", { state: "naive" }),
    { expired: true });
  assert.deepEqual(call("iso_expired", { state: "invalid" }),
    { expired: true });
  assert.deepEqual(call("iso_expired",
    { state: "aware", epoch_micros: "1700000000000001",
      now_micros: "1700000000000000" }),
    { expired: false });
  assert.deepEqual(call("iso_expired",
    { state: "aware", epoch_micros: "1700000000000000",
      now_micros: "1700000000000000" }),
    { expired: true });
  assert.throws(
    () => call("epoch_expired",
      { state: "finite", epoch: "nan", now: "1.0" }),
    (e: unknown) => e instanceof ExpiryCoreError &&
      e.reason === "invalid_facts");
  assert.throws(
    () => dispatchExpiry({ space_id: "", method: "finite",
      params: { state: "unset" } }),
    (e: unknown) => e instanceof ExpiryCoreError &&
      e.reason === "space_missing");
});
