import assert from "node:assert/strict";
import test from "node:test";
import { GlobalLegacyCoreError, dispatchGlobalLegacy }
  from "./global-legacy-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchGlobalLegacy(
    { space_id: "global_legacy", method, params });
}
const DAY = 24 * 60 * 60 * 1000 * 1000;
const T0 = Date.UTC(2026, 11, 18) * 1000;

test("window and deadline", () => {
  assert.deepEqual(call("window"), { window_days: 30 });
  assert.deepEqual(call("deadline", { registered_us: T0 }),
    { deadline_us: T0 + 30 * DAY, window_days: 30 });
  assert.deepEqual(call("deadline", { registered_us: null }),
    { deadline_us: null, window_days: 30 });
});

test("visibility: claimed, unregistered, boundary, overdue", () => {
  const base = { claimed: false, registered_us: T0,
    now_us: T0 + 30 * DAY };
  assert.deepEqual(call("visible", base), { visible: true });
  assert.deepEqual(call("visible",
    { ...base, now_us: T0 + 30 * DAY + 1 }),
    { visible: false });
  assert.deepEqual(call("visible",
    { claimed: true, registered_us: T0,
      now_us: T0 + 365 * DAY }), { visible: true });
  assert.deepEqual(call("visible",
    { claimed: false, registered_us: null,
      now_us: T0 + 365 * DAY }), { visible: true });
});

test("cutoff is now minus window", () => {
  assert.deepEqual(call("cutoff", { now_us: T0 }),
    { cutoff_us: T0 - 30 * DAY, window_days: 30 });
});

test("space mismatch and unknown method refuse", () => {
  assert.throws(() => dispatchGlobalLegacy({
    space_id: "global_legacy", method: "visible",
    params: { claimed: false, registered_us: null,
      now_us: T0, space_id: "other" },
  }), GlobalLegacyCoreError);
  assert.throws(() => call("nope"), GlobalLegacyCoreError);
  assert.throws(() => call("visible", { claimed: false }),
    GlobalLegacyCoreError);
  assert.throws(() => dispatchGlobalLegacy({
    space_id: "", method: "window", params: {},
  }), GlobalLegacyCoreError);
});
