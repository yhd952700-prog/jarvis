import assert from "node:assert/strict";
import test from "node:test";

import {
  ArtifactReportCoreError,
  dispatchArtifactReport,
} from "./artifact-report.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchArtifactReport({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

test("latest keeps max version per workspace+path in first-key order", () => {
  const out = call("latest", {
    records: [
      { ws: 0, path: 0, version: 1 },
      { ws: 0, path: 1, version: 1 },
      { ws: 0, path: 0, version: 3 },
      { ws: 1, path: 0, version: 2 },
      { ws: 0, path: 0, version: 2 },
    ],
  });
  assert.deepEqual(out, { indices: [2, 1, 3] });
});

test("usage aggregates directories, missing and largest", () => {
  const out = call("usage", {
    index_records: 5,
    top: 2,
    latest: [
      { index: 0, dir: 0, dir_rank: 2, path_rank: 3, exists: true, size: 10 },
      { index: 1, dir: 1, dir_rank: 0, path_rank: 0, exists: true, size: 100 },
      { index: 2, dir: 1, dir_rank: 0, path_rank: 1, exists: true, size: 50 },
      { index: 3, dir: 2, dir_rank: 1, path_rank: 2, exists: true, size: 300 },
      { index: 4, dir: 1, dir_rank: 0, path_rank: 4, exists: false, size: null },
    ],
  });
  assert.deepEqual(out, {
    total_files: 4,
    total_bytes: 460,
    index_records: 5,
    missing_records: 1,
    directories: [
      { dir: 2, files: 1, bytes: 300 },
      { dir: 1, files: 2, bytes: 150 },
      { dir: 0, files: 1, bytes: 10 },
    ],
    largest_indices: [3, 1],
  });
});

test("cleanup judges four suggestion kinds and final sort", () => {
  const out = call("cleanup", {
    min_versions: 3,
    journal: true,
    records: [
      { path: 0, path_rank: 0, version: 1, execution: 0, execution_rank: 0, hash: 0, hash_rank: 0 },
      { path: 0, path_rank: 0, version: 2, execution: 1, execution_rank: 1, hash: 1, hash_rank: 1 },
      { path: 0, path_rank: 0, version: 3, execution: 2, execution_rank: 2, hash: 2, hash_rank: 2 },
      { path: 1, path_rank: 1, version: 1, execution: 3, execution_rank: 3, hash: 3, hash_rank: 3 },
      { path: 2, path_rank: 2, version: 1, execution: 4, execution_rank: 4, hash: 3, hash_rank: 3 },
      { path: 3, path_rank: 3, version: 1, execution: 5, execution_rank: 5, hash: null, hash_rank: null },
      { path: 4, path_rank: 4, version: 1, execution: 6, execution_rank: 6, hash: 4, hash_rank: 4 },
    ],
    latest: [
      { index: 2, path: 0, path_rank: 0, version: 3, execution: 2, exists: true, size: 2, status: "present_unchanged" },
      { index: 3, path: 1, path_rank: 1, version: 1, execution: 3, exists: true, size: 12, status: "present_unchanged" },
      { index: 4, path: 2, path_rank: 2, version: 1, execution: 4, exists: true, size: 12, status: "present_unchanged" },
      { index: 5, path: 3, path_rank: 3, version: 1, execution: 5, exists: false, size: null, status: "missing" },
      { index: 6, path: 4, path_rank: 4, version: 1, execution: 6, exists: true, size: 4, status: "present_unchanged" },
    ],
    executions: [
      {
        execution: 6,
        events: [
          { kind: "completed", failed_positive: true, status_kind: "other" },
        ],
      },
    ],
  });
  const suggestions = out.suggestions as Array<Record<string, unknown>>;
  assert.deepEqual(
    suggestions.map((s) => s.kind),
    ["duplicate_content", "failed_execution", "stale_record", "version_pileup"],
  );
  assert.equal(suggestions[0].reclaimable_bytes, 12);
  assert.deepEqual(suggestions[0].record_indices, [3, 4]);
  assert.equal(suggestions[1].reclaimable_bytes, 4);
  assert.equal(suggestions[1].outcome, "failed");
  assert.deepEqual(suggestions[2].record_indices, [5]);
  assert.equal(suggestions[3].versions, 3);
  assert.equal(suggestions[3].latest_version, 3);
});

test("execution outcome: cancelled and completed are not failed", () => {
  const base = {
    min_versions: 3,
    journal: true,
    records: [
      { path: 0, path_rank: 0, version: 1, execution: 0, execution_rank: 0, hash: 0, hash_rank: 0 },
    ],
    latest: [
      { index: 0, path: 0, path_rank: 0, version: 1, execution: 0, exists: true, size: 4, status: "present_unchanged" },
    ],
  };
  const done = call("cleanup", {
    ...base,
    executions: [
      { execution: 0, events: [{ kind: "completed", failed_positive: false, status_kind: "completed" }] },
    ],
  });
  assert.deepEqual(done, { suggestions: [] });
  const cancelled = call("cleanup", {
    ...base,
    executions: [
      { execution: 0, events: [{ kind: "cancelled", failed_positive: false, status_kind: "none" }] },
    ],
  });
  const suggestions = cancelled.suggestions as Array<Record<string, unknown>>;
  assert.equal(suggestions.length, 1);
  assert.equal(suggestions[0].outcome, "cancelled");
});

test("space guard and invalid facts fail closed", () => {
  assert.throws(
    () =>
      dispatchArtifactReport({
        space_id: "global_legacy",
        method: "latest",
        params: { records: [], space_id: "other" },
      }),
    (err: unknown) =>
      err instanceof ArtifactReportCoreError && err.reason === "space_mismatch",
  );
  assert.throws(
    () => call("usage", { index_records: 1, top: 1.5, latest: [] }),
    (err: unknown) =>
      err instanceof ArtifactReportCoreError &&
      err.reason === "artifact_report_invalid",
  );
  assert.throws(
    () => call("nope", {}),
    (err: unknown) =>
      err instanceof ArtifactReportCoreError && err.reason === "unknown_method",
  );
});
