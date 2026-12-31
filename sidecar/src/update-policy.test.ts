import assert from "node:assert/strict";
import test from "node:test";

import {
  UpdatePolicyCoreError,
  dispatchUpdatePolicy,
} from "./update-policy.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchUpdatePolicy({
    space_id: "global_legacy",
    method,
    params,
  });
}

const str = (value: string) => ({ kind: "str", value });

test("normalize: blank means notify, unknown refused verbatim", () => {
  assert.equal(call("normalize", { value: { kind: "none" } }).policy, "notify");
  assert.equal(call("normalize", { value: str("  ") }).policy, "notify");
  assert.equal(call("normalize", { value: str(" AUTO ") }).policy, "auto");
  assert.equal(call("normalize", { value: str("Off") }).policy, "off");
  assert.throws(
    () => call("normalize", { value: str("beta") }),
    (error: unknown) =>
      error instanceof UpdatePolicyCoreError &&
      error.reason === "update_policy_invalid" &&
      error.message ===
        "自动更新策略无效：'beta'（只支持 off / notify / auto）",
  );
});

test("allow_unsigned: exact truthy table only", () => {
  for (const value of ["1", "true", "TRUE", " yes ", "on"]) {
    assert.equal(
      call("allow_unsigned", { value: str(value) }).allowed, true, value);
  }
  for (const value of ["0", "false", "no", "off", "", "2", "enabled"]) {
    assert.equal(
      call("allow_unsigned", { value: str(value) }).allowed, false, value);
  }
  assert.equal(
    call("allow_unsigned", { value: { kind: "none" } }).allowed, false);
  assert.equal(
    call("allow_unsigned", { value: { kind: "bool", value: true } }).allowed,
    true);
});

test("decide: off skips, notify never downloads, auto downloads", () => {
  const decide = (params: Record<string, unknown>) =>
    call("decide", params).action;
  assert.equal(decide({ policy: str("off"), phase: "pre" }), "skipped_off");
  assert.equal(decide({ policy: str("notify"), phase: "pre" }), "check");
  assert.equal(decide({
    policy: str("notify"), phase: "post_check",
    check_status: "update_available", has_release: true,
  }), "notify");
  assert.equal(decide({
    policy: str("auto"), phase: "post_check",
    check_status: "update_available", has_release: true,
  }), "download");
  assert.equal(decide({
    policy: str("auto"), phase: "post_check",
    check_status: "up_to_date", has_release: true,
  }), "none");
  assert.equal(decide({
    policy: str("auto"), phase: "post_check",
    check_status: "update_available", has_release: false,
  }), "none");
});

test("decide: unsigned refused unless explicitly allowed", () => {
  const decide = (params: Record<string, unknown>) =>
    call("decide", params).action;
  assert.equal(decide({
    policy: str("auto"), phase: "post_download",
    signature_verified: false, allow_unsigned: false,
  }), "refused_unsigned");
  assert.equal(decide({
    policy: str("auto"), phase: "post_download",
    signature_verified: false, allow_unsigned: true,
  }), "proceed_unsigned_allowed");
  assert.equal(decide({
    policy: str("auto"), phase: "post_download",
    signature_verified: true, allow_unsigned: false,
  }), "proceed");
});

test("space guard: cross-space claim refused", () => {
  assert.throws(
    () => call("normalize", {
      value: str("auto"), update_policy_space_id: "other-space",
    }),
    (error: unknown) =>
      error instanceof UpdatePolicyCoreError &&
      error.reason === "space_mismatch",
  );
});
