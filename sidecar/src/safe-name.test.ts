import assert from "node:assert/strict";
import test from "node:test";
import { dispatchSafeName } from "./safe-name.ts";

// cls: 0 other, 1 allowed, 2 dot, 3 dash, 4 python-space
// sym: 1-based index into "CONPRAUXLMT123456789", else 0
function sanitize(classes: number[], symbols: number[], guard = false) {
  return dispatchSafeName({
    space_id: "global_legacy",
    method: "sanitize",
    params: { classes, symbols, guard_windows_reserved: guard },
  }) as {
    units: number[];
    use_fallback: boolean;
    prefix_underscore: boolean;
  };
}

test("other runs collapse to one dash, ends strip dot/dash/space", () => {
  // "  a/b:c  " -> a-b-c ; indices 2,4,6 kept
  const out = sanitize(
    [4, 4, 1, 0, 1, 0, 1, 4, 4],
    [0, 0, 0, 0, 0, 0, 0, 0, 0],
  );
  assert.deepEqual(out.units, [2, -1, 4, -1, 6]);
  assert.equal(out.use_fallback, false);
  // "-.a.-" -> a
  assert.deepEqual(
    sanitize([3, 2, 1, 2, 3], [0, 0, 0, 0, 0]).units,
    [2],
  );
});

test("empty after cleaning uses fallback", () => {
  const out = sanitize([0, 0, 2, 3], [0, 0, 0, 0]);
  assert.equal(out.use_fallback, true);
  assert.deepEqual(out.units, []);
  assert.equal(sanitize([], []).use_fallback, true);
});

test("truncate to 120 units before reserved check", () => {
  const classes = Array.from({ length: 130 }, () => 1);
  const symbols = Array.from({ length: 130 }, () => 0);
  assert.equal(sanitize(classes, symbols).units.length, 120);
});

test("windows reserved first segment only when guard on", () => {
  // "con.txt": c=1,o=2,n=3 in alphabet; dot class 2
  const classes = [1, 1, 1, 2, 1, 1, 1];
  const symbols = [1, 2, 3, 0, 11, 0, 11];
  assert.equal(sanitize(classes, symbols, true).prefix_underscore, true);
  assert.equal(sanitize(classes, symbols, false).prefix_underscore, false);
  // "com1" reserved, "com0"/"com10" not
  assert.equal(
    sanitize([1, 1, 1, 1], [1, 2, 10, 12], true).prefix_underscore,
    true,
  );
  assert.equal(
    sanitize([1, 1, 1, 1], [1, 2, 10, 0], true).prefix_underscore,
    false,
  );
  assert.equal(
    sanitize([1, 1, 1, 1, 1], [1, 2, 10, 12, 0], true)
      .prefix_underscore,
    false,
  );
});

test("space guard refuses cross-space claim", () => {
  assert.throws(
    () =>
      dispatchSafeName({
        space_id: "global_legacy",
        method: "sanitize",
        params: { classes: [], symbols: [], safe_name_space_id: "other" },
      }),
    /space/,
  );
});
