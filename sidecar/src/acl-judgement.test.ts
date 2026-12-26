import assert from "node:assert/strict";
import test from "node:test";
import { AclCoreError, dispatchAcl }
  from "./acl-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchAcl(
    { space_id: "global_legacy", method, params });
}
function dacl(over: Record<string, unknown> = {}) {
  return {
    is_nt: true, dacl_present: true, probe_ok: true,
    allowed_type: 0, inherited_flag: 0x10,
    entries: [{ type: 0, flags: 0, sid_matches: true }],
    ...over,
  };
}

test("mode gate owner-only mask", () => {
  assert.deepEqual(call("mode_gate", { mode: 0o600 }),
    { valid: true });
  assert.deepEqual(call("mode_gate", { mode: 0o700 }),
    { valid: true });
  assert.deepEqual(call("mode_gate", { mode: 0 }),
    { valid: true });
  for (const mode of [0o640, 0o604, 0o777, 0o010, null]) {
    assert.deepEqual(call("mode_gate", { mode }),
      { valid: false });
  }
});

test("dacl gate current user only", () => {
  assert.deepEqual(call("dacl_gate", dacl()),
    { valid: true });
  assert.deepEqual(call("dacl_gate", dacl({
    entries: [
      { type: 0, flags: 0, sid_matches: true },
      { type: 0, flags: 3, sid_matches: true },
    ] })), { valid: true });
  for (const over of [
    { is_nt: false }, { dacl_present: false },
    { probe_ok: false }, { entries: [] },
    { entries: [{ type: 1, flags: 0, sid_matches: true }] },
    { entries: [{ type: 0, flags: 0x10, sid_matches: true }] },
    { entries: [{ type: 0, flags: 0, sid_matches: false }] },
  ]) {
    assert.deepEqual(call("dacl_gate", dacl(over)),
      { valid: false });
  }
});

test("fs dacl gate requires protected bit", () => {
  assert.deepEqual(
    call("fs_dacl_gate", { ...dacl(), protected: true }),
    { valid: true });
  assert.deepEqual(
    call("fs_dacl_gate", { ...dacl(), protected: false }),
    { valid: false });
  assert.throws(
    () => dispatchAcl({ space_id: "", method: "mode_gate",
      params: { mode: 0o600 } }),
    (e: unknown) => e instanceof AclCoreError &&
      e.reason === "space_missing");
});
