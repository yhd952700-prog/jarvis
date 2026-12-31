import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSkillFrontmatter } from "./skill-frontmatter-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchSkillFrontmatter({
    space_id: "global_legacy",
    method: "skill_frontmatter_judgement",
    params,
  });
}

// First-line character-class runs: 1=dash, 2=space/tab, 0=other.
function runs(text: string): [number, number][] {
  const out: [number, number][] = [];
  for (const ch of text) {
    const cls = ch === "-" ? 1 : ch === " " || ch === "\t" ? 2 : 0;
    if (out.length && out[out.length - 1][0] === cls) {
      out[out.length - 1][1] += 1;
    } else {
      out.push([cls, 1]);
    }
  }
  return out;
}

function boundary(text: string, extra: Record<string, unknown> = {}) {
  const all = runs(text);
  return call({
    phase: "boundary",
    is_str: true,
    runs: all.slice(0, 4),
    runs_capped: all.length > 4,
    ...extra,
  });
}

test("boundary: exactly three dashes then blanks only", () => {
  assert.deepEqual(boundary("---"), { action: "proceed" });
  assert.deepEqual(boundary("---  \t"), { action: "proceed" });
  assert.deepEqual(boundary("--"), { action: "none" });
  assert.deepEqual(boundary("----"), { action: "none" });
  assert.deepEqual(boundary("--- x"), { action: "none" });
  assert.deepEqual(boundary(" ---"), { action: "none" });
  assert.deepEqual(boundary(""), { action: "none" });
  assert.deepEqual(boundary("---\u00a0"), { action: "none" });
  assert.deepEqual(boundary("- - -"), { action: "none" });
});

test("boundary: non-str and probe errors", () => {
  assert.deepEqual(call({ phase: "boundary", is_str: false }), {
    action: "not_text",
  });
  assert.deepEqual(
    boundary("---", { error_source: "lstrip_probe" }),
    { action: "raise", source: "lstrip_probe" },
  );
});

test("classify: split failure mapping", () => {
  assert.deepEqual(
    call({ phase: "classify", split_error_kind: 1 }),
    { action: "none" },
  );
  assert.deepEqual(
    call({ phase: "classify", split_error_kind: 2 }),
    { action: "raise", source: "split_probe" },
  );
  assert.deepEqual(
    call({
      phase: "classify",
      split_error_kind: 0,
      strip_error: "strip_probe",
    }),
    { action: "raise", source: "strip_probe" },
  );
});

test("classify: load outcomes and status selection", () => {
  const base = { phase: "classify", split_error_kind: 0 };
  assert.deepEqual(call({ ...base, load_error_kind: 1 }), {
    action: "error",
    error_source: "load_value_error",
  });
  assert.deepEqual(call({ ...base, load_error_kind: 2 }), {
    action: "error",
    error_source: "yaml_error",
  });
  assert.deepEqual(call({ ...base, load_error_kind: 3 }), {
    action: "raise",
    source: "load_probe",
  });
  assert.deepEqual(
    call({ ...base, load_error_kind: 0, data_is_none: true }),
    { action: "empty" },
  );
  assert.deepEqual(
    call({
      ...base,
      load_error_kind: 0,
      data_is_none: false,
      data_is_dict: false,
    }),
    { action: "error", error_source: "not_mapping" },
  );
  assert.deepEqual(
    call({
      ...base,
      load_error_kind: 0,
      data_is_none: false,
      data_is_dict: true,
    }),
    { action: "ok" },
  );
  assert.deepEqual(
    call({
      ...base,
      load_error_kind: 0,
      data_is_none: false,
      data_is_dict: true,
      convert_error: "convert_probe",
    }),
    { action: "raise", source: "convert_probe" },
  );
});

test("space guard and unknown phase/method refuse", () => {
  assert.throws(
    () =>
      dispatchSkillFrontmatter({
        space_id: "global_legacy",
        method: "skill_frontmatter_judgement",
        params: { phase: "boundary", space_id: "other" },
      }),
    /space/,
  );
  assert.throws(() => call({ phase: "nope" }), /unknown skill frontmatter phase/);
  assert.throws(
    () =>
      dispatchSkillFrontmatter({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    /unknown skill frontmatter method/,
  );
  assert.throws(
    () =>
      dispatchSkillFrontmatter({
        space_id: "",
        method: "skill_frontmatter_judgement",
        params: {},
      }),
    /space_id is required/,
  );
});
