import assert from "node:assert/strict";
import test from "node:test";
import { dispatchNotifyShorten } from "./notify-shorten.ts";

// cls: 0 non-space, 1 python-space. -1 unit = inserted space.
function shorten(classes: number[], limit: string, kind = "int") {
  return dispatchNotifyShorten({
    space_id: "global_legacy",
    method: "shorten",
    params: { classes, limit_kind: kind, limit_text: limit, limit_type: "str" },
  }) as { units: number[]; ellipsis: boolean; error?: string };
}

test("whitespace runs collapse to one inserted space, ends strip", () => {
  // "  a   b  c " -> "a b c"
  const out = shorten([1, 1, 0, 1, 1, 1, 0, 1, 1, 0, 1], "10");
  assert.deepEqual(out.units, [2, -1, 6, -1, 9]);
  assert.equal(out.ellipsis, false);
});

test("over limit truncates to limit-1, rstrips space, ellipsis", () => {
  // "abcdef" limit 4 -> "abc…"
  assert.deepEqual(shorten([0, 0, 0, 0, 0, 0], "4"), {
    units: [0, 1, 2],
    ellipsis: true,
  });
  // "ab cd" limit 4 -> "ab…" (inserted space rstripped)
  assert.deepEqual(shorten([0, 0, 1, 0, 0], "4"), {
    units: [0, 1],
    ellipsis: true,
  });
  // exact limit returns whole collapsed value
  assert.equal(shorten([0, 0, 0, 0], "4").ellipsis, false);
});

test("zero and negative limit keep python slice quirks", () => {
  // "abcdef" limit 0 -> value[:-1] + "…" ; limit 1 -> "…"
  assert.deepEqual(shorten([0, 0, 0, 0, 0, 0], "0").units, [0, 1, 2, 3, 4]);
  assert.deepEqual(shorten([0, 0, 0, 0, 0, 0], "1").units, []);
  assert.deepEqual(shorten([0, 0, 0, 0, 0, 0], "-2").units, [0, 1, 2]);
  assert.deepEqual(shorten([0, 0], "-9").units, []);
});

test("float and other limit error codes", () => {
  assert.equal(shorten([0, 0], "4.5", "float").ellipsis, false);
  assert.equal(shorten([0, 0, 0, 0, 0, 0], "4.5", "float").error, "slice_type");
  assert.equal(shorten([0], "nan", "float").error, "slice_type");
  assert.equal(shorten([0, 0], "inf", "float").ellipsis, false);
  assert.equal(shorten([0], "x", "other").error, "limit_compare");
});

test("space guard refuses cross-space claim", () => {
  assert.throws(
    () =>
      dispatchNotifyShorten({
        space_id: "global_legacy",
        method: "shorten",
        params: { classes: [], notify_shorten_space_id: "other" },
      }),
    /space/,
  );
});
