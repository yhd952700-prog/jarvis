import assert from "node:assert/strict";
import test from "node:test";
import { dispatchUpgradeFileManifest } from "./upgrade-file-manifest-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchUpgradeFileManifest({
    space_id: "global_legacy", method, params,
  });
}

test("normalize ok and dup", () => {
  const entry = {
    is_dict: true, path_state: "ok", path_token: 0,
    sha_hex: true, size_kind: "int", size_value: "3",
  };
  assert.deepEqual(
    call("normalize", { single: false, is_list: true, entries: [entry] }),
    { outcome: "ok" });
  const dup = call("normalize", {
    single: false, is_list: true,
    entries: [entry, { ...entry }],
  });
  assert.equal(dup.outcome, "error");
  assert.equal(dup.kind, "duplicate");
  assert.equal(dup.index, 1);
});

test("normalize error order sha before size", () => {
  const out = call("normalize", {
    single: true, is_list: true,
    entries: [{
      is_dict: true, path_state: "ok", path_token: 0,
      sha_hex: false, size_kind: "bool", size_value: "1",
    }],
  });
  assert.equal(out.kind, "sha");
});

test("verify plan and final", () => {
  const plan = call("verify_plan", {
    expected: [{ token: 0, kind: "str", rank: 0, size_equal: true }],
    actual: [{ token: 0, kind: "str", rank: 0 },
             { token: 1, kind: "str", rank: 1 }],
  });
  assert.deepEqual(plan.hash_indices, [0]);
  assert.deepEqual(plan.extra, [1]);
  const fin = call("verify_final", {
    expected: [{ token: 0, kind: "str", rank: 0, size_equal: true }],
    actual: [{ token: 0, kind: "str", rank: 0 },
             { token: 1, kind: "str", rank: 1 }],
    hashed: [{ index: 0, payload_len: "5", sha_equal: true }],
  });
  assert.equal(fin.outcome, "problems");
  assert.equal((fin.problems as unknown[]).length, 1);
});

test("space guard", () => {
  assert.throws(() => dispatchUpgradeFileManifest({
    space_id: "global_legacy", method: "normalize",
    params: { space_id: "other" },
  }));
});
