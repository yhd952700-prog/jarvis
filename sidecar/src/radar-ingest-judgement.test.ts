import assert from "node:assert/strict";
import test from "node:test";

import { dispatchRadarIngest } from "./radar-ingest-judgement.ts";

function call(params: Record<string, unknown>, method = "validate") {
  return dispatchRadarIngest({
    space_id: "sp-a", method, params,
  });
}

const head = (extra: Record<string, unknown> = {}) => ({
  space_error: null, space_nonempty: true,
  kind_error: null, kind_match: 0,
  label_error: null, label_nonempty: true,
  favorable_error: null, favorable_match: 1,
  series_list_error: null, series_length: 3,
  sample_error: null, sample_valid: true, float_error: null,
  intervals_list_error: null, intervals_length: 1,
  intervals: [{
    is_dict: true, get_error: null, parse_error: null,
    parse_valid: true, compare_error: null,
    end_after_start: true, label_error: null,
  }],
  target_error: null, target_nonempty: true,
  ...extra,
});

test("valid series schedule file task verdicts", () => {
  assert.equal(call(head()).code, null);
  assert.equal(call(head({ kind_match: 3 })).code, null);
  assert.equal(call(head({ kind_match: 2 })).code, null);
  assert.equal(call(head({ kind_match: 4 })).code, null);
});

test("head codes in old order", () => {
  assert.equal(
    call(head({ space_nonempty: false, kind_match: -1 })).code,
    "space_empty");
  assert.equal(
    call(head({ kind_match: -1, label_nonempty: false })).code,
    "unknown_kind");
  assert.equal(
    call(head({ label_nonempty: false, favorable_match: -1 })).code,
    "label_empty");
  assert.equal(call(head({ favorable_match: -1 })).code,
    "bad_favorable");
  assert.equal(
    call(head({ space_error: "space_error" })).error, "space_error");
});

test("branch codes and interval row order, space guard", () => {
  assert.equal(call(head({ series_length: 0 })).code, "series_empty");
  assert.equal(call(head({ series_length: 501 })).code,
    "series_too_long");
  assert.equal(call(head({ sample_valid: false })).code,
    "sample_invalid");
  assert.equal(call(head({ kind_match: 3, intervals_length: 0 })).code,
    "intervals_empty");
  assert.equal(call(head({ kind_match: 3, intervals_length: 201 })).code,
    "intervals_too_many");
  const badRow = call(head({
    kind_match: 3,
    intervals: [
      { is_dict: true, get_error: null, parse_error: null,
        parse_valid: true, compare_error: null,
        end_after_start: false, label_error: null },
      { is_dict: false },
    ],
  }));
  assert.equal(badRow.code, "interval_end_not_after_start");
  assert.equal(badRow.index, 0);
  assert.equal(call(head({ kind_match: 2, target_nonempty: false })).code,
    "file_path_empty");
  assert.equal(call(
    { space_error: null, space_nonempty: false },
    "require_space").code, "space_empty");
  assert.throws(() => call({ ...head(), space_id: "other" }), /space/);
});
