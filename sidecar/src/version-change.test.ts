import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchVersionChange,
  judgeDetect,
  VersionChangeError,
} from "./version-change.ts";

function detect(params: Record<string, unknown>): Record<string, unknown> {
  return judgeDetect(params).decision as Record<string, unknown>;
}

test("first capture is not a change", () => {
  const d = detect({
    previous: null,
    current_version: "v1.0.0",
    current_commit: "a1b2c3",
    current_available: true,
  });
  assert.equal(d.first_capture, true);
  assert.equal(d.changed, false);
  assert.equal(d.reason, "first_capture");
  assert.equal(d.previous_version, null);
  assert.equal(d.current_version, "v1.0.0");
});

test("same version and commit is unchanged", () => {
  const d = detect({
    previous: { version: "v1.0.0", commit_sha: "a1b2c3" },
    current_version: "v1.0.0",
    current_commit: "a1b2c3",
    current_available: true,
  });
  assert.equal(d.changed, false);
  assert.equal(d.reason, "version_unchanged");
});

test("version change reports from-to reason", () => {
  const d = detect({
    previous: { version: "v1.0.0", commit_sha: "a1b2c3" },
    current_version: "v1.1.0",
    current_commit: "d4e5f6",
    current_available: true,
  });
  assert.equal(d.changed, true);
  assert.equal(d.reason, "v1.0.0 -> v1.1.0");
  assert.equal(d.previous_version, "v1.0.0");
  assert.equal(d.previous_commit, "a1b2c3");
});

test("commit-only change without tag is reported", () => {
  const d = detect({
    previous: { version: null, commit_sha: "a1b2c3" },
    current_version: null,
    current_commit: "d4e5f6",
    current_available: true,
  });
  assert.equal(d.changed, true);
  assert.equal(d.reason, "a1b2c3 -> d4e5f6");
});

test("release failure does not fake a tag change", () => {
  const d = detect({
    previous: { version: "v1.0.0", tag: "v1.0.0", commit_sha: "aaa111" },
    current_version: null,
    current_commit: "aaa111",
    current_available: true,
  });
  assert.equal(d.changed, false);
  assert.equal(d.reason, "version_unchanged");
});

test("failed fetch never creates a change", () => {
  const d = detect({
    previous: { version: "v1.0.0", commit_sha: "a1b2c3" },
    current_version: null,
    current_commit: null,
    current_available: false,
  });
  assert.equal(d.changed, false);
  assert.equal(d.first_capture, false);
  assert.equal(d.reason, "current_unavailable");
});

test("legacy snapshot without tag treats version as tag", () => {
  // version == commit: not a tag, so a new tag alone is a change
  // only via tag comparison against null.
  const d = detect({
    previous: { version: "aaa111", commit_sha: "aaa111" },
    current_version: "v2.0.0",
    current_commit: "aaa111",
    current_available: true,
  });
  assert.equal(d.changed, true);
  assert.equal(d.reason, "aaa111 -> v2.0.0");
});

test("dispatch enforces space guard and unknown method", () => {
  const ok = dispatchVersionChange({
    space_id: "global_legacy",
    method: "detect",
    params: {
      previous: null,
      current_version: "v1",
      current_commit: null,
      current_available: true,
    },
  });
  assert.equal(
    (ok.decision as Record<string, unknown>).first_capture,
    true,
  );
  assert.throws(
    () =>
      dispatchVersionChange({
        space_id: "space-a",
        method: "detect",
        params: { change_space_id: "space-b" },
      }),
    (error: unknown) =>
      error instanceof VersionChangeError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchVersionChange({
        space_id: "space-a",
        method: "nope",
        params: {},
      }),
    (error: unknown) =>
      error instanceof VersionChangeError &&
      error.reason === "unknown_method",
  );
  assert.throws(
    () => dispatchVersionChange({ method: "detect", params: {} }),
    (error: unknown) =>
      error instanceof VersionChangeError &&
      error.reason === "space_missing",
  );
});
