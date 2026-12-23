import assert from "node:assert/strict";
import test from "node:test";
import {
  dispatchSkillLibrary,
} from "./skill-library-judgement.ts";

function call(params: Record<string, unknown>, space = "global_legacy") {
  return dispatchSkillLibrary({
    space_id: space, method: "skill_library", params,
  });
}

test("display category slot selection", () => {
  assert.equal(call({
    phase: "display_category",
    category_nonempty: true, caps_present: null,
  }).slot, "category");
  assert.equal(call({
    phase: "display_category",
    category_nonempty: false, caps_present: true,
  }).slot, "capability");
  assert.equal(call({
    phase: "display_category",
    category_nonempty: false, caps_present: false,
  }).slot, "general");
});

test("filter inclusion short-circuits tier, category, keyword", () => {
  const verdict = call({
    phase: "filter",
    want_tier: true, want_cat: true, needle: true,
    rows: [
      { tier_match: false },
      {
        tier_match: true, category_nonempty: true,
        caps_present: null, category_eq: false,
      },
      {
        tier_match: true, category_nonempty: false,
        caps_present: true, cap_eq: true, needle_match: false,
      },
      {
        tier_match: true, category_nonempty: false,
        caps_present: false, general_eq: true, needle_match: true,
      },
    ],
  });
  assert.deepEqual(verdict.include, [false, false, false, true]);
  const open = call({
    phase: "filter",
    want_tier: false, want_cat: false, needle: false,
    rows: [{}, {}],
  });
  assert.deepEqual(open.include, [true, true]);
});

test("category aggregation keeps double-probe semantics", () => {
  const verdict = call({
    phase: "categories",
    ranks: [1, 0, 2],
    rows: [
      {
        first: {
          category_nonempty: true, caps_present: null,
          category_id: 0, cap_id: -1, general_id: 2,
        },
        second: {
          category_nonempty: true, caps_present: null,
          category_id: 0, cap_id: -1, general_id: 2,
        },
      },
      {
        first: {
          category_nonempty: false, caps_present: true,
          category_id: 2, cap_id: 1, general_id: 2,
        },
        second: {
          category_nonempty: false, caps_present: false,
          category_id: 2, cap_id: -1, general_id: 2,
        },
      },
    ],
  });
  // Row 2: get key is capability id 1 (count 0), assignment
  // key is general id 2, so general gets 1 and id 1 vanishes.
  assert.deepEqual(verdict.categories, [
    { id: 0, count: 1 },
    { id: 2, count: 1 },
  ]);
});

test("version segment comparison zero-pads", () => {
  assert.equal(call({
    phase: "compare_versions",
    left: ["1", "2"], right: ["1", "2", "0"],
  }).cmp, 0);
  assert.equal(call({
    phase: "compare_versions",
    left: ["1", "10"], right: ["1", "9", "9"],
  }).cmp, 1);
  assert.equal(call({
    phase: "compare_versions",
    left: ["01", "002"], right: ["1", "2"],
  }).cmp, 0);
  assert.equal(call({
    phase: "compare_versions", left: null, right: ["1"],
  }).cmp, null);
});

test("catalog merge last record wins and update status", () => {
  const verdict = call({
    phase: "catalog",
    record_name_ids: [0, 1, 0],
    rows: [
      { name_id: 0, left: ["1", "0"], right: ["2", "0"] },
      { name_id: 1, left: ["3"], right: ["3", "0"] },
      { name_id: 2 },
      { name_id: 1, left: null, right: ["3"] },
    ],
  });
  assert.deepEqual(verdict.rows, [
    { record_index: 2, update_status: "update_available" },
    { record_index: 1, update_status: "current" },
    { record_index: -1, update_status: "not_installed" },
    { record_index: 1, update_status: "unknown" },
  ]);
});

test("space guard and bad facts fail closed", () => {
  assert.throws(
    () => call({ phase: "display_category" }, ""),
    /space_id is required/,
  );
  assert.throws(
    () => call({
      phase: "display_category",
      category_nonempty: false, caps_present: null,
    }),
    /caps_present fact missing/,
  );
  assert.throws(
    () => dispatchSkillLibrary({
      space_id: "global_legacy", method: "skill_library",
      params: { phase: "filter", space_id: "other" },
    }),
    /does not match envelope/,
  );
});
