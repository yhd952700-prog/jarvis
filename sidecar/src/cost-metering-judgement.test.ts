import assert from "node:assert/strict";
import test from "node:test";

import { dispatchCostMetering } from "./cost-metering-judgement.ts";

function call(params: Record<string, unknown>, method: string) {
  return dispatchCostMetering({
    space_id: "global_legacy", method, params,
  });
}

const okProbe = { error: false, truthy: false };
const ltProbe = { error: false, truthy: true };
const errProbe = { error: true, truthy: false };

test("mock gate uses Python strip semantics", () => {
  assert.equal(call({ env_raw: "1" }, "mock_enabled").enabled, true);
  assert.equal(call({ env_raw: " 1 " }, "mock_enabled").enabled, true);
  assert.equal(call({ env_raw: "\x1c1\x85" }, "mock_enabled").enabled,
    true);
  assert.equal(call({ env_raw: "\ufeff1" }, "mock_enabled").enabled,
    false);
  assert.equal(call({ env_raw: "01" }, "mock_enabled").enabled, false);
  assert.equal(call({ env_raw: null }, "mock_enabled").enabled, false);
});

test("record gate precedence disabled, negative, prefix", () => {
  const gate = (params: Record<string, unknown>) =>
    call(params, "record_gate");
  assert.equal(gate({ env_raw: null, tin_cmp: ltProbe,
    tout_cmp: null, model: { error: false, has_prefix: false } })
    .failure, "disabled");
  assert.equal(gate({ env_raw: "1", tin_cmp: errProbe,
    tout_cmp: null, model: { error: false, has_prefix: false } })
    .error_source, "tin_cmp");
  assert.equal(gate({ env_raw: "1", tin_cmp: ltProbe,
    tout_cmp: null, model: { error: true, has_prefix: false } })
    .failure, "negative");
  assert.equal(gate({ env_raw: "1", tin_cmp: okProbe,
    tout_cmp: ltProbe, model: { error: false, has_prefix: false } })
    .failure, "negative");
  assert.equal(gate({ env_raw: "1", tin_cmp: okProbe,
    tout_cmp: okProbe, model: { error: true, has_prefix: false } })
    .error_source, "model");
  assert.equal(gate({ env_raw: "1", tin_cmp: okProbe,
    tout_cmp: okProbe, model: { error: false, has_prefix: true } })
    .prefix_action, "keep");
  assert.equal(gate({ env_raw: "1", tin_cmp: okProbe,
    tout_cmp: okProbe, model: { error: false, has_prefix: false } })
    .prefix_action, "prepend");
  const tokens = call({ tin_int: { error: false, value: "3" },
    tout_int: { error: true, value: "0" } }, "record_tokens");
  assert.equal(tokens.error_source, "tout_int");
});

test("savings unknown selection, mock short-circuit, round6", () => {
  const cost = (repr: string) => ({ is_none: false,
    float_probe: { error: false, repr } });
  const none = { is_none: true,
    float_probe: { error: false, repr: "0" } };
  const plain = { error: false, has_prefix: false };
  const mockModel = { error: false, has_prefix: true };
  const priced = call({ actual: cost("0.0078125"),
    baseline: cost("0.0234375"), actual_model: plain,
    baseline_model: plain }, "savings");
  assert.equal(priced.pricing_status, "priced");
  assert.equal(priced.actual_cost, "0.007812"); // half-even tie
  assert.equal(priced.baseline_cost, "0.023438"); // half-even tie up
  assert.equal(priced.savings, "0.015625");
  assert.equal(priced.mock, false);
  const unknown = call({ actual: none, baseline: cost("1.5"),
    actual_model: mockModel,
    baseline_model: { error: true, has_prefix: false } }, "savings");
  assert.equal(unknown.pricing_status, "unknown_price");
  assert.equal(unknown.unknown_actual, true);
  assert.equal(unknown.unknown_baseline, false);
  assert.equal(unknown.actual_cost, null);
  assert.equal(unknown.baseline_cost, "1.5");
  assert.equal(unknown.mock, true); // baseline never evaluated
  const negZero = call({ actual: cost("-0.0000001"),
    baseline: cost("0"), actual_model: plain,
    baseline_model: plain }, "savings");
  assert.equal(negZero.actual_cost, "-0");
  assert.throws(() => call({ space_id: "other" }, "savings"), /space/);
});

test("cap fuse order, fallback and note", () => {
  const field = (truthy: boolean) => ({ get_error: false, truthy,
    truthy_error: false });
  const base = { bot_id: field(false), capped: field(true),
    warning: field(false), cap_usd: field(false), cost: field(false),
    cost_complete: field(false), unknown_models: field(false),
    usage_ratio: field(false), cost_complete_again: field(false) };
  const out = call(base, "cap_fuse");
  assert.equal(out.capped, true);
  assert.equal(out.warning, false);
  assert.equal(out.unknown_source, "empty");
  assert.equal(out.note_kind, "unpriced");
  const complete = call({ ...base,
    unknown_models: field(true),
    cost_complete_again: field(true) }, "cap_fuse");
  assert.equal(complete.unknown_source, "status");
  assert.equal(complete.note_kind, "empty");
  const broken = call({ ...base,
    warning: { get_error: true, truthy: false, truthy_error: false },
    capped: { get_error: false, truthy: false, truthy_error: true } },
    "cap_fuse");
  assert.equal(broken.error_source, "capped_truthy");
});
