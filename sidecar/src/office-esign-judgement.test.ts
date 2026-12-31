import assert from "node:assert/strict";
import test from "node:test";
import { OfficeEsignCoreError, dispatchOfficeEsign }
  from "./office-esign-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchOfficeEsign(
    { space_id: "s1", method: "create", params });
}

test("gate verdicts", () => {
  assert.deepEqual(call({ phase: "space", empty: true }),
    { action: "refuse_space" });
  assert.deepEqual(call({ phase: "sha", has_bytes: false,
    sha_valid: false }), { action: "refuse_sha" });
  assert.deepEqual(call({ phase: "text", empty: false,
    too_long: true, limit: 100 }),
    { action: "refuse_text_long", limit: 100 });
});

test("transition approve signer", () => {
  assert.deepEqual(call({ phase: "transition",
    transition: "record_approval", exists: true,
    status: "draft" }),
    { action: "refuse_status", expect: "pending_approval" });
  assert.deepEqual(call({ phase: "transition",
    transition: "record_signature", exists: true,
    status: "send_recorded" }),
    { action: "proceed", expect: "send_recorded",
      target: "signature_recorded" });
  assert.deepEqual(call({ phase: "approve", exists: true,
    is_creator: false, is_requester: true }),
    { action: "refuse_self_approve" });
  assert.deepEqual(call({ phase: "signer", exists: true,
    matches: false }), { action: "refuse_signer" });
});

test("space mismatch and unknown method refuse", () => {
  assert.throws(() => dispatchOfficeEsign({
    space_id: "s1", method: "create",
    params: { phase: "space", empty: false, space_id: "s2" },
  }), OfficeEsignCoreError);
  assert.throws(() => dispatchOfficeEsign({
    space_id: "s1", method: "nope", params: {},
  }), OfficeEsignCoreError);
});
