import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSolutionCli } from "./solution-cli-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchSolutionCli({ space_id: "global_legacy", method, params });
}

const item = (rank: number, extra: Record<string, unknown> = {}) => ({
  category_error: null, category_eq: true,
  name_contains_error: null, name_contains: false,
  desc_contains_error: null, desc_contains: false,
  tags_contains_error: null, tags_contains: false,
  sort_error: null, name_kind: "str", name_rank: rank, name_num: null,
  ...extra,
});

test("list filter search sort slice", () => {
  const verdict = call("list", {
    category_truthy: true, category_truthy_error: null,
    search_truthy: true, search_truthy_error: null,
    search_lower_error: null,
    items: [
      item(1, { name_contains: true }),
      item(0, { tags_contains: true }),
      item(2, { category_eq: false, name_contains: true }),
      item(3),
    ],
    offset_index: "0", offset_index_error: null,
    sum_index: "1", sum_index_error: null, add_error: null,
  });
  assert.equal(verdict.error, null);
  assert.equal(verdict.total, 2);
  assert.deepEqual(verdict.indices, [1]);
});

test("list negative slice and slice type error", () => {
  const base = {
    category_truthy: false, category_truthy_error: null,
    search_truthy: false, search_truthy_error: null,
    search_lower_error: null,
    items: [item(0), item(1), item(2)],
    offset_index_error: null, sum_index_error: null, add_error: null,
  };
  assert.deepEqual(
    call("list", { ...base, offset_index: "-2", sum_index: "2" }).indices,
    [1]);
  assert.equal(
    call("list", { ...base, offset_index: null,
      offset_index_error: "TypeError", sum_index: null,
      sum_index_error: "TypeError" }).error,
    "TypeError");
});

test("gates deploy configure metrics status uptime", () => {
  assert.equal(call("info", {
    lookup_error: null, present: false, truthy: false,
    truthy_error: null,
  }).error, "solution_not_found");
  assert.equal(call("deploy", {
    contains_error: null, contains: true,
    config_truthy: false, config_truthy_error: null,
  }).use_config, false);
  assert.equal(call("configure", {
    lookup_error: null, present: true, truthy: true,
    truthy_error: null,
  }).status, "updating");
  assert.equal(call("metrics", {
    lookup_error: null, present: true, truthy: true,
    truthy_error: null, tasks_error: null, satisfaction_error: null,
  }).error, null);
  const status = call("status", {
    lookup_error: null, present: true, truthy: true,
    truthy_error: null, uptime_kind: "delta",
    uptime_delta: { kind: "float", value: "2.675" },
    uptime_error: null,
  });
  assert.deepEqual(status.uptime_seconds,
    { kind: "float", value: "2.67" });
  const none = call("status", {
    lookup_error: null, present: true, truthy: true,
    truthy_error: null, uptime_kind: "none",
    uptime_delta: null, uptime_error: null,
  });
  assert.equal(none.uptime_seconds, null);
});

test("space guard refuses mismatch", () => {
  assert.throws(
    () => call("info", { space_id: "other" }),
    /space/);
});
