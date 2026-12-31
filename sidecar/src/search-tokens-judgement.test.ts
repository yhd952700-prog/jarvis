import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSearchTokens } from "./search-tokens-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchSearchTokens({
    space_id: "global_legacy", method, params,
  });
}

// Class codes: script * 8 + category * 2 + joiner.
// Han letter 10, Hiragana letter 18, Latin letter 2,
// digit 6, dot joiner 1, space 0, mark 4.
test("run boundaries", () => {
  assert.deepEqual(
    call("token_runs", { phase: "runs", kind: "none",
                         error_source: null }),
    { action: "runs", runs: [] });
  assert.deepEqual(
    call("token_runs", { phase: "runs", kind: "not_str",
                         error_source: null }),
    { action: "refuse_shape" });
  // "ab" word, Han pair bigram, Hiragana splits off,
  // "3.14" keeps the dot joiner in the tail.
  assert.deepEqual(
    call("token_runs", { phase: "runs", kind: "ok",
      codes: [2, 2, 0, 10, 10, 18, 0, 6, 1, 6, 6],
      error_source: null }),
    { action: "runs", runs: [[0, 2, false], [3, 5, true],
                             [5, 6, true], [7, 11, false]] });
  // A word never swallows an adjacent bigram char,
  // and a mark cannot start a word.
  assert.deepEqual(
    call("token_runs", { phase: "runs", kind: "ok",
      codes: [2, 10, 4, 2], error_source: null }),
    { action: "runs", runs: [[0, 1, false], [1, 2, true],
                             [3, 4, false]] });
});

test("expand verdicts", () => {
  assert.deepEqual(
    call("expand_run", { phase: "expand", bigram_truthy: false,
                         lowered_length: null, error_source: null }),
    { action: "single" });
  assert.deepEqual(
    call("expand_run", { phase: "expand", bigram_truthy: true,
                         lowered_length: 1, error_source: null }),
    { action: "single" });
  assert.deepEqual(
    call("expand_run", { phase: "expand", bigram_truthy: true,
                         lowered_length: 0, error_source: null }),
    { action: "bigrams", count: 0 });
  assert.deepEqual(
    call("expand_run", { phase: "expand", bigram_truthy: true,
                         lowered_length: 4, error_source: null }),
    { action: "bigrams", count: 3 });
});

test("query limit and dedupe", () => {
  assert.deepEqual(
    call("query_terms", { phase: "max_terms", kind: "bool",
                          lt_one: false, error_source: null }),
    { action: "refuse_shape" });
  assert.deepEqual(
    call("query_terms", { phase: "max_terms", kind: "int",
                          lt_one: true, error_source: null }),
    { action: "refuse_shape" });
  assert.deepEqual(
    call("query_terms", { phase: "dedupe", truthy: true,
      eq_any: true, kept_count: 1, max_terms: "3",
      error_source: null }),
    { action: "skip" });
  assert.deepEqual(
    call("query_terms", { phase: "dedupe", truthy: true,
      eq_any: false, kept_count: 2, max_terms: "3",
      error_source: null }),
    { action: "keep_break" });
  assert.deepEqual(
    call("query_terms", { phase: "dedupe", truthy: true,
      eq_any: false, kept_count: 1,
      max_terms: "999999999999999999999",
      error_source: null }),
    { action: "keep" });
});

test("probe errors and space guard", () => {
  assert.deepEqual(
    call("token_runs", { phase: "runs", kind: "ok", codes: [],
                         error_source: "runs_probe" }),
    { action: "raise", source: "runs_probe" });
  assert.throws(
    () => dispatchSearchTokens({
      space_id: "global_legacy", method: "token_runs",
      params: { phase: "runs", kind: "ok", codes: [],
                space_id: "other", error_source: null },
    }),
    /payload space does not match/);
});
