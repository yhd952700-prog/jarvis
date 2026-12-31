import assert from "node:assert/strict";
import test from "node:test";

import { dispatchBreachWindow } from "./breach-window.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchBreachWindow({
    space_id: "global_legacy",
    method,
    params,
  });
}

const num = (value: number) => ({ value });

test("deadline: zero sentinel computes detected + window", () => {
  assert.deepEqual(
    call("deadline", {
      detected_at: num(1000),
      notification_deadline: num(0),
      window_seconds: num(72 * 3600),
    }),
    { use_computed: true, notification_deadline: 1000 + 72 * 3600 },
  );
  // Python quirks: False == 0.0 and -0.0 == 0.0 both trigger.
  assert.equal(
    call("deadline", {
      detected_at: num(10),
      notification_deadline: { bool: false },
      window_seconds: num(5),
    }).notification_deadline,
    15,
  );
  assert.equal(
    call("deadline", {
      detected_at: num(10),
      notification_deadline: num(-0),
      window_seconds: num(5),
    }).use_computed,
    true,
  );
});

test("deadline: explicit deadline is kept, never recomputed", () => {
  assert.deepEqual(
    call("deadline", {
      detected_at: num(1000),
      notification_deadline: num(123),
      window_seconds: num(72 * 3600),
    }),
    { use_computed: false, notification_deadline: null },
  );
  // True == 1, not 0; non-numeric and nan deadlines are kept as-is
  // (Python == 0.0 is False for all of them).
  for (const deadline of [
    { bool: true },
    { other: true },
    { special: "nan" },
    { special: "inf" },
    num(-1),
  ]) {
    assert.equal(
      call("deadline", {
        detected_at: num(1000),
        notification_deadline: deadline,
        window_seconds: num(5),
      }).use_computed,
      false,
    );
  }
});

test("deadline: bool/nan/inf arithmetic keeps Python float semantics", () => {
  assert.equal(
    call("deadline", {
      detected_at: { bool: true },
      notification_deadline: num(0),
      window_seconds: num(5),
    }).notification_deadline,
    6,
  );
  assert.equal(
    call("deadline", {
      detected_at: { special: "inf" },
      notification_deadline: num(0),
      window_seconds: num(5),
    }).notification_deadline,
    "inf",
  );
  assert.equal(
    call("deadline", {
      detected_at: { special: "nan" },
      notification_deadline: num(0),
      window_seconds: num(5),
    }).notification_deadline,
    "nan",
  );
  assert.throws(
    () =>
      call("deadline", {
        detected_at: { other: true },
        notification_deadline: num(0),
        window_seconds: num(5),
      }),
    /malformed/,
  );
});

test("window: unknown breach is false, strict now < deadline", () => {
  assert.deepEqual(
    call("window", {
      found: false,
      now: num(100),
      notification_deadline: num(200),
    }),
    { within: false },
  );
  assert.deepEqual(
    call("window", {
      found: true,
      now: num(100),
      notification_deadline: num(200),
    }),
    { within: true },
  );
  // Exactly at the deadline the window has closed (strict <).
  assert.deepEqual(
    call("window", {
      found: true,
      now: num(200),
      notification_deadline: num(200),
    }),
    { within: false },
  );
  assert.deepEqual(
    call("window", {
      found: true,
      now: num(100),
      notification_deadline: { special: "nan" },
    }),
    { within: false },
  );
  assert.throws(
    () =>
      call("window", {
        found: true,
        now: num(100),
        notification_deadline: { other: true },
      }),
    /malformed/,
  );
});

test("cross-space payload claim refused", () => {
  assert.throws(
    () =>
      call("window", {
        breach_window_space_id: "other",
        found: false,
        now: num(0),
        notification_deadline: num(0),
      }),
    /space/,
  );
});
