import assert from "node:assert/strict";
import test from "node:test";

import { dispatchAlertRule } from "./alert-rule.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchAlertRule({ space_id: "global_legacy", method, params });
}

const num = (value: number) => ({ value });

test("check operator truth table, unknown operator is null", () => {
  assert.equal(call("check", { operator: "gt", threshold: num(80), current: num(81) }).triggered, true);
  assert.equal(call("check", { operator: "gt", threshold: num(80), current: num(80) }).triggered, false);
  assert.equal(call("check", { operator: "gte", threshold: num(80), current: num(80) }).triggered, true);
  assert.equal(call("check", { operator: "lt", threshold: num(80), current: num(79) }).triggered, true);
  assert.equal(call("check", { operator: "lte", threshold: num(80), current: num(80) }).triggered, true);
  assert.equal(call("check", { operator: "eq", threshold: num(80), current: num(80) }).triggered, true);
  assert.equal(call("check", { operator: "ne", threshold: num(80), current: num(80) }).triggered, false);
  assert.equal(call("check", { operator: "GT", threshold: num(80), current: num(81) }).triggered, null);
  assert.equal(call("check", { operator: " gt", threshold: num(80), current: num(81) }).triggered, null);
});

test("check NaN and infinity keep Python comparison semantics", () => {
  const nan = { special: "nan" };
  const inf = { special: "inf" };
  assert.equal(call("check", { operator: "gt", threshold: num(1), current: nan }).triggered, false);
  assert.equal(call("check", { operator: "ne", threshold: num(1), current: nan }).triggered, true);
  assert.equal(call("check", { operator: "eq", threshold: nan, current: nan }).triggered, false);
  assert.equal(call("check", { operator: "gt", threshold: num(1), current: inf }).triggered, true);
});

test("evaluate disabled gate wins over breach", () => {
  const v = call("evaluate", { enabled: false, operator: "gt", threshold: num(1), current: num(99) });
  assert.equal(v.triggered, false);
  assert.equal(v.reason_code, "disabled");
});

test("batch transitions: skip missing, new, refresh, auto-resolve, idle", () => {
  const base = { enabled: true, operator: "gt", threshold: num(80), current: num(90), metric_present: true, already_firing: false, store_present: true };
  const out = call("evaluate_batch", { rules: [
    { ...base, metric_present: false, current: null, already_firing: true },
    { ...base },
    { ...base, already_firing: true },
    { ...base, current: num(10), already_firing: true },
    { ...base, current: num(10) },
    { ...base, current: num(10), already_firing: true, store_present: false },
    { ...base, enabled: false, already_firing: true },
    { ...base, operator: "bogus", already_firing: true },
  ] });
  const verdicts = out.verdicts as Array<Record<string, unknown>>;
  assert.deepEqual(verdicts.map((v) => v.outcome), [
    "skip_missing", "new_firing", "refresh_firing", "auto_resolve",
    "idle", "idle", "auto_resolve", "auto_resolve",
  ]);
  assert.equal(verdicts[1].dispatch, true);
  assert.equal(verdicts[1].history, true);
  assert.equal(verdicts[2].dispatch, false);
  assert.equal(verdicts[2].history, false);
  assert.equal(verdicts[3].resolve, true);
  assert.equal(verdicts[6].reason_code, "disabled");
  assert.equal(verdicts[7].reason_code, "unknown_operator");
});

test("cross-space payload claim refused", () => {
  assert.throws(
    () => call("check", { alert_rule_space_id: "other", operator: "gt", threshold: num(1), current: num(2) }),
    /space/,
  );
});
