import assert from "node:assert/strict";
import test from "node:test";

import {
  RetentionPolicyCoreError,
  dispatchRetentionPolicy,
} from "./retention-policy.ts";

function call(params: Record<string, unknown>) {
  return dispatchRetentionPolicy({
    space_id: "global_legacy",
    method: "decide",
    params,
  });
}

const BASE = {
  policy_kind: "configurable",
  under_hold: false,
  state: "ACTIVE",
  mode: "NO_DELETE",
  record_class: "DERIVATIVE",
  age_days: 10,
  delete_after_days: null,
};

test("no-delete keeps everything, hold blocks with its wording", () => {
  assert.deepEqual(call({ ...BASE, policy_kind: "no_delete" }), {
    action: "keep",
    rationale: "NO_DELETE policy: originals and derivatives retained",
    next_state: "ACTIVE",
    deletable_target: false,
  });
  const held = call({ ...BASE, policy_kind: "no_delete", under_hold: true });
  assert.equal(held.action, "blocked_by_hold");
  assert.equal(held.rationale, "active legal hold suspends all action");
  assert.equal(held.next_state, "HELD");
});

test("archive-only archives ACTIVE only, hold wording differs", () => {
  const archived = call({ ...BASE, policy_kind: "archive_only" });
  assert.equal(archived.action, "archive");
  assert.equal(archived.next_state, "ARCHIVED");
  const kept = call({
    ...BASE,
    policy_kind: "archive_only",
    state: "ARCHIVED",
  });
  assert.equal(kept.action, "keep");
  assert.equal(kept.next_state, "ARCHIVED");
  const held = call({ ...BASE, policy_kind: "archive_only", under_hold: true });
  assert.equal(held.rationale, "active legal hold suspends archival");
});

test("configurable hold wording wins over archive-only dispatch", () => {
  const held = call({ ...BASE, mode: "ARCHIVE_ONLY", under_hold: true });
  assert.equal(held.action, "blocked_by_hold");
  assert.equal(held.rationale, "active legal hold suspends all action");
});

test("delete-after-days never touches originals, forces ACTIVE", () => {
  const kept = call({
    ...BASE,
    mode: "DELETE_AFTER_DAYS",
    record_class: "IMMUTABLE_ORIGINAL",
    state: "ARCHIVED",
    delete_after_days: 1,
    age_days: 999,
  });
  assert.deepEqual(kept, {
    action: "keep",
    rationale: "DELETE_AFTER_DAYS never touches IMMUTABLE_ORIGINAL",
    next_state: "ACTIVE",
    deletable_target: false,
  });
});

test("derivative purged only past a truthy horizon", () => {
  const purged = call({
    ...BASE,
    mode: "DELETE_AFTER_DAYS",
    delete_after_days: 30,
    age_days: 30,
  });
  assert.equal(purged.action, "delete_derivative");
  assert.equal(purged.rationale, "derivative past 30d horizon");
  assert.equal(purged.next_state, "PURGED");
  assert.equal(purged.deletable_target, true);
  const young = call({
    ...BASE,
    mode: "DELETE_AFTER_DAYS",
    delete_after_days: 30,
    age_days: 29.9,
  });
  assert.equal(young.action, "keep");
  assert.equal(young.rationale, "within 30d retention horizon");
  const noHorizon = call({
    ...BASE,
    mode: "DELETE_AFTER_DAYS",
    delete_after_days: null,
    age_days: 9999,
  });
  assert.equal(noHorizon.action, "keep");
  assert.equal(noHorizon.rationale, "within Noned retention horizon");
  const zeroHorizon = call({
    ...BASE,
    mode: "DELETE_AFTER_DAYS",
    delete_after_days: 0,
    age_days: 9999,
  });
  assert.equal(zeroHorizon.action, "keep");
});

test("unknown mode keeps, never guesses a destructive action", () => {
  const kept = call({ ...BASE, mode: "SHRED_EVERYTHING" });
  assert.equal(kept.action, "keep");
  assert.equal(kept.rationale, "unknown mode -> keep");
});

test("out-of-domain facts fail closed", () => {
  for (const params of [
    { ...BASE, policy_kind: "shred" },
    { ...BASE, under_hold: "yes" },
    { ...BASE, age_days: Number.NaN },
    { ...BASE, delete_after_days: 1.5 },
    { ...BASE, state: 3 },
  ]) {
    assert.throws(() => call(params), RetentionPolicyCoreError);
  }
});

test("space claim must match the envelope", () => {
  assert.throws(
    () =>
      dispatchRetentionPolicy({
        space_id: "global_legacy",
        method: "decide",
        params: { ...BASE, retention_policy_space_id: "other-space" },
      }),
    RetentionPolicyCoreError,
  );
  assert.throws(
    () =>
      dispatchRetentionPolicy({
        space_id: "",
        method: "decide",
        params: BASE,
      }),
    RetentionPolicyCoreError,
  );
});
