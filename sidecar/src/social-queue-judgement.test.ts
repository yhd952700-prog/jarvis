import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchSocialQueue,
  SocialQueueCoreError,
} from "./social-queue-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchSocialQueue({
    space_id: "space-a",
    method: "social_queue",
    params,
  });
}

test("add gates in old order", () => {
  const base = {
    phase: "add", space_len: 3, platform_code: 2,
    body_len: 2, parse_ok: true, has_tz: true,
  };
  assert.deepEqual(call({ ...base, space_len: 0, platform_code: -1 }),
    { action: "raise_space" });
  assert.deepEqual(call({ ...base, platform_code: -1, body_len: 0 }),
    { action: "raise_platform" });
  assert.deepEqual(call({ ...base, body_len: 0, parse_ok: false }),
    { action: "raise_body" });
  assert.deepEqual(call({ ...base, parse_ok: false, has_tz: false }),
    { action: "raise_time_format" });
  assert.deepEqual(call({ ...base, has_tz: false }),
    { action: "raise_time_tz" });
  assert.deepEqual(call({ ...base, body_len: 6000 }),
    { action: "add", text_len: 5000 });
});

test("due rows and transitions", () => {
  assert.deepEqual(call({
    phase: "due_rows",
    rows: [
      { space_match: true, status_code: 0, parse_ok: true,
        has_tz: true, delta_us: 0 },
      { space_match: true, status_code: 0, parse_ok: true,
        has_tz: true, delta_us: -1 },
      { space_match: false, status_code: 0, parse_ok: false,
        has_tz: false, delta_us: 0 },
    ],
  }), { action: "ok", indices: [0] });
  assert.deepEqual(call({
    phase: "request", space_len: 3,
    rows: [{ match: true, status_code: 1 }],
  }), { action: "raise_status", index: 0 });
  assert.deepEqual(call({
    phase: "cancel", space_len: 3,
    rows: [{ match: true, status_code: 2 }],
  }), { action: "keep" });
});

test("space mismatch refused", () => {
  assert.throws(
    () => call({
      phase: "space", space_len: 3,
      social_queue_space_id: "other",
    }),
    SocialQueueCoreError);
});
