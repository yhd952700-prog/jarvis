import assert from "node:assert/strict";
import test from "node:test";

import { dispatchBrand } from "./brand-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchBrand({
    space_id: "global_legacy",
    method: "brand_judgement",
    params,
  });
}

function classes(text: string): number[] {
  return [...text].map((ch) => (/\s/u.test(ch) ? 1 : 0));
}

test("load settings selection", () => {
  assert.deepEqual(
    call({ phase: "load_settings", error_kind: 0, is_dict: true }),
    { action: "use" },
  );
  assert.deepEqual(
    call({ phase: "load_settings", error_kind: 0, is_dict: false }),
    { action: "empty" },
  );
  for (const kind of [1, 2]) {
    assert.deepEqual(
      call({ phase: "load_settings", error_kind: kind, is_dict: true }),
      { action: "empty" },
    );
  }
  assert.deepEqual(
    call({ phase: "load_settings", error_kind: 3, is_dict: false }),
    { action: "raise", source: "load_probe" },
  );
});

test("clean name collapse segments and caps", () => {
  assert.deepEqual(
    call({
      phase: "clean_name",
      is_str: true,
      classes: classes("  Ah   Qiang "),
      max_len: { kind: "int", value: 80 },
    }),
    { action: "clean", segments: [[2, 4], [-1, -1], [7, 12]] },
  );
  assert.deepEqual(
    call({
      phase: "clean_name",
      is_str: true,
      classes: classes("   "),
      max_len: { kind: "int", value: 40 },
    }),
    { action: "empty" },
  );
  assert.deepEqual(
    call({
      phase: "clean_name",
      is_str: false,
      classes: [],
      max_len: { kind: "int", value: 40 },
    }),
    { action: "not_text" },
  );
  assert.deepEqual(
    call({
      phase: "clean_name",
      is_str: true,
      classes: classes("abcd"),
      max_len: { kind: "int", value: 3 },
    }),
    { action: "too_long" },
  );
});

test("clean name max_len comparison semantics", () => {
  // float cap: len 4 > 3.5 is too long, len 4 > 4.0 is not.
  assert.deepEqual(
    call({
      phase: "clean_name",
      is_str: true,
      classes: classes("abcd"),
      max_len: { kind: "float", value: 3.5 },
    }),
    { action: "too_long" },
  );
  assert.equal(
    call({
      phase: "clean_name",
      is_str: true,
      classes: classes("abcd"),
      max_len: { kind: "float", value: 4 },
    }).action,
    "clean",
  );
  // NaN cap never exceeds; +inf never exceeds; -inf always exceeds.
  for (const kind of ["nan", "pos_inf"]) {
    assert.equal(
      call({
        phase: "clean_name",
        is_str: true,
        classes: classes("abcd"),
        max_len: { kind },
      }).action,
      "clean",
    );
  }
  assert.deepEqual(
    call({
      phase: "clean_name",
      is_str: true,
      classes: classes("abcd"),
      max_len: { kind: "neg_inf" },
    }),
    { action: "too_long" },
  );
  // Non-numeric cap raises only after the empty check (old order).
  assert.deepEqual(
    call({
      phase: "clean_name",
      is_str: true,
      classes: classes("abcd"),
      max_len: { kind: "other" },
    }),
    { action: "raise", source: "max_len_probe" },
  );
  assert.deepEqual(
    call({
      phase: "clean_name",
      is_str: true,
      classes: classes("  "),
      max_len: { kind: "other" },
    }),
    { action: "empty" },
  );
});

test("resolve brand source customized lockup selection", () => {
  assert.deepEqual(
    call({
      phase: "resolve",
      zh: { truthy: true },
      en: { truthy: false },
      customized: { truthy: true },
      eq: { eq: false },
    }),
    {
      action: "resolved",
      zh_custom: true,
      en_custom: false,
      customized: true,
      lockup_single: false,
    },
  );
  assert.deepEqual(
    call({
      phase: "resolve",
      zh: { truthy: false },
      en: { truthy: false },
      customized: { truthy: false },
      eq: { eq: true },
    }),
    {
      action: "resolved",
      zh_custom: false,
      en_custom: false,
      customized: false,
      lockup_single: true,
    },
  );
});

test("resolve brand probe error order", () => {
  const base = {
    phase: "resolve",
    zh: { truthy: true },
    en: { truthy: true },
    customized: { truthy: true },
    eq: { eq: false },
  };
  assert.deepEqual(
    call({ ...base, zh: { error: "zh_get" }, en: { error: "en_get" } }),
    { action: "raise", source: "zh_get" },
  );
  assert.deepEqual(
    call({
      ...base,
      zh: { truthy: true, str_error: "zh_str" },
      en: { error: "en_get" },
    }),
    { action: "raise", source: "zh_str" },
  );
  assert.deepEqual(
    call({ ...base, en: { truthy: true, str_error: "en_str" } }),
    { action: "raise", source: "en_str" },
  );
  assert.deepEqual(
    call({ ...base, customized: { error: "customized_probe" } }),
    { action: "raise", source: "customized_probe" },
  );
  assert.deepEqual(
    call({ ...base, eq: { error: "eq_probe" } }),
    { action: "raise", source: "eq_probe" },
  );
});

test("set name english choice selection", () => {
  assert.deepEqual(
    call({ phase: "set_en_choice", is_none: true }),
    { action: "use_zh" },
  );
  assert.deepEqual(
    call({ phase: "set_en_choice", is_none: false, truthy: false }),
    { action: "use_zh" },
  );
  assert.deepEqual(
    call({ phase: "set_en_choice", is_none: false, truthy: true }),
    { action: "clean_en" },
  );
  assert.deepEqual(
    call({ phase: "set_en_choice", is_none: false, error: "en_probe" }),
    { action: "raise", source: "en_probe" },
  );
});

test("space guard and unknown phase fail closed", () => {
  assert.throws(
    () =>
      dispatchBrand({
        space_id: "global_legacy",
        method: "brand_judgement",
        params: { phase: "resolve", space_id: "other_space" },
      }),
    /space/,
  );
  assert.throws(
    () =>
      dispatchBrand({
        space_id: "global_legacy",
        method: "brand_judgement",
        params: { phase: "resolve", brand_space_id: "other_space" },
      }),
    /space/,
  );
  assert.throws(() => call({ phase: "nope" }), /unknown brand phase/);
  assert.throws(
    () =>
      dispatchBrand({
        space_id: "",
        method: "brand_judgement",
        params: { phase: "resolve" },
      }),
    /space_id is required/,
  );
  assert.throws(
    () =>
      dispatchBrand({
        space_id: "global_legacy",
        method: "other",
        params: { phase: "resolve" },
      }),
    /unknown brand method/,
  );
});
