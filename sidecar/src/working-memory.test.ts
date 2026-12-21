import assert from "node:assert/strict";
import test from "node:test";

import { dispatchWorkingMemory } from "./working-memory.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchWorkingMemory({ space_id: "global_legacy", method, params });
}
const n = (value: number) => ({ value, integer: false });
const p = (text: string) => ({ kind: "text", text, is_enum: true, is_priority: true });
const row = (
  priority: string,
  activation: number,
  decayRate = 0.1,
  timeSinceMs = 0,
) => ({
  priority: p(priority),
  activation: n(activation),
  decay_rate: n(decayRate),
  time_since_ms: n(timeSinceMs),
});
const base = {
  capacity: n(3),
  min_activation: n(0.1),
  decay_interval_ms: n(30000),
  elapsed_ms: n(0),
};

test("add: capacity eviction lowest weight*activation, initial tables", () => {
  const verdict = call("add", {
    ...base,
    rows: [row("low", 0.4), row("medium", 0.6), row("high", 0.8)],
    new_priority: p("high"),
  });
  assert.equal(verdict.ok, true);
  assert.deepEqual(verdict.evict_indices, [0]);
  assert.deepEqual(verdict.removed_indices, []);
  assert.equal(verdict.decay_applied, false);
  assert.equal(verdict.initial_activation, "0.8");
  assert.equal(verdict.decay_rate, "0.05");
});

test("add: decay first, critical reprieve, low removed", () => {
  const verdict = call("add", {
    ...base,
    capacity: n(5),
    elapsed_ms: n(30000),
    rows: [
      row("critical", 0.05, 0.02, 300000),
      row("low", 0.4, 0.2, 300000),
    ],
    new_priority: p("medium"),
  });
  assert.equal(verdict.ok, true);
  assert.equal(verdict.decay_applied, true);
  assert.deepEqual(verdict.removed_indices, [1]);
  assert.equal((verdict.activations as unknown[])[0], "0.11");
});

test("active: threshold filter, weight sort, limit 0 means all", () => {
  const verdict = call("active", {
    ...base,
    capacity: n(5),
    rows: [row("low", 0.4), row("critical", 1), row("medium", 0.05)],
    limit: { kind: "number", value: 0, integer: true },
  });
  assert.equal(verdict.ok, true);
  assert.deepEqual(verdict.ordered_indices, [1, 0]);
});

test("filter search: nan activation is not below threshold, kept", () => {
  const verdict = call("filter", {
    ...base,
    mode: "search",
    query_valid: true,
    rows: [
      { ...row("medium", 0.6), activation: { special: "nan", integer: false }, match: "yes" },
      { ...row("medium", 0.05), match: "yes" },
    ],
  });
  assert.equal(verdict.ok, true);
  assert.deepEqual(verdict.kept_indices, [0]);
});

test("boost: Python min/max nan quirks", () => {
  const nan = { special: "nan", integer: false };
  assert.equal(call("boost", { kind: "focus", activation: nan }).activation, "1");
  assert.equal(call("boost", { kind: "defocus", activation: nan }).activation, "0");
  assert.equal(call("boost", { kind: "refresh", activation: n(0.95) }).activation, "1");
});

test("promote: only strictly higher weight", () => {
  const up = call("promote", {
    priority: p("low"), new_priority: p("high"), activation: n(0.4),
  });
  assert.equal(up.promoted, true);
  assert.equal(up.activation, "0.6000000000000001");
  const down = call("promote", {
    priority: p("high"), new_priority: p("low"), activation: n(0.8),
  });
  assert.equal(down.promoted, false);
});

test("stats: distributions, half-even rounding", () => {
  const verdict = call("stats", {
    capacity: n(5),
    chunk_count: 1,
    rows: [
      { priority: p("medium"), type_group: 0, type_unhashable: false, priority_has_value: true, activation: n(0.6) },
      { priority: p("medium"), type_group: 0, type_unhashable: false, priority_has_value: true, activation: n(0.4) },
    ],
  });
  assert.equal(verdict.ok, true);
  assert.equal(verdict.item_count, 2);
  assert.equal(verdict.is_full, false);
  assert.equal(verdict.utilization, "0.4");
  assert.equal(verdict.avg_activation, "0.5");
});

test("stats: plain string priority has no .value, refuses", () => {
  const verdict = call("stats", {
    capacity: n(5),
    chunk_count: 0,
    rows: [{
      priority: { kind: "text", text: "medium", is_enum: false },
      type_group: 0, type_unhashable: false, priority_has_value: false, activation: n(0.6),
    }],
  });
  assert.equal(verdict.ok, false);
  assert.equal(verdict.reason, "attribute_error");
});

test("decay: zero interval refuses zero_division with partial", () => {
  const verdict = call("decay", {
    ...base,
    decay_interval_ms: n(0),
    rows: [row("low", 0.4, 0.2, 1000)],
  });
  assert.equal(verdict.ok, false);
  assert.equal(verdict.reason, "zero_division");
});

test("space guard: payload cross-space claim refused", () => {
  assert.throws(
    () =>
      dispatchWorkingMemory({
        space_id: "global_legacy",
        method: "is_full",
        params: {
          count: 1, capacity: n(3),
          working_memory_space_id: "other-space",
        },
      }),
    /space/,
  );
});

test("chunk: duplicate item ids boost cumulatively", () => {
  const verdict = call("chunk", {
    rows: [
      { activation: n(0.6), tags_appendable: true, group: 0 },
      { activation: n(0.6), tags_appendable: true, group: 0 },
    ],
  });
  assert.equal(verdict.ok, true);
  assert.deepEqual(verdict.activations, ["0.7", "0.7999999999999999"]);
});
