import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchCorrectionRules,
} from "./correction-rules-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchCorrectionRules({
    space_id: "global_legacy",
    method: "correction_rules",
    params,
  });
}

const NO_ALIAS = [false, false, false, false, false, false, false];

function scopeFact(alias: boolean, length: number) {
  return {
    eq_lower: alias
      ? [true, false, false, false, false, false, false]
      : NO_ALIAS,
    eq_raw: NO_ALIAS,
    length,
  };
}

test("scope alias and bot limit", () => {
  assert.deepEqual(
    call({ phase: "scope", ...scopeFact(true, 0) }),
    { action: "ok", scope_kind: "global" });
  assert.deepEqual(
    call({ phase: "scope", ...scopeFact(false, 5) }),
    { action: "ok", scope_kind: "bot" });
  assert.deepEqual(
    call({ phase: "scope", ...scopeFact(false, 129) }),
    { action: "refuse_bot_long" });
  assert.deepEqual(
    call({ phase: "scope", ...scopeFact(true, 500) }),
    { action: "ok", scope_kind: "global" });
});

test("content gate and truncation limits", () => {
  assert.deepEqual(
    call({ phase: "content", empty: true, length: 0 }),
    { action: "refuse_content_empty" });
  assert.deepEqual(
    call({ phase: "content", empty: false, length: 2001 }),
    { action: "refuse_content_long" });
  assert.deepEqual(
    call({ phase: "content", empty: false, length: 2000 }),
    { action: "ok" });
  assert.deepEqual(
    call({ phase: "add_tail", source_length: 900 }),
    { action: "ok", source_keep: 500 });
  assert.deepEqual(
    call({ phase: "revoke_tail", reason_length: 12 }),
    { action: "ok", reason_keep: 12 });
});

test("disk row normalisation", () => {
  const row = {
    is_dict: true, id_empty: false, content_empty: false,
    ...scopeFact(false, 5), status_eq: [false, false],
    source_length: 600, history_list: false,
  };
  assert.deepEqual(
    call({
      phase: "normalise_rows",
      rows: [
        row,
        { ...row, id_empty: true },
        { ...row, ...scopeFact(false, 129) },
        { ...row, status_eq: [false, true] },
      ],
    }),
    {
      action: "ok",
      rows: [
        {
          keep: true, scope_kind: "bot", status: "active",
          source_keep: 500, history_list: false,
        },
        { keep: false },
        { keep: false },
        {
          keep: true, scope_kind: "bot", status: "revoked",
          source_keep: 500, history_list: false,
        },
      ],
    });
});

test("list effective order and revoked filter", () => {
  const rows = [
    { bot_global: false, bot_eq_target: true, status_active: true },
    { bot_global: true, bot_eq_target: false, status_active: true },
    { bot_global: false, bot_eq_target: false, status_active: true },
    { bot_global: true, bot_eq_target: false, status_active: false },
  ];
  assert.deepEqual(
    call({
      phase: "list", effective_present: true, bot_present: false,
      scope: scopeFact(false, 5), include_revoked: false, rows,
    }),
    { action: "ok", indices: [1, 0], scope_kind: "bot" });
  assert.deepEqual(
    call({
      phase: "list", effective_present: false, bot_present: true,
      scope: scopeFact(true, 1), include_revoked: true, rows,
    }),
    { action: "ok", indices: [1, 3], scope_kind: "global" });
  assert.deepEqual(
    call({
      phase: "list", effective_present: true, bot_present: true,
      scope: scopeFact(false, 129), include_revoked: false, rows,
    }),
    { action: "refuse_bot_long" });
});

test("find, revoke and block", () => {
  assert.deepEqual(
    call({ phase: "find", matches: [false, true, true] }),
    { action: "found", index: 1 });
  assert.deepEqual(
    call({ phase: "find", matches: [false] }),
    { action: "missing" });
  assert.deepEqual(
    call({ phase: "revoke_gate", empty: true }),
    { action: "refuse_missing_id" });
  assert.deepEqual(
    call({
      phase: "revoke_find", matches: [true],
      revoked: [true], history_lens: [3],
    }),
    { action: "idempotent", index: 0 });
  assert.deepEqual(
    call({
      phase: "revoke_find", matches: [false, true],
      revoked: [false, false], history_lens: [0, 60],
    }),
    { action: "ok", index: 1, history_drop: 11 });
  assert.deepEqual(
    call({
      phase: "revoke_find", matches: [false],
      revoked: [false], history_lens: [0],
    }),
    { action: "refuse_missing" });
  assert.deepEqual(
    call({ phase: "block", globals: [true, false] }),
    { action: "ok", empty: false, tags: ["global", "bot"] });
  assert.deepEqual(
    call({ phase: "block", globals: [] }),
    { action: "ok", empty: true, tags: [] });
});

test("space claim mismatch and unknown phase refused", () => {
  assert.throws(
    () => call({
      phase: "scope", ...scopeFact(true, 0),
      correction_rules_space_id: "other",
    }),
    /payload space does not match/);
  assert.throws(
    () => call({ phase: "nope" }),
    /unknown correction rules phase/);
  assert.throws(
    () => dispatchCorrectionRules({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    /unknown correction rules method/);
});
