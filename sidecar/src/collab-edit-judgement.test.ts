import assert from "node:assert/strict";
import test from "node:test";
import { dispatchCollabEdit } from "./collab-edit-judgement.ts";

function call(method: string, params: Record<string, unknown>, space = "global_legacy") {
  return dispatchCollabEdit({ space_id: space, method, params });
}

test("check phase gates vector shape and entries", () => {
  assert.deepEqual(call("compare_version_vectors", {
    phase: "check", is_dict: false, entries: [], error_source: null,
  }), { action: "error", code: "vector_dict" });
  assert.deepEqual(call("compare_version_vectors", {
    phase: "check", is_dict: true, error_source: null,
    entries: [{ actor_truthy: true, count_kind: "bool", count_negative: null }],
  }), { action: "error", code: "vector_entries" });
  assert.deepEqual(call("compare_version_vectors", {
    phase: "check", is_dict: true, error_source: null,
    entries: [{ actor_truthy: true, count_kind: "int", count_negative: false }],
  }), { action: "proceed" });
});

test("pair phase decides greater-than exactly", () => {
  const fact = (num: string) => ({ kind: "int", cls: "finite", num, den: "1", value: null, type_name: "int" });
  assert.deepEqual(call("compare_version_vectors", {
    phase: "pair", direction: "a", a: fact("9007199254740993"), b: fact("9007199254740992"), error_source: null,
  }), { action: "pair", gt: true });
  assert.deepEqual(call("compare_version_vectors", {
    phase: "relation", a_gt: true, b_gt: true,
  }), { action: "relation", relation: "concurrent" });
});

test("presence space and peer verdicts", () => {
  assert.deepEqual(call("presence_status", {
    phase: "space", space_truthy: false, error_source: null,
  }), { action: "error", code: "space_required" });
  const num = (value: string) => ({ kind: "float", cls: "finite", num: null, den: null, value, type_name: "float" });
  assert.deepEqual(call("presence_status", {
    phase: "peer", match: true, last: num("90"), now: num("100"), ttl: num("60"), error_source: null,
  }, "space-1"), { action: "peer", verdict: "online" });
  assert.deepEqual(call("presence_status", {
    phase: "peer", match: false, error_source: null,
  }, "space-1"), { action: "peer", verdict: "other" });
});

test("presence final counts and space guard", () => {
  assert.deepEqual(call("presence_status", {
    phase: "final", verdicts: ["online", "expired", "other", "online"], error_source: null,
  }, "space-1"), { action: "final", online_indices: [0, 3], expired: 1, other_space: 1 });
  assert.throws(() => call("presence_status", {
    phase: "space", space_truthy: true, error_source: null, collab_space_id: "other",
  }, "space-1"), /space does not match/);
});
