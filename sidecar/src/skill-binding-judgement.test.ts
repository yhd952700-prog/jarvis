import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchSkillBinding,
  SkillBindingCoreError,
} from "./skill-binding-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchSkillBinding({
    space_id: "global_legacy",
    method: "skill_binding",
    params,
  });
}

const matchFacts = {
  target_id_nonempty: true,
  target_name_nonempty: true,
  row_id_nonempty: [true, false, true],
  id_eq: [true, false, false],
  name_eq: [false, true, true],
  row_id_eq_name: [false, false, false],
};

test("target and rename gates", () => {
  assert.deepEqual(
    call({
      phase: "target_gate",
      target_name_nonempty: false,
      target_id_nonempty: false,
    }),
    { action: "ok", empty: true });
  assert.deepEqual(
    call({
      phase: "rename_gate",
      old_nonempty: true, new_nonempty: true,
      old_eq_new: true,
    }),
    { action: "ok", proceed: false });
  assert.deepEqual(
    call({
      phase: "rename_gate",
      old_nonempty: true, new_nonempty: true,
      old_eq_new: false,
    }),
    { action: "ok", proceed: true });
});

test("list_all stable ordering and dict filter", () => {
  assert.deepEqual(
    call({
      phase: "list_all",
      is_dict: [true, false, true, true],
      created_rank: [1, 0, 0, 1],
    }),
    { action: "ok", indices: [2, 0, 3] });
});

test("employees dedup and rank sort", () => {
  assert.deepEqual(
    call({
      phase: "employees_for_skill",
      skill_eq: [true, true, true, false],
      name_nonempty: [true, true, true, true],
      name_code: [0, 1, 0, 2],
      name_rank: [1, 0, 1, 2],
    }),
    { action: "ok", indices: [1, 0] });
});

test("row matching id priority and legacy name", () => {
  assert.deepEqual(
    call({
      phase: "skills_for_employee",
      ...matchFacts,
      skill_nonempty: [true, true, true],
      skill_code: [0, 1, 2],
    }),
    // Row 0 by id, row 1 legacy by name, row 2 has a
    // different id so the name hit does not count.
    { action: "ok", indices: [0, 1] });
  assert.deepEqual(
    call({
      phase: "binding",
      skill_eq: [false, true, true],
      ...matchFacts,
    }),
    { action: "ok", index: 1 });
});

test("bind gate truncation and match backfill", () => {
  assert.deepEqual(
    call({
      phase: "bind_gate",
      employee_id_length: 200, actor_length: 0,
    }),
    {
      action: "ok", employee_id_keep: 128,
      actor_keep: 0, actor_unknown: true,
    });
  assert.deepEqual(
    call({
      phase: "bind_match",
      is_dict: [true, true, true],
      skill_eq: [true, true, true],
      ...matchFacts,
      row_id_empty: [false, true, false],
      clean_id_nonempty: true,
    }),
    { action: "ok", index: 0, backfill_id: false });
});

test("unbind removes all matches, last returned", () => {
  assert.deepEqual(
    call({
      phase: "unbind",
      is_dict: [true, false, true, true],
      skill_eq: [true, true, true, false],
      target_id_nonempty: false,
      target_name_nonempty: true,
      row_id_nonempty: [false, false, false, false],
      id_eq: [false, false, false, false],
      name_eq: [true, true, true, true],
      row_id_eq_name: [false, false, false, false],
    }),
    { action: "ok", keep: [3], removed: 2 });
});

test("remove_skill counts non-dict rows", () => {
  assert.deepEqual(
    call({
      phase: "remove_skill",
      is_dict: [true, false, true],
      skill_eq: [true, false, false],
    }),
    { action: "ok", keep: [2], removed: 2 });
});

test("rename selects casefold hits only", () => {
  assert.deepEqual(
    call({
      phase: "rename",
      old_nonempty: true, new_nonempty: true,
      old_eq_new: false,
      is_dict: [true, false, true],
      name_eq: [true, true, false],
    }),
    { action: "ok", indices: [0] });
});

test("space claim mismatch and bad facts refuse", () => {
  assert.throws(
    () => call({ phase: "list_all", space_id: "other" }),
    SkillBindingCoreError);
  assert.throws(
    () => call({ phase: "nope" }),
    SkillBindingCoreError);
  assert.throws(
    () => dispatchSkillBinding({
      space_id: "", method: "skill_binding", params: {},
    }),
    SkillBindingCoreError);
});
