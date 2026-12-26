import assert from "node:assert/strict";
import test from "node:test";
import { ApiDebugCoreError, dispatchApiDebug }
  from "./tech-api-debug-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchApiDebug(
    { space_id: "sp-a", method, params });
}
function target(over: Record<string, unknown> = {}) {
  return {
    scheme_code: 1, has_credentials: false,
    host_blank: false, is_loopback: false,
    in_allowlist: true, approved: true, ...over,
  };
}

test("request and target gate order", () => {
  assert.deepEqual(call("request_gate",
    { space_blank: false, method_code: 0 }),
    { accepted: true });
  const reason = (method: string,
    params: Record<string, unknown>) => {
    try {
      call(method, params);
    } catch (e) {
      return (e as ApiDebugCoreError).reason;
    }
    return "ok";
  };
  assert.equal(reason("request_gate",
    { space_blank: true, method_code: -1 }),
    "space_required");
  assert.equal(reason("request_gate",
    { space_blank: false, method_code: -1 }),
    "method_unsupported");
  assert.equal(reason("target_gate",
    target({ scheme_code: -1, has_credentials: true })),
    "scheme_rejected");
  assert.equal(reason("target_gate",
    target({ has_credentials: true, host_blank: true })),
    "credentials_rejected");
  assert.equal(reason("target_gate",
    target({ host_blank: true })), "host_missing");
  // Loopback bypasses allowlist and approval.
  assert.deepEqual(call("target_gate", target({
    is_loopback: true, in_allowlist: false,
    approved: false })), { needs_dns: false });
  assert.equal(reason("target_gate",
    target({ in_allowlist: false, approved: false })),
    "host_not_allowlisted");
  assert.equal(reason("target_gate",
    target({ approved: false })), "approval_required");
  assert.deepEqual(call("target_gate", target()),
    { needs_dns: true });
});

test("address gate and timeout clamp", () => {
  assert.deepEqual(call("address_gate",
    { addr_global: [true, true], timeout_s: 99 }),
    { timeout_s: 30 });
  assert.deepEqual(call("address_gate",
    { addr_global: [], timeout_s: -5 }),
    { timeout_s: -5 });
  assert.throws(() => call("address_gate",
    { addr_global: [true, false], timeout_s: 5 }),
    (e: unknown) =>
      (e as ApiDebugCoreError).reason ===
        "non_public_address");
});

test("result and assertion gates", () => {
  assert.deepEqual(call("result_gate", {
    body_len: 70000,
    header_is_set_cookie: [false, true, false],
  }), {
    body_truncated: true, body_take: 65536,
    keep_header_indices: [0, 2],
  });
  assert.deepEqual(call("assertion_gate", {
    has_status: true, status_equal: true,
    has_json_path: true, json_found: false,
    json_equal: false,
    has_body_contains: false, body_contains: false,
  }), {
    assertions: [
      { kind_code: 0, passed: true },
      { kind_code: 1, passed: false },
    ],
    assertions_passed: false,
  });
  assert.deepEqual(call("assertion_gate", {
    has_status: false, status_equal: false,
    has_json_path: false, json_found: false,
    json_equal: false,
    has_body_contains: false, body_contains: false,
  }), { assertions: [], assertions_passed: true });
});
