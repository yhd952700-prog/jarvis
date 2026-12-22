import assert from "node:assert/strict";
import test from "node:test";

import { dispatchScenarioValidation } from "./scenario-validation-judgement.ts";

function validate(steps: unknown[]) {
  return dispatchScenarioValidation({
    space_id: "global_legacy",
    method: "validate",
    params: { steps },
  });
}

test("all ok steps pass", () => {
  assert.deepEqual(
    validate([{ code: "ok" }, { code: "ok", field: "unit_cost" }]),
    { outcome: "ok" },
  );
});

test("first invalid step decides", () => {
  assert.deepEqual(
    validate([
      { code: "ok" },
      { code: "num_below_min", field: "unit_cost" },
      { code: "names_duplicate" },
    ]),
    { outcome: "invalid", step: 1, code: "num_below_min", field: "unit_cost" },
  );
});

test("header codes decide in order", () => {
  assert.equal(validate([{ code: "trials_invalid" }]).code, "trials_invalid");
  assert.equal(validate([{ code: "seed_invalid" }]).code, "seed_invalid");
  assert.equal(
    validate([{ code: "options_not_sequence" }]).code,
    "options_not_sequence",
  );
  assert.equal(validate([{ code: "options_empty" }]).code, "options_empty");
});

test("unknown code refuses fail-closed", () => {
  assert.throws(() => validate([{ code: "bogus" }]), /unknown scenario/);
});

test("space claim mismatch refused", () => {
  assert.throws(
    () =>
      dispatchScenarioValidation({
        space_id: "global_legacy",
        method: "validate",
        params: { steps: [], scenario_validation_space_id: "other" },
      }),
    /space/,
  );
});

test("unknown method refused", () => {
  assert.throws(
    () =>
      dispatchScenarioValidation({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    /unknown scenario/,
  );
});
