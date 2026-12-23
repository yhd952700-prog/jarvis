import assert from "node:assert/strict";
import test from "node:test";

import {
  CapacityBudgetCoreError,
  dispatchCapacityBudget,
} from "./capacity-budget-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchCapacityBudget({
    space_id: "global_legacy",
    method: "capacity_budget_judgement",
    params,
  });
}

function fact(value: number): Record<string, unknown> {
  return {
    kind: Number.isInteger(value) ? "int" : "float",
    cls: "finite",
    num: String(value),
    den: "1",
  };
}

const NAN = { kind: "float", cls: "nan", num: null, den: null };
const INF = { kind: "float", cls: "inf", num: null, den: null };

test("budget gate refuses non-positive, bool and other kinds; nan passes", () => {
  assert.deepEqual(
    call({ phase: "budget_gate", budget: fact(100), error_source: null }),
    { action: "ok" },
  );
  assert.deepEqual(
    call({ phase: "budget_gate", budget: fact(0), error_source: null }),
    { action: "refuse", check: "budget" },
  );
  assert.deepEqual(
    call({
      phase: "budget_gate",
      budget: { kind: "bool", cls: null, num: null, den: null },
      error_source: null,
    }),
    { action: "refuse", check: "budget" },
  );
  // Legacy quirk: nan <= 0 is false, so a NaN budget passes.
  assert.deepEqual(
    call({ phase: "budget_gate", budget: NAN, error_source: null }),
    { action: "ok" },
  );
  assert.deepEqual(
    call({ phase: "budget_gate", budget: null, error_source: "budget_probe" }),
    { action: "raise", source: "budget_probe" },
  );
});

test("entry skips missing, refuses bad usage, breaches and warns", () => {
  const entry = (usage: unknown, budget: unknown = fact(100)) =>
    call({ phase: "entry", budget, usage, error_source: null });
  assert.deepEqual(entry({ kind: "none", cls: null, num: null, den: null }), {
    action: "skip",
  });
  assert.deepEqual(entry(fact(-1)), { action: "refuse", check: "usage" });
  assert.deepEqual(entry(fact(101)), { action: "breach" });
  assert.deepEqual(entry(fact(90)), { action: "warning" });
  assert.deepEqual(entry(fact(89)), { action: "ok" });
  // NaN usage passes >= 0 and never breaches or warns.
  assert.deepEqual(entry(NAN), { action: "ok" });
  // inf usage against inf budget: not >, but >= inf * 0.9 = inf.
  assert.deepEqual(entry(INF, INF), { action: "warning" });
});

test("huge int budget threshold overflow raises only when not breaching", () => {
  const huge = {
    kind: "int",
    cls: "finite",
    num: (10n ** 400n).toString(),
    den: "1",
  };
  assert.deepEqual(
    call({ phase: "entry", budget: huge, usage: fact(1), error_source: null }),
    { action: "raise", source: "threshold_overflow" },
  );
  const huger = {
    kind: "int",
    cls: "finite",
    num: (10n ** 401n).toString(),
    den: "1",
  };
  assert.deepEqual(
    call({ phase: "entry", budget: huger, usage: huge, error_source: null }),
    { action: "raise", source: "threshold_overflow" },
  );
  // Legacy evaluates budget * 0.9 even for NaN usage.
  assert.deepEqual(
    call({ phase: "entry", budget: huge, usage: NAN, error_source: null }),
    { action: "raise", source: "threshold_overflow" },
  );
});

test("decide blocks, throttles, allows in legacy order", () => {
  assert.deepEqual(call({ phase: "decide", breaches: 1, warnings: 1 }), {
    action: "decision",
    decision: "block",
  });
  assert.deepEqual(call({ phase: "decide", breaches: 0, warnings: 2 }), {
    action: "decision",
    decision: "throttle",
  });
  assert.deepEqual(call({ phase: "decide", breaches: 0, warnings: 0 }), {
    action: "decision",
    decision: "allow",
  });
});

test("space guard and unknown method refuse", () => {
  assert.throws(
    () =>
      dispatchCapacityBudget({
        space_id: "global_legacy",
        method: "capacity_budget_judgement",
        params: {
          phase: "decide",
          breaches: 0,
          warnings: 0,
          capacity_budget_space_id: "other",
        },
      }),
    CapacityBudgetCoreError,
  );
  assert.throws(
    () =>
      dispatchCapacityBudget({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    CapacityBudgetCoreError,
  );
});
