import assert from "node:assert/strict";
import test from "node:test";
import { dispatchMemorySleep } from "./memory-sleep.ts";

function validate(kind: string, text: string) {
  return dispatchMemorySleep({
    space_id: "global_legacy",
    method: "validate",
    params: { threshold_kind: kind, threshold_text: text },
  }) as { error?: string };
}

function clusters(present: boolean[], sims: number[], threshold = "0.92") {
  return dispatchMemorySleep({
    space_id: "global_legacy",
    method: "clusters",
    params: { present, sims, threshold_text: threshold },
  }) as { clusters: number[][] };
}

test("threshold type and range fail closed", () => {
  assert.equal(validate("bool", "True").error, "threshold_type");
  assert.equal(validate("other", "'x'").error, "threshold_type");
  assert.equal(validate("int", "0").error, "threshold_range");
  assert.equal(validate("int", "2").error, "threshold_range");
  assert.equal(validate("float", "nan").error, "threshold_range");
  assert.equal(validate("float", "inf").error, "threshold_range");
  assert.equal(validate("float", "0.0").error, "threshold_range");
  assert.equal(validate("int", "1").error, undefined);
  assert.equal(validate("float", "0.92").error, undefined);
  assert.equal(validate("float", "1e-300").error, undefined);
});

test("union find clusters at or above threshold, empty skipped", () => {
  // pairs (0,1)=0.95 (0,3)=0.1 (1,3)=0.93 ; index 2 empty
  assert.deepEqual(clusters([true, true, false, true], [0.95, 0.1, 0.93]).clusters, [[0, 1, 3]]);
  assert.deepEqual(clusters([true, true], [0.92]).clusters, [[0, 1]]);
  assert.deepEqual(clusters([true, true], [0.919]).clusters, []);
  assert.deepEqual(clusters([false, false], []).clusters, []);
  assert.deepEqual(clusters([], []).clusters, []);
});

test("group order by first present index, singletons dropped", () => {
  // 0 alone, 1-2 cluster, 3-4 cluster
  const sims = [0.1, 0.1, 0.1, 0.1, 0.99, 0.1, 0.1, 0.1, 0.1, 0.99];
  assert.deepEqual(
    clusters([true, true, true, true, true], sims).clusters,
    [[1, 2], [3, 4]],
  );
});

test("space guard refuses cross-space claim", () => {
  assert.throws(
    () =>
      dispatchMemorySleep({
        space_id: "global_legacy",
        method: "clusters",
        params: { present: [], sims: [], memory_sleep_space_id: "other" },
      }),
    /space/,
  );
});
