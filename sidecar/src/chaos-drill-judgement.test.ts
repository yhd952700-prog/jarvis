import assert from "node:assert/strict";
import test from "node:test";

import { dispatchChaosDrill } from "./chaos-drill-judgement.ts";

function call(params: Record<string, unknown>, method: string) {
  return dispatchChaosDrill({
    space_id: "global_legacy", method, params,
  });
}

test("check verdicts keep original precedence", () => {
  assert.equal(call({ ready_present: true }, "spawn_ready").ok, true);
  assert.equal(call({ ready_present: false }, "spawn_ready").failure,
    "not_ready");
  const count = (b: unknown, a: unknown) =>
    call({ before: b, after: a }, "process_count");
  assert.equal(count({ kind: "int", num: "1" },
    { kind: "int", num: "2" }).ok, true);
  assert.equal(count({ kind: "int", num: "1" },
    { kind: "int", num: "3" }).failure, "count");
  assert.equal(count({ kind: "bool", num: "1" },
    { kind: "float", num: "2.0" }).ok, true);
  assert.equal(count({ kind: "str", num: "" },
    { kind: "int", num: "2" }).error_kind, "TypeError");
  assert.equal(call({ error_present: false, queue_preserved: false },
    "network_outage").failure, "reachable");
  assert.equal(call({ error_present: true, queue_preserved: false },
    "network_outage").failure, "queue_lost");
  assert.equal(call({ error_present: true, queue_preserved: true },
    "network_outage").ok, true);
  assert.equal(call({ ok_is_true: false }, "network_recovered").failure,
    "not_recovered");
  assert.equal(call({ classified: false, intact: false }, "disk").failure,
    "not_classified");
  assert.equal(call({ classified: true, intact: false }, "disk").failure,
    "damaged");
  assert.equal(call({ busy: false }, "db_busy").failure, "not_busy");
  assert.equal(call({ rows: { kind: "int", num: "2" },
    integrity_ok: true }, "db_recovered").ok, true);
  assert.equal(call({ rows: { kind: "int", num: "3" },
    integrity_ok: true }, "db_recovered").failure, "rows_integrity");
});

test("scenario record and report aggregation", () => {
  const passed = call({ failed: false, detail_present: true,
    error_len: 0, elapsed_ms: "12.5" }, "scenario");
  assert.equal(passed.status, "passed");
  assert.equal(passed.detail_source, "evidence");
  assert.equal(passed.duration_ms, 12);
  const failed = call({ failed: true, detail_present: false,
    error_len: 999, elapsed_ms: "13.5" }, "scenario");
  assert.equal(failed.status, "failed");
  assert.equal(failed.detail_source, "failed");
  assert.equal(failed.error_keep, 300);
  assert.equal(failed.duration_ms, 14);
  const report = call({ statuses: ["passed", "failed", "passed"] },
    "report");
  assert.deepEqual(report.counts, { total: 3, passed: 2, failed: 1 });
  assert.equal(report.tier, "degraded");
  assert.equal(call({ statuses: [] }, "report").tier, "ready");
  assert.throws(() => call({ statuses: [], space_id: "other" },
    "report"), /space/);
});
