import assert from "node:assert/strict";
import test from "node:test";

import { dispatchOfficeLayout } from "./office-layout-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchOfficeLayout({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, any>;
}

const okLayout = {
  is_none: false,
  is_dict: true,
  walk_nodes: [],
  unknown_error: false,
  top_keys: [],
  unknown_order: [],
  unknown_sort_error: false,
  copy_error: false,
  theme_present: false,
  theme_match: false,
  theme_error: false,
  scale_present: false,
  scale_error: false,
  scale_value: null,
  size_error: false,
  size_length: 2,
};

test("layout: none, non-dict and ok", () => {
  assert.equal(judge("layout", { ...okLayout, is_none: true }).outcome, "none");
  assert.equal(
    judge("layout", { ...okLayout, is_dict: false }).outcome,
    "not_object",
  );
  assert.equal(judge("layout", okLayout).outcome, "ok");
});

test("layout: walk order, forbidden before walk error", () => {
  assert.deepEqual(judge("layout", {
    ...okLayout,
    walk_nodes: [
      { forbidden: false, error: false, index: 0 },
      { forbidden: true, error: false, index: 1 },
      { forbidden: false, error: true, index: 2 },
    ],
  }), { outcome: "forbidden", index: 1 });
  assert.deepEqual(judge("layout", {
    ...okLayout,
    walk_nodes: [{ forbidden: false, error: true, index: 0 }],
  }), { outcome: "error", fact: "walk", index: 0 });
});

test("layout: unknown keys, sort error precedence", () => {
  assert.deepEqual(judge("layout", {
    ...okLayout,
    top_keys: [{ known: true, index: 0 }, { known: false, index: 1 }],
    unknown_order: [1],
  }), { outcome: "unknown_keys", order: [1] });
  assert.deepEqual(judge("layout", {
    ...okLayout,
    top_keys: [{ known: false, index: 0 }],
    unknown_sort_error: true,
  }), { outcome: "error", fact: "unknown_sort", index: -1 });
  assert.deepEqual(judge("layout", {
    ...okLayout,
    unknown_error: true,
  }), { outcome: "error", fact: "unknown", index: -1 });
});

test("layout: theme, scale bounds incl nan, size", () => {
  assert.equal(judge("layout", {
    ...okLayout, theme_present: true, theme_match: false,
  }).outcome, "bad_theme");
  assert.equal(judge("layout", {
    ...okLayout, theme_present: true, theme_error: true,
  }).outcome, "error");
  const scale = (value: unknown) => judge("layout", {
    ...okLayout, scale_present: true, scale_value: value,
  }).outcome;
  assert.equal(scale({ kind: "finite", value: 0.7 }), "ok");
  assert.equal(scale({ kind: "finite", value: 1.4 }), "ok");
  assert.equal(scale({ kind: "finite", value: 0.69 }), "bad_scale_range");
  assert.equal(scale({ kind: "finite", value: 1.41 }), "bad_scale_range");
  assert.equal(scale({ kind: "nan" }), "bad_scale_range");
  assert.equal(scale({ kind: "inf", sign: 1 }), "bad_scale_range");
  assert.equal(judge("layout", {
    ...okLayout, scale_present: true, scale_error: true,
  }).outcome, "error");
  assert.equal(judge("layout", {
    ...okLayout, size_length: 16384,
  }).outcome, "ok");
  assert.equal(judge("layout", {
    ...okLayout, size_length: 16385,
  }).outcome, "too_large");
  assert.equal(judge("layout", {
    ...okLayout, size_error: true,
  }).outcome, "error");
});

test("layout: old order theme before scale before size", () => {
  assert.equal(judge("layout", {
    ...okLayout,
    theme_present: true, theme_match: false,
    scale_present: true, scale_error: true, size_error: true,
  }).outcome, "bad_theme");
  assert.deepEqual(judge("layout", {
    ...okLayout,
    copy_error: true, theme_present: true, theme_match: false,
  }), { outcome: "error", fact: "copy", index: -1 });
});

test("template update selection", () => {
  assert.equal(judge("template_update", {
    is_none: true, probe: -1, error: false,
  }).outcome, "none");
  assert.deepEqual(judge("template_update", {
    is_none: false, probe: 1, error: false,
  }), { outcome: "ok", probe: 1 });
  assert.equal(judge("template_update", {
    is_none: false, probe: -1, error: false,
  }).outcome, "unknown_template");
  assert.equal(judge("template_update", {
    is_none: false, probe: -1, error: true,
  }).outcome, "error");
});

test("space guard and unknown method", () => {
  assert.throws(() => dispatchOfficeLayout({
    space_id: "global_legacy",
    method: "layout",
    params: { ...okLayout, office_layout_space_id: "sp-other" },
  }), /space/);
  assert.throws(() => judge("nope", {}), /unknown office layout method/);
});
