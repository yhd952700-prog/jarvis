import assert from "node:assert/strict";
import test from "node:test";

import {
  RetentionPlanningCoreError,
  dispatchRetentionPlanning,
} from "./retention-planning.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchRetentionPlanning({
    space_id: "global_legacy",
    method,
    params,
  });
}

test("empty spec is the NO_DELETE safe default", () => {
  for (const spec of [null, "", "  "]) {
    assert.deepEqual(call("parse_spec", { spec }), {
      mode: "NO_DELETE",
      delete_after_days: null,
      note: "",
    });
  }
});

test("bare modes parse case-insensitively, bare delete has no horizon", () => {
  assert.equal(call("parse_spec", { spec: "archive_only" }).mode,
    "ARCHIVE_ONLY");
  assert.deepEqual(call("parse_spec", { spec: "DELETE_AFTER_DAYS" }), {
    mode: "DELETE_AFTER_DAYS",
    delete_after_days: null,
    note: "",
  });
});

test("delete horizon keeps Python int shapes and note", () => {
  const r = call("parse_spec", { spec: "delete_after_days: 1_000 " });
  assert.equal(r.delete_after_days, 1000);
  assert.match(String(r.note), /DERIVATIVE copies only/);
  assert.equal(
    call("parse_spec", { spec: "DELETE_AFTER_DAYS:+0365" })
      .delete_after_days,
    365,
  );
});

test("malformed specs refuse with verbatim Python wording", () => {
  assert.throws(
    () => call("parse_spec", { spec: "WIPE" }),
    (e: unknown) =>
      e instanceof RetentionPlanningCoreError &&
      e.reason === "retention_planning_invalid_spec" &&
      e.message ===
        "JARVIS_RETENTION_POLICY: unknown mode 'WIPE' (known: " +
          "['ARCHIVE_ONLY', 'DELETE_AFTER_DAYS', 'NO_DELETE'])",
  );
  assert.throws(
    () => call("parse_spec", { spec: "DELETE_AFTER_DAYS:0" }),
    /horizon must be positive \(got 0\)/,
  );
  assert.throws(
    () => call("parse_spec", { spec: "NO_DELETE:5" }),
    /unknown mode 'NO_DELETE'/,
  );
});

test("estimate floors average, clamps used, unlimited headroom 1", () => {
  assert.deepEqual(
    call("estimate", {
      record_count: 10,
      avg_record_bytes: 0,
      storage_limit_bytes: 0,
    }),
    {
      record_count: 10,
      estimated_bytes: 10,
      storage_limit_bytes: 0,
      headroom_ratio: 1,
    },
  );
  const r = call("estimate", {
    record_count: 10,
    avg_record_bytes: 1000,
    storage_limit_bytes: 4000,
  });
  assert.equal(r.estimated_bytes, 10000);
  assert.equal(r.headroom_ratio, 0);
});

test("threshold warnings order and percent formatting", () => {
  assert.deepEqual(
    call("check_thresholds", {
      record_count: 0,
      storage_limit_bytes: 100,
      headroom_ratio: 0.125,
      warn_at_ratio: 0.8,
    }).warnings,
    [
      "retention storage headroom low: 12.50% remaining (warn at 80%)",
      "no retained records to estimate",
    ],
  );
  assert.deepEqual(
    call("check_thresholds", {
      record_count: 3,
      storage_limit_bytes: 100,
      headroom_ratio: 0.9,
      warn_at_ratio: 0.8,
    }).warnings,
    [],
  );
});

test("out-of-domain facts and cross-space claims refuse", () => {
  assert.throws(
    () => call("estimate", {
      record_count: 1.5,
      avg_record_bytes: 1,
      storage_limit_bytes: 0,
    }),
    RetentionPlanningCoreError,
  );
  assert.throws(
    () => dispatchRetentionPlanning({
      space_id: "global_legacy",
      method: "parse_spec",
      params: { spec: "NO_DELETE", retention_planning_space_id: "other" },
    }),
    /does not match the signed envelope/,
  );
  assert.throws(
    () => dispatchRetentionPlanning({
      space_id: "",
      method: "parse_spec",
      params: {},
    }),
    /space_id is required/,
  );
});
