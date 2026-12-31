import assert from "node:assert/strict";
import test from "node:test";
import { DeliveryValueCoreError, dispatchDeliveryValue }
  from "./delivery-value-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchDeliveryValue(
    { space_id: "global_legacy", method, params });
}
const v = (value: string) => ({ kind: "value", value });
const bad = { kind: "invalid", value: null };
const to = (value: unknown) =>
  call("timeout", { value, default: v("5.0") });

test("timeout verdicts", () => {
  assert.deepEqual(to(v("10.0")), { timeout: "10" });
  assert.deepEqual(to(v("60.0")), { timeout: "60" });
  assert.deepEqual(to(v("1e308")), { timeout: "60" });
  for (const b of [v("nan"), v("inf"), v("-1.0"), v("0"),
      { kind: "bool", value: null },
      { kind: "none", value: null }, bad]) {
    assert.deepEqual(to(b), { timeout: "5" });
  }
});

test("severity verdicts", () => {
  assert.deepEqual(call("severity", { name: " high " }),
    { severity: "HIGH" });
  assert.deepEqual(call("severity", { name: "CRITICAL" }),
    { severity: "CRITICAL" });
  for (const b of ["junk", "", null]) {
    assert.deepEqual(call("severity", { name: b }),
      { severity: "UNKNOWN" });
  }
});

test("receipt verdicts", () => {
  const rc = (params: Record<string, unknown>) =>
    call("receipt", params);
  assert.deepEqual(rc({ is_dict: true, sid_nonempty: true,
    status: "sent" }), { ok: true });
  assert.deepEqual(rc({ is_dict: true, sid_nonempty: true,
    status: null }), { ok: true });
  for (const s of ["failed", " Undelivered ", "canceled",
      "cancelled"]) {
    assert.deepEqual(rc({ is_dict: true,
      sid_nonempty: true, status: s }), { ok: false });
  }
  assert.deepEqual(rc({ is_dict: true,
    sid_nonempty: false, status: "sent" }), { ok: false });
  assert.deepEqual(rc({ is_dict: false,
    sid_nonempty: true, status: "sent" }), { ok: false });
});

test("dedupe verdicts", () => {
  const h = (c: string) => c.repeat(64);
  assert.deepEqual(call("dedupe",
    { hashes: [h("a"), h("b"), h("a"), h("c"), h("b")] }),
    { keep: [0, 1, 3] });
  assert.deepEqual(call("dedupe", { hashes: [] }),
    { keep: [] });
});

test("bad facts refuse", () => {
  assert.throws(() => to(v("junk")), DeliveryValueCoreError);
  assert.throws(() => call("nope"), DeliveryValueCoreError);
  assert.throws(() => dispatchDeliveryValue(
    { space_id: "", method: "timeout", params: {} }),
    DeliveryValueCoreError);
});
