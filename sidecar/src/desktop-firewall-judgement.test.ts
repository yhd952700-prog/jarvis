// Desktop firewall inspection judgement core
// tests (dual287 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  DesktopFirewallCoreError,
  dispatchDesktopFirewall,
} from "./desktop-firewall-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchDesktopFirewall({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

function reason(method: string, params: Record<string, unknown>) {
  try {
    judge(method, params);
  } catch (error) {
    assert.ok(error instanceof DesktopFirewallCoreError);
    return (error as DesktopFirewallCoreError).reason;
  }
  throw new Error("expected refusal");
}

test("run result and parse list picks", () => {
  assert.equal(judge("run_result", {
    is_nt: false, run_outcome: "not_run",
  }).pick, "non_windows");
  assert.equal(judge("run_result", {
    is_nt: true, run_outcome: "error",
  }).pick, "exception");
  assert.equal(judge("run_result", {
    is_nt: true, run_outcome: "ok",
    returncode_zero: false, stderr_truthy: true,
  }).pick, "stderr");
  assert.equal(judge("run_result", {
    is_nt: true, run_outcome: "ok",
    returncode_zero: false, stderr_truthy: false,
  }).pick, "exit_code");
  assert.deepEqual(judge("parse_list", {
    text_truthy: true, parse_outcome: "value",
    value_is_dict: false, value_is_list: true,
    item_is_dict: [true, false, true],
  }), { pick: "items", keep_indices: [0, 2] });
  assert.deepEqual(judge("parse_list", {
    text_truthy: true, parse_outcome: "value",
    value_is_dict: true, value_is_list: false,
    item_is_dict: [true],
  }), { pick: "items", keep_indices: [0] });
  assert.equal(judge("parse_list", {
    text_truthy: true, parse_outcome: "value",
    value_is_dict: false, value_is_list: false,
  }).pick, "not_list");
  assert.equal(judge("allow_rule", {
    out_is_none: true,
  }).found, null);
  assert.equal(judge("allow_rule", {
    out_is_none: false, normalized_eq_true: true,
  }).found, true);
});

test("truthy and network category picks", () => {
  assert.equal(judge("truthy", { is_true: true }).truthy, true);
  assert.equal(judge("truthy", {
    is_true: false, eq_one_truthy: true,
  }).truthy, true);
  assert.equal(judge("truthy", {
    is_true: false, eq_one_truthy: false, str_in_set: true,
  }).truthy, true);
  assert.equal(judge("truthy", {
    is_true: false, eq_one_truthy: false, str_in_set: false,
  }).truthy, false);
  assert.equal(judge("network_category", {
    value_is_str: true, str_truthy: true,
  }).pick, "value");
  assert.equal(judge("network_category", {
    value_is_str: false, eq_0: true, eq_1: false, eq_2: false,
  }).pick, "public");
  assert.equal(judge("network_category", {
    value_is_str: true, str_truthy: false,
    eq_0: false, eq_1: false, eq_2: false,
  }).pick, "str_value");
});

test("inspect risk, reasons, errors ordering", () => {
  assert.deepEqual(judge("inspect", {
    is_nt: true, profiles_error: false, networks_error: false,
    enabled_any: true, public_any: false, port_truthy: true,
    listeners_error: false, listeners_any: true,
    addresses_subset_loopback: true, allow_error: false,
    allow_state: "false",
  }), {
    supported: true, risk: "high",
    reason_codes: ["loopback_only"], error_codes: [],
    guidance_pick: "port", auto_modify: false,
  });
  const medium = judge("inspect", {
    is_nt: true, profiles_error: true, networks_error: false,
    enabled_any: true, public_any: false, port_truthy: true,
    listeners_error: false, listeners_any: true,
    addresses_subset_loopback: false, allow_error: true,
    allow_state: "false",
  });
  assert.equal(medium.risk, "medium");
  assert.deepEqual(medium.reason_codes,
    ["listening", "no_allow_rule"]);
  assert.deepEqual(medium.error_codes, ["profiles", "allow_rule"]);
  const idle = judge("inspect", {
    is_nt: false, profiles_error: false, networks_error: false,
    enabled_any: false, public_any: true, port_truthy: false,
  });
  assert.equal(idle.risk, "high");
  assert.deepEqual(idle.reason_codes, ["public_network"]);
  assert.equal(idle.guidance_pick, "fallback");
  assert.equal(idle.supported, false);
});

test("malformed facts, unknown method, space guard", () => {
  assert.equal(reason("run_result", {
    is_nt: false, run_outcome: "ok",
  }), "bad_facts");
  assert.equal(reason("truthy", {
    is_true: true, eq_one_truthy: true,
  }), "bad_facts");
  assert.equal(reason("inspect", {
    is_nt: true, profiles_error: false, networks_error: false,
    enabled_any: false, public_any: false, port_truthy: false,
    allow_state: "true",
  }), "bad_facts");
  assert.equal(reason("nope", {}), "unknown_method");
  assert.throws(() => dispatchDesktopFirewall({
    space_id: "global_legacy",
    method: "truthy",
    params: { is_true: true, space_id: "other" },
  }), /does not match/);
  assert.throws(() => dispatchDesktopFirewall({
    space_id: " ",
    method: "truthy",
    params: { is_true: true },
  }), /required/);
});
