import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSuggestC } from "./suggest-c-judgement.ts";

function call(params: Record<string, unknown>, method: string) {
  return dispatchSuggestC({ space_id: "global_legacy", method, params });
}

test("bundle verify problems order and counts", () => {
  const out = call({
    bad_zip: false, member_count: 3, unsafe: [false, true, false],
    manifest_state: "ok", manifest_truthy: true, format_ok: false,
    manifest_error: null, checksums_error: null,
    checksums: [
      { present: true, match: true, read_error: false },
      { present: false, match: false, read_error: false },
      { present: true, match: false, read_error: false },
    ],
    import_supported_error: false,
    import_supported_keys: ["memories", "bots"],
  }, "bundle_verify");
  assert.equal(out.ok, false);
  assert.deepEqual(out.problems, [
    { code: "unsafe_member", index: 1 },
    { code: "format" },
    { code: "checksum_missing", index: 1 },
    { code: "checksum_mismatch", index: 2 },
  ]);
  assert.equal(out.verified_members, 1);
  assert.deepEqual(out.import_supported, ["bots", "memories"]);
  const bad = call({ bad_zip: true }, "bundle_verify");
  assert.deepEqual(bad.problems, [{ code: "bad_zip" }]);
  assert.equal(bad.members, 0);
});

test("plugin scaffold slug and validate problems", () => {
  const slug = call({
    name_error: false,
    chars: [
      { alnum: true, dash: false, underscore: false, error: false },
      { alnum: false, dash: false, underscore: false, error: false },
      { alnum: false, dash: false, underscore: true, error: false },
    ],
  }, "plugin_scaffold");
  assert.deepEqual(slug.actions, ["keep", "dash", "keep"]);
  assert.equal(slug.fallback, false);
  const empty = call({ name_error: false, chars: [] }, "plugin_scaffold");
  assert.equal(empty.fallback, true);
  const val = call({
    fields: [
      { error: false, present: true },
      { error: false, present: false },
      { error: false, present: true },
    ],
    manifest_state: "skill_error", tests_error: false,
    tests_present: false,
  }, "plugin_validate");
  assert.deepEqual(val.problems, [
    { code: "missing_field", index: 1 },
    { code: "manifest_error" },
    { code: "missing_tests" },
  ]);
  assert.equal(val.ok, false);
});

test("email meta and calendar conflicts selection", () => {
  const meta = call({
    message_error: false, attachments_error: false,
    items: [
      { is_dict: true, filename_truthy: true, error: null,
        filename_len: 250, mime_truthy: false,
        mime_type_truthy: true, size_truthy: true, size: "3" },
      { is_dict: false, filename_truthy: false, error: null,
        filename_len: 0, mime_truthy: false,
        mime_type_truthy: false, size_truthy: false, size: "0" },
    ],
  }, "email_meta");
  assert.deepEqual(meta.selected, [
    { index: 0, filename_take: 200, mime_source: "mime_type",
      size: "3" },
  ]);
  const cal = call({
    end_truthy: true, end_error: false,
    events: [
      { start_none: false, error: null, cmp1: true, cmp2: true },
      { start_none: true, error: null, cmp1: false, cmp2: false },
      { start_none: false, error: null, cmp1: true, cmp2: false },
    ],
  }, "calendar_conflicts");
  assert.deepEqual(cal.conflicts, [0]);
});

test("member checksums codepoint sort", () => {
  const out = call({
    sort_error: false, keys: ["b", "a", "\u{10000}", "\ue000"]
      .map((text) => ({ kind: "str", text })),
    hash_errors: [false, false, false, false],
  }, "member_checksums");
  assert.deepEqual(out.order, [1, 0, 3, 2]);
});

test("space guard and unknown method fail closed", () => {
  assert.throws(() => dispatchSuggestC({
    space_id: "global_legacy", method: "bundle_verify",
    params: { space_id: "other" },
  }));
  assert.throws(() => call({}, "nope"));
});
