import assert from "node:assert/strict";
import test from "node:test";

import { dispatchCodeGraph } from "./code-graph-judgement.ts";

function call(params: Record<string, unknown>, method = "space_gate") {
  return dispatchCodeGraph({
    space_id: "sp-a", method, params,
  });
}

test("gates in old order", () => {
  assert.equal(call({
    space_error: null, space_nonempty: false,
  }).code, "space_required");
  assert.equal(call({
    is_file_error: null, is_file: false, read_error: "read_error",
  }, "load_gate").code, "not_built");
  assert.equal(call({
    concept_error: null, concept_nonempty: false,
  }, "concept_gate").code, "concept_required");
  const pre = (extra: Record<string, unknown> = {}) => call({
    root_error: null, root_is_dir: true,
    exe_error: null, exe_present: true,
    space_error: null, space_nonempty: true, ...extra,
  }, "build_preflight");
  assert.equal(pre({ root_is_dir: false, exe_present: false }).code,
    "root_not_dir");
  assert.equal(pre({ exe_present: false, space_nonempty: false }).code,
    "not_installed");
  assert.equal(pre({ space_nonempty: false }).code, "space_required");
  assert.equal(pre().code, null);
});

test("dedupe last wins first position, selections", () => {
  const deduped = call({
    nodes_error: null,
    rows: [
      { index: 0, id_code: 0, error: null },
      { index: 1, id_code: 1, error: null },
      { index: 2, id_code: 0, error: null },
    ],
  }, "nodes_dedupe");
  assert.deepEqual(deduped.indices, [2, 1]);
  const matched = call({
    rows: [
      { index: 0, error: null, label_match: false, id_match: true },
      { index: 1, error: null, label_match: false, id_match: false },
    ],
  }, "match_select");
  assert.deepEqual(matched.indices, [0]);
  const links = call({
    ids_error: null, links_head_error: null, tail_error: null,
    rows: [
      { index: 0, error: null, source_in: false, target_in: true },
      { index: 1, error: null, source_in: false, target_in: false },
    ],
  }, "link_select");
  assert.deepEqual(links.indices, [0]);
  const callers = call({
    ids_error: null,
    rows: [
      { index: 0, error: null, target_in: true, relation_calls: false },
      { index: 1, error: null, target_in: true, relation_calls: true },
    ],
  }, "callers_filter");
  assert.deepEqual(callers.indices, [1]);
});

test("status counts and build outcome", () => {
  const status = (extra: Record<string, unknown> = {}) => call({
    available_error: null, built_error: null, built: true,
    is_file_error: null, is_file: true, read_error: null,
    nodes_error: null, nodes_len: 4,
    links_error: null, links_len: 3, ...extra,
  }, "status_finalize");
  assert.equal(status().include_counts, true);
  assert.equal(status().nodes, 4);
  assert.equal(status({ built: false }).include_counts, false);
  assert.equal(status({ is_file: false }).code, "not_built");
  const outcome = (extra: Record<string, unknown> = {}) => call({
    returncode_error: null, returncode_zero: true,
    graph_file_error: null, graph_is_file: true,
    fallback_error: null, fallback_is_file: false, ...extra,
  }, "build_outcome");
  assert.equal(outcome().outcome, "success");
  assert.equal(outcome({
    returncode_zero: false, fallback_is_file: true,
  }).outcome, "fallback");
  assert.equal(outcome({ graph_is_file: false }).outcome, "fail");
  assert.throws(() => call({
    space_error: null, space_nonempty: true, space_id: "other",
  }), /space/);
});
