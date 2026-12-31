import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSeparationAudit } from "./separation-audit.ts";

function call(params: Record<string, unknown>) {
  return dispatchSeparationAudit({
    space_id: "global_legacy", method: "audit", params,
  });
}
const base = {
  data_eq_app: false, app_within_data: false,
  data_within_app: false, data_protected: false,
  state_present: false, state_within_app: false, state_protected: false,
  backup_present: false, backup_within_app: false, backup_protected: false,
};

test("separated / portable / invalid layouts", () => {
  assert.deepEqual(call({ ...base }), {
    ok: true, layout: "separated",
    checks: [{ name: "data_dir", ok: true, code: "outside" }],
  });
  assert.deepEqual(call({
    ...base, data_within_app: true, data_protected: true,
  }), {
    ok: true, layout: "portable",
    checks: [{ name: "data_dir", ok: true, code: "portable_protected" }],
  });
  assert.equal(call({ ...base, data_within_app: true }).layout, "invalid");
  assert.equal(call({ ...base, data_within_app: true }).ok, false);
  // equal takes precedence over app-within-data (both facts true)
  assert.deepEqual(call({
    ...base, data_eq_app: true, app_within_data: true,
    data_within_app: true, data_protected: true,
  }).checks, [{ name: "data_dir", ok: false, code: "same" }]);
  assert.deepEqual(call({ ...base, app_within_data: true }).checks,
    [{ name: "data_dir", ok: false, code: "app_inside_data" }]);
});

test("state/backup checks keep order and do not change layout", () => {
  const verdict = call({
    ...base,
    state_present: true, state_within_app: true,
    backup_present: true, backup_within_app: true, backup_protected: true,
  });
  assert.equal(verdict.layout, "separated");
  assert.equal(verdict.ok, false);
  assert.deepEqual(verdict.checks, [
    { name: "data_dir", ok: true, code: "outside" },
    { name: "state_dir", ok: false, code: "inside_unprotected" },
    { name: "backup_root", ok: true, code: "inside_protected" },
  ]);
  assert.equal(call({
    ...base, state_present: true, backup_present: true,
  }).ok, true);
});

test("space guard and unknown method refuse", () => {
  assert.throws(() => dispatchSeparationAudit({
    space_id: "global_legacy", method: "audit",
    params: { ...base, space_id: "other" },
  }), /space/);
  assert.throws(() => dispatchSeparationAudit({
    space_id: "", method: "audit", params: { ...base },
  }), /space_id/);
  assert.throws(() => dispatchSeparationAudit({
    space_id: "global_legacy", method: "nope", params: { ...base },
  }), /unknown/);
});
