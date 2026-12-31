import assert from "node:assert/strict";
import test from "node:test";

import {
  AvatarIdCoreError,
  dispatchAvatarId,
} from "./avatar-id-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchAvatarId({
    space_id: "global_legacy",
    method: "avatar_id_judgement",
    params,
  });
}

test("input and staged verdicts", () => {
  assert.deepEqual(call({ op: "input", is_none: true }),
    { action: "return_empty" });
  assert.deepEqual(
    call({ op: "input", is_none: false, is_str: true }),
    { action: "probe_strip" },
  );
  assert.deepEqual(
    call({ op: "input", is_none: false, is_str: false }),
    { action: "raise_not_string" },
  );
  assert.deepEqual(call({ op: "empty", is_empty: true }),
    { action: "return_clean" });
  assert.deepEqual(call({ op: "empty", is_empty: false }),
    { action: "probe_custom" });
  assert.deepEqual(call({ op: "custom", is_custom: true }),
    { action: "return_clean" });
  assert.deepEqual(call({ op: "master", is_master: true }),
    { action: "raise_master" });
  assert.deepEqual(call({ op: "match", has_match: false }),
    { action: "raise_invalid" });
  assert.deepEqual(call({ op: "member", is_member: true }),
    { action: "return_clean" });
  assert.deepEqual(call({ op: "member", is_member: false }),
    { action: "raise_invalid" });
  assert.deepEqual(
    call({ op: "empty", outcome: "error", error_stage: "strip" }),
    { action: "raise_probe", stage: "strip" },
  );
});

test("space guard and unknown op/method refuse", () => {
  assert.throws(
    () => dispatchAvatarId({
      space_id: "global_legacy",
      method: "avatar_id_judgement",
      params: { op: "input", space_id: "other" },
    }),
    AvatarIdCoreError,
  );
  assert.throws(() => call({ op: "nope" }), AvatarIdCoreError);
  assert.throws(
    () => dispatchAvatarId({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    AvatarIdCoreError,
  );
  assert.throws(
    () => dispatchAvatarId({
      method: "avatar_id_judgement",
      params: { op: "input" },
    }),
    AvatarIdCoreError,
  );
  assert.throws(() => call({ op: "input" }), AvatarIdCoreError);
});
