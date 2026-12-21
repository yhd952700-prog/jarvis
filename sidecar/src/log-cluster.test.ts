import assert from "node:assert/strict";
import test from "node:test";
import { dispatchLogCluster } from "./log-cluster.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchLogCluster({
    space_id: "sp-a",
    method,
    params,
  }) as Record<string, unknown>;
}

function rec(extra: Record<string, unknown> = {}) {
  return {
    present: true,
    cross_space: false,
    level_code: 1,
    signature_index: 0,
    signature_rank: 0,
    ts_truthy: false,
    ...extra,
  };
}

test("plan caps input at 5000 and flags truncation", () => {
  assert.deepEqual(call("plan", { raw_count: 3 }), {
    state: "ok",
    take: 3,
    capped: false,
  });
  assert.deepEqual(call("plan", { raw_count: 6000 }), {
    state: "ok",
    take: 5000,
    capped: true,
  });
});

test("analyze normalizes levels, clusters, orders, error rate", () => {
  const verdict = call("analyze", {
    raw_count: 6,
    records: [
      rec({ level_code: 4, signature_index: 0, signature_rank: 1, ts_truthy: true }),
      rec({ level_code: 4, signature_index: 0, signature_rank: 1, ts_truthy: true }),
      rec({ level_code: 3, signature_index: 1, signature_rank: 0 }),
      rec({ level_code: -1, signature_index: 1, signature_rank: 0, ts_truthy: true }),
      rec({ level_code: 4, cross_space: true, signature_index: -1, signature_rank: -1 }),
      rec({ present: false, signature_index: -1, signature_rank: -1 }),
    ],
  });
  assert.equal(verdict.state, "ok");
  assert.equal(verdict.total, 4);
  assert.equal(verdict.dropped_cross_space, 1);
  assert.equal(verdict.cluster_total, 2);
  assert.equal(verdict.error_count, 2);
  assert.equal(verdict.error_rate, 0.5);
  assert.equal(verdict.capped, false);
  assert.deepEqual(verdict.levels, [
    ["ERROR", 2],
    ["WARNING", 1],
    ["INFO", 1],
  ]);
  const clusters = verdict.clusters as Record<string, unknown>[];
  // Tie on count: signature rank 0 cluster first.
  assert.equal(clusters[0].signature_index, 1);
  assert.equal(clusters[0].count, 2);
  assert.deepEqual(clusters[0].levels, [
    ["WARNING", 1],
    ["INFO", 1],
  ]);
  assert.equal(clusters[0].first_ts_index, 3);
  assert.equal(clusters[0].last_ts_index, 3);
  assert.equal(clusters[1].signature_index, 0);
  assert.equal(clusters[1].first_ts_index, 0);
  assert.equal(clusters[1].last_ts_index, 1);
});

test("space guard refuses payload claim mismatch", () => {
  assert.throws(
    () => call("plan", { raw_count: 1, space_id: "sp-b" }),
    /space/,
  );
  assert.throws(
    () => call("plan", { raw_count: 1, log_cluster_space_id: "sp-b" }),
    /space/,
  );
});
