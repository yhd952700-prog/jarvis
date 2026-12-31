import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchSupportDraft,
  SupportDraftCoreError,
} from "./support-draft-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchSupportDraft({
    space_id: "space-a",
    method: "support_draft",
    params,
  });
}

test("create gates in old order; mode and limits", () => {
  assert.deepEqual(call({
    phase: "create_gate", space_len: 0, msg_len: 0,
    model_present: false,
  }), { action: "raise_space" });
  assert.deepEqual(call({
    phase: "create_gate", space_len: 1, msg_len: 0,
    model_present: true,
  }), { action: "raise_empty_message" });
  assert.deepEqual(call({
    phase: "create_gate", space_len: 1, msg_len: 200,
    model_present: false,
  }), { action: "template", template_msg_len: 120 });
  assert.deepEqual(call({
    phase: "create_gate", space_len: 1, msg_len: 5,
    model_present: true,
  }), { action: "model", template_msg_len: 5 });
  assert.deepEqual(call({
    phase: "create_final", mode_code: 0, text_len: 0,
    channel_present: true, channel_len: 3,
    customer_len: 3, msg_len: 3,
  }), { action: "raise_empty_model" });
  assert.deepEqual(call({
    phase: "create_final", mode_code: 1, text_len: 5000,
    channel_present: false, channel_len: 6,
    customer_len: 100, msg_len: 5000,
  }), {
    action: "create", tier: "template",
    status: "pending_approval", channel_default: true,
    channel_len: 6, customer_len: 80,
    message_len: 4000, draft_len: 4000,
  });
});

test("load classification in old order", () => {
  const base = {
    phase: "load", file_state: 2, json_ok: true,
    root_is_dict: true, drafts_state: 1,
  };
  assert.deepEqual(call({ ...base, file_state: 0 }),
    { action: "empty" });
  assert.deepEqual(call({ ...base, file_state: 1 }),
    { action: "raise_unreadable" });
  assert.deepEqual(call({ ...base, json_ok: false }),
    { action: "raise_json" });
  assert.deepEqual(call({ ...base, root_is_dict: false }),
    { action: "raise_root" });
  assert.deepEqual(call({ ...base, drafts_state: 2 }),
    { action: "raise_drafts" });
  assert.deepEqual(call({ ...base, drafts_state: 0 }),
    { action: "ok" });
});

test("list inclusion and transition gates", () => {
  assert.deepEqual(call({
    phase: "list", space_len: 1,
    status_filter_present: true,
    rows: [
      { space_match: true, status_match: true },
      { space_match: true, status_match: false },
      { space_match: false, status_match: true },
    ],
  }), { action: "ok", indices: [0] });
  assert.deepEqual(call({
    phase: "transition", space_len: 1, expect_code: 0,
    target_code: 1, edit_present: false,
    rows: [{ match: false, status_code: 0 }],
  }), { action: "raise_missing" });
  assert.deepEqual(call({
    phase: "transition", space_len: 1, expect_code: 0,
    target_code: 1, edit_present: false,
    rows: [{ match: true, status_code: 1 }],
  }), { action: "raise_status", index: 0 });
  assert.deepEqual(call({
    phase: "transition", space_len: 1, expect_code: 0,
    target_code: 2, edit_present: true,
    rows: [
      { match: true, status_code: 0 },
      { match: true, status_code: 1 },
    ],
  }), {
    action: "transition", index: 0,
    target_status: "rejected", apply_edit: true,
    edit_len: 4000,
  });
});

test("send gate old order; send row gate", () => {
  assert.deepEqual(call({
    phase: "send_gate", sender_present: false, space_len: 0,
  }), { action: "raise_no_sender" });
  assert.deepEqual(call({
    phase: "send_gate", sender_present: true, space_len: 0,
  }), { action: "raise_space" });
  assert.deepEqual(call({
    phase: "send_row",
    rows: [{ match: true, status_code: 0 }],
  }), { action: "raise_not_approved", index: 0 });
  assert.deepEqual(call({
    phase: "send_row",
    rows: [{ match: true, status_code: 1 }],
  }), { action: "send", index: 0 });
});

test("space mismatch refused", () => {
  assert.throws(
    () => call({
      phase: "space", space_len: 1,
      support_draft_space_id: "other",
    }),
    SupportDraftCoreError);
});
