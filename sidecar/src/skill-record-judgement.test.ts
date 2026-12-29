import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSkillRecord } from "./skill-record-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchSkillRecord({
    space_id: "global_legacy", method, params,
  });
}

test("name empty and too long refused in order", () => {
  assert.deepEqual(call("name", { conv_ref: null, empty: true, length: 0 }),
    { outcome: "invalid", code: "empty" });
  assert.deepEqual(call("name", { conv_ref: null, empty: false, length: 81 }),
    { outcome: "invalid", code: "too_long" });
  assert.deepEqual(call("name", { conv_ref: 3, empty: true, length: 0 }),
    { outcome: "replay", ref: 3 });
});

test("capabilities dedup then cap", () => {
  const items = Array.from({ length: 51 }, (_, i) => ({
    conv_ref: null, empty: false, code: i,
  }));
  assert.deepEqual(call("capabilities", {
    kind: "list", iter_ref: null, items,
  }), { outcome: "invalid", code: "too_many" });
  const dup = items.map((item, i) => i === 50
    ? { ...item, code: 0 } : item);
  const dupVerdict = call("capabilities", {
    kind: "list", iter_ref: null, items: dup,
  }) as { outcome: string; keep: number[] };
  assert.equal(dupVerdict.outcome, "ok");
  assert.equal(dupVerdict.keep.length, 50);
  assert.deepEqual(call("capabilities", {
    kind: "other", iter_ref: null, items: [],
  }), { outcome: "invalid", code: "not_list" });
  assert.deepEqual(call("str_list", {
    kind: "other", iter_ref: null, items: [],
  }), { outcome: "ok", keep: [] });
});

test("dependencies keep first twenty deduped", () => {
  const items = Array.from({ length: 25 }, (_, i) => ({
    is_dict: true, conv_ref: null, version_ref: null,
    empty: false, code: i,
  }));
  const verdict = call("dependencies", {
    kind: "list", iter_ref: null, items,
  }) as { keep: number[] };
  assert.equal(verdict.keep.length, 20);
  assert.equal(verdict.keep[19], 19);
});

test("conflict stops at first match", () => {
  assert.deepEqual(call("conflict", {
    target_code: 7,
    existing: [
      { is_dict: true, skip: false, conv_ref: null, code: 7 },
      { is_dict: true, skip: false, conv_ref: 9, code: 1 },
    ],
  }), { outcome: "conflict", index: 0 });
});

test("source allowed set", () => {
  assert.deepEqual(call("source", { conv_ref: null, eq: [false, true, false] }),
    { outcome: "ok" });
  assert.deepEqual(call("source", { conv_ref: null, eq: [false, false, false] }),
    { outcome: "invalid", code: "unknown_source" });
});

test("space mismatch refused", () => {
  assert.throws(
    () => call("name", { space_id: "other", conv_ref: null }),
    /space/);
});
