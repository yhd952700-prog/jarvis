import assert from "node:assert/strict";
import test from "node:test";

import {
  CsvGuardCoreError,
  dispatchCsvGuard,
} from "./csv-guard-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchCsvGuard({
    space_id: "global_legacy",
    method: "csv_guard_judgement",
    params,
  });
}

test("dangerous leading characters prefix a quote", () => {
  for (const code of [61, 43, 45, 64, 9, 13]) {
    assert.deepEqual(call({ value_kind: "str", head_code: code }), {
      action: "prefix_quote",
    });
  }
});

test("safe strings and non-strings pass through", () => {
  for (const code of [null, 32, 39, 47, 58, 65, 97, 0, 10, 0x1f600]) {
    assert.deepEqual(call({ value_kind: "str", head_code: code }), {
      action: "passthrough",
    });
  }
  assert.deepEqual(call({ value_kind: "other" }), {
    action: "passthrough",
  });
});

test("head probe failure is selected for local re-raise", () => {
  assert.deepEqual(
    call({ value_kind: "str", error_source: "head_probe" }),
    { action: "raise", source: "head_probe" },
  );
});

test("space guard and unknown method refuse", () => {
  assert.throws(
    () =>
      dispatchCsvGuard({
        space_id: "global_legacy",
        method: "csv_guard_judgement",
        params: { value_kind: "other", space_id: "space-a" },
      }),
    CsvGuardCoreError,
  );
  assert.throws(
    () =>
      dispatchCsvGuard({
        space_id: "",
        method: "csv_guard_judgement",
        params: { value_kind: "other" },
      }),
    CsvGuardCoreError,
  );
  assert.throws(
    () =>
      dispatchCsvGuard({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    CsvGuardCoreError,
  );
});
