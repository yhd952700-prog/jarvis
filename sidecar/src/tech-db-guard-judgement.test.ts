import assert from "node:assert/strict";
import test from "node:test";
import { DbGuardCoreError, dispatchDbGuard }
  from "./tech-db-guard-judgement.ts";

function call(method: string,
  params: Record<string, unknown> = {}) {
  return dispatchDbGuard(
    { space_id: "sp-a", method, params });
}
function facts(over: Record<string, unknown> = {}) {
  return {
    sql_blank: false, multi_statement: false,
    words: ["select", "other"],
    space_blank: false, space_slash: false,
    space_backslash: false, space_dot: false,
    path_contained: true, is_file: true,
    max_rows: 200, timeout_s: 5, ...over,
  };
}

test("query gate accepts and clamps", () => {
  assert.deepEqual(call("query_gate", facts()),
    { cap: 200, timeout_s: 5 });
  assert.deepEqual(call("query_gate",
    facts({ max_rows: 99999, timeout_s: 0 })),
    { cap: 1000, timeout_s: 0.1 });
  assert.deepEqual(call("query_gate",
    facts({ words: ["explain", "query", "plan",
      "select"] })), { cap: 200, timeout_s: 5 });
  assert.deepEqual(call("query_gate",
    facts({ words: ["with", "other", "select"] })),
    { cap: 200, timeout_s: 5 });
});

test("query gate refusal order", () => {
  const reason = (over: Record<string, unknown>) => {
    try {
      call("query_gate", facts(over));
    } catch (e) {
      return (e as DbGuardCoreError).reason;
    }
    return "ok";
  };
  assert.equal(reason({ sql_blank: true }), "sql_empty");
  assert.equal(reason({ multi_statement: true }),
    "multi_statement");
  assert.equal(reason({ words: [] }), "sql_empty");
  assert.equal(reason({ words: ["delete"] }),
    "read_only");
  assert.equal(reason(
    { words: ["select", "drop"] }),
    "forbidden_keyword");
  assert.equal(reason({ words: ["with", "other"] }),
    "with_must_select");
  assert.equal(reason({ space_slash: true }),
    "space_invalid");
  assert.equal(reason({ path_contained: false }),
    "path_escape");
  assert.equal(reason({ is_file: false }), "db_missing");
  // SQL gate beats space gate (old order).
  assert.equal(reason(
    { words: ["delete"], space_slash: true }),
    "read_only");
});

test("result gate", () => {
  assert.deepEqual(call("result_gate",
    { fetched: 201, cap: 200 }),
    { truncated: true, row_count: 200 });
  assert.deepEqual(call("result_gate",
    { fetched: 3, cap: 200 }),
    { truncated: false, row_count: 3 });
});
