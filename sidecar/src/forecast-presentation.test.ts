import assert from "node:assert/strict";
import test from "node:test";
import { dispatchForecastPresentation } from "./forecast-presentation.ts";

const f = (v: number) => ({ t: "float", v });

function call(method: string, params: Record<string, unknown>) {
  return dispatchForecastPresentation({
    space_id: "global_legacy", method, params,
  }) as Record<string, any>;
}

test("insufficient sample is honest", () => {
  const out = call("present", {
    values: [f(1), f(2)], steps: { t: "int", v: 7 },
  });
  assert.equal(out.status, "insufficient_sample");
  assert.equal(out.sample, 2);
  assert.equal(out.projected, null);
});

test("interval wraps projection", () => {
  const out = call("present", {
    values: [8, 12, 9, 11, 10].map(f), steps: { t: "int", v: 3 },
  });
  assert.equal(out.status, "ok");
  assert.equal(out.interval.length, 3);
  assert.equal(out.projected.length, 3);
});

test("space mismatch refused", () => {
  assert.throws(
    () => dispatchForecastPresentation({
      space_id: "global_legacy", method: "present",
      params: { space_id: "other", values: [] },
    }),
    /space/);
});
