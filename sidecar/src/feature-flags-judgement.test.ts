import assert from "node:assert/strict";
import test from "node:test";
import {
  dispatchFeatureFlags,
} from "./feature-flags-judgement.ts";

function call(params: Record<string, unknown>, space = "space-a") {
  return dispatchFeatureFlags({
    space_id: space, method: "feature_flags", params,
  });
}

const intFact = (n: number) => ({
  kind: "int", num: String(n), den: "1",
});

test("define gates refuse in legacy order", () => {
  assert.equal(call({
    phase: "define", key_truthy: false, key_is_str: null,
    percentage: null,
  }, "global_legacy").action, "refuse_key");
  assert.equal(call({
    phase: "define", key_truthy: true, key_is_str: false,
    percentage: null,
  }, "global_legacy").action, "refuse_key");
  assert.equal(call({
    phase: "define", key_truthy: true, key_is_str: true,
    percentage: { kind: "bool", num: "1", den: "1" },
  }, "global_legacy").action, "refuse_percentage");
  assert.equal(call({
    phase: "define", key_truthy: true, key_is_str: true,
    percentage: intFact(101),
  }, "global_legacy").action, "refuse_percentage");
  assert.equal(call({
    phase: "define", key_truthy: true, key_is_str: true,
    percentage: intFact(-1),
  }, "global_legacy").action, "refuse_percentage");
  assert.equal(call({
    phase: "define", key_truthy: true, key_is_str: true,
    percentage: intFact(50),
  }, "global_legacy").action, "define_ok");
});

const evalBase = {
  phase: "evaluate", flag_found: true,
  approval_required: false, space_truthy: true,
  subject_truthy: true, subject_in_allowlist: false,
  spaces_truthy: false, space_in_spaces: null,
  percentage: intFact(0), hash_prefix_text: null,
};

test("evaluate reasons in legacy order", () => {
  assert.equal(call({
    phase: "evaluate", flag_found: false,
  }).reason, "undefined_flag");
  assert.equal(call({
    ...evalBase, space_truthy: false, subject_truthy: null,
    subject_in_allowlist: null, spaces_truthy: null,
    percentage: null,
  }, "global_legacy").reason, "missing_context");
  assert.equal(call({
    ...evalBase, subject_in_allowlist: true,
    spaces_truthy: null, percentage: null,
    approval_required: true,
  }).reason, "allowlist");
  assert.equal(call({
    ...evalBase, spaces_truthy: true, space_in_spaces: false,
    percentage: null,
  }).reason, "space_out_of_scope");
  assert.equal(call({
    ...evalBase, percentage: intFact(100),
  }).reason, "full_rollout");
  assert.equal(call({
    ...evalBase, spaces_truthy: true, space_in_spaces: true,
  }).reason, "space_scope");
  assert.equal(call(evalBase).reason, "default_off");
});

test("percentage bucket is strict and deterministic", () => {
  // prefix 12345 -> bucket 45; 45 < 50 enabled, 45 !< 45.
  const inside = call({
    ...evalBase, percentage: intFact(50),
    hash_prefix_text: "12345",
  });
  assert.equal(inside.reason, "percentage_bucket");
  assert.equal(inside.enabled, true);
  const edge = call({
    ...evalBase, percentage: intFact(45),
    hash_prefix_text: "12345",
  });
  assert.equal(edge.reason, "outside_bucket");
  assert.equal(edge.enabled, false);
  const nan = call({
    ...evalBase,
    percentage: { kind: "float", cls: "nan", num: null, den: null },
    hash_prefix_text: "12345",
  });
  assert.equal(nan.reason, "outside_bucket");
});

test("space guard and unknown method fail closed", () => {
  assert.throws(() => call({
    ...evalBase, space_id: "other-space",
  }), /space does not match/);
  assert.throws(() => dispatchFeatureFlags({
    space_id: "space-a", method: "nope", params: evalBase,
  }), /unknown feature flag method/);
  assert.throws(() => dispatchFeatureFlags({
    space_id: "", method: "feature_flags", params: evalBase,
  }), /space_id is required/);
});
