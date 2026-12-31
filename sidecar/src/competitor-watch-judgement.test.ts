import assert from "node:assert/strict";
import test from "node:test";

import {
  CompetitorWatchCoreError,
  dispatchCompetitorWatch,
} from "./competitor-watch-judgement.ts";

function call(params: Record<string, unknown> = {},
              space = "s1") {
  return dispatchCompetitorWatch({
    space_id: space,
    method: "competitor_watch",
    params,
  });
}

test("space and name gates", () => {
  assert.deepEqual(call({ phase: "space", empty: true }),
    { action: "refuse_space" });
  assert.deepEqual(call({ phase: "space", empty: false }),
    { action: "ok" });
  assert.deepEqual(
    call({ phase: "name", empty: true }),
    { action: "refuse_name" });
  assert.deepEqual(
    call({ phase: "name", empty: false }),
    { action: "ok", limit: 120 });
});

test("url gates in legacy order", () => {
  const base = {
    phase: "url", scheme_https: true, host_nonempty: true,
    has_username: false, has_password: false,
    host_localhost: false, host_dot_local: false,
    ip_parsed: false, ip_global: false,
    ecommerce: false,
  };
  assert.deepEqual(call(base, "global_legacy"),
    { action: "ok" });
  assert.deepEqual(
    call({ ...base, scheme_https: false,
           has_username: true }, "global_legacy"),
    { action: "refuse_https" });
  assert.deepEqual(
    call({ ...base, has_password: true,
           ecommerce: true }, "global_legacy"),
    { action: "refuse_credentials" });
  assert.deepEqual(
    call({ ...base, host_dot_local: true,
           ip_parsed: true }, "global_legacy"),
    { action: "refuse_local" });
  assert.deepEqual(
    call({ ...base, ip_parsed: true, ip_global: false,
           ecommerce: true }, "global_legacy"),
    { action: "refuse_private" });
  assert.deepEqual(
    call({ ...base, ecommerce: true }, "global_legacy"),
    { action: "refuse_ecommerce" });
});

test("cap counts only own-space dict rows", () => {
  const rows = Array.from({ length: 100 }, () => ({
    is_dict: true, space_equal: true,
  }));
  rows.push({ is_dict: true, space_equal: false });
  rows.push({ is_dict: false, space_equal: false });
  assert.deepEqual(call({ phase: "cap", rows }),
    { action: "refuse_cap" });
  assert.deepEqual(call({ phase: "cap", rows: rows.slice(1) }),
    { action: "ok" });
});

test("find selects first full match or refuses", () => {
  const rows = [
    { is_dict: true, id_equal: true, space_equal: false },
    { is_dict: false, id_equal: false, space_equal: false },
    { is_dict: true, id_equal: true, space_equal: true },
  ];
  assert.deepEqual(call({ phase: "find", rows }),
    { action: "ok", index: 2 });
  assert.deepEqual(call({ phase: "find", rows: rows.slice(0, 2) }),
    { action: "refuse_find" });
});

test("snapshot size and diff selection", () => {
  assert.deepEqual(
    call({ phase: "snapshot_size", length: 200001 }),
    { action: "refuse_size" });
  assert.deepEqual(
    call({ phase: "snapshot_size", length: 200000 }),
    { action: "ok" });
  const diff = call({
    phase: "snapshot_diff",
    first: false, hash_not_equal: true,
    line_in_old: [true, false, false],
    old_in_new: [true, false],
  });
  assert.deepEqual(diff, {
    action: "ok", changed: true, first: false,
    added_indices: [1, 2], removed_indices: [1],
    store_limit: 2000,
  });
  const same = call({
    phase: "snapshot_diff",
    first: false, hash_not_equal: false,
    line_in_old: [false], old_in_new: [false],
  });
  assert.deepEqual(same, {
    action: "ok", changed: false, first: false,
    added_indices: [], removed_indices: [],
    store_limit: 2000,
  });
});

test("list selection and space guard fail closed", () => {
  const rows = [
    { is_dict: true, space_equal: true,
      snapshot_present: true },
    { is_dict: true, space_equal: false,
      snapshot_present: false },
    { is_dict: false, space_equal: false,
      snapshot_present: false },
    { is_dict: true, space_equal: true,
      snapshot_present: false },
  ];
  assert.deepEqual(call({ phase: "list", rows }), {
    action: "ok", indices: [0, 3],
    has_snapshot: [true, false],
  });
  assert.throws(
    () => call({ phase: "space", empty: false,
                 space_id: "other" }),
    CompetitorWatchCoreError);
  assert.throws(
    () => dispatchCompetitorWatch({
      space_id: "s1", method: "nope",
      params: { phase: "space", empty: false },
    }),
    CompetitorWatchCoreError);
  assert.throws(
    () => call({ phase: "space", empty: false }, ""),
    CompetitorWatchCoreError);
});
