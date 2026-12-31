// Desktop about-page judgement core tests
// (dual286 A).
import assert from "node:assert/strict";
import test from "node:test";

import {
  DesktopAboutCoreError,
  dispatchDesktopAbout,
} from "./desktop-about-judgement.ts";

function judge(method: string, params: Record<string, unknown>) {
  return dispatchDesktopAbout({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

function reason(method: string, params: Record<string, unknown>) {
  try {
    judge(method, params);
  } catch (error) {
    assert.ok(error instanceof DesktopAboutCoreError);
    return (error as DesktopAboutCoreError).reason;
  }
  throw new Error("expected refusal");
}

test("package version and git cache/parse picks", () => {
  assert.equal(judge("package_version", {
    metadata_found: true,
  }).source, "metadata");
  assert.equal(judge("package_version", {
    metadata_found: false, pyproject_is_file: true,
    match_found: true,
  }).source, "pyproject");
  assert.equal(judge("package_version", {
    metadata_found: false, pyproject_is_file: false,
  }).source, "none");
  assert.equal(judge("git_cache", {
    cached: true, age_lt_ttl: true,
  }).action, "hit");
  assert.equal(judge("git_cache", {
    cached: true, age_lt_ttl: false,
  }).action, "probe");
  assert.deepEqual(judge("git_parse", {
    git_exists: true, run_outcome: "ok",
    value_truthy: true, part0_truthy: true,
    part1_present: true, part1_truthy: false,
  }), { commit_pick: "part0", commit_time_pick: "none" });
  assert.deepEqual(judge("git_parse", {
    git_exists: false, run_outcome: "not_run",
  }), { commit_pick: "none", commit_time_pick: "none" });
});

test("build time chain order and unknown", () => {
  assert.equal(judge("build_time", {
    build_info_is_dict: true,
    build_info_value_is_str: true,
    build_info_value_truthy: true,
  }).source, "build_info");
  assert.equal(judge("build_time", {
    build_info_is_dict: false,
    build_info_value_is_str: false,
    ui2_is_file: true, ui2_mtime_truthy: false,
    console_is_file: false,
    git_commit_time_truthy: true,
  }).source, "git_commit");
  assert.equal(judge("build_time", {
    build_info_is_dict: true,
    build_info_value_is_str: false,
    ui2_is_file: false, console_is_file: false,
    git_commit_time_truthy: false,
    pyproject_mtime_truthy: false,
  }).source, "unknown");
});

test("stamped identity and final picks", () => {
  assert.equal(judge("collect_stamped", {
    root_is_none: true, payload_outcome: "not_read",
  }).stamped_source, "runtime");
  assert.equal(judge("collect_stamped", {
    root_is_none: false, payload_outcome: "value",
    payload_is_dict: true, commit_truthy: false,
    build_time_truthy: false,
    build_time_utc_truthy: true,
  }).stamped_source, "payload");
  assert.equal(judge("collect_stamped", {
    root_is_none: false, payload_outcome: "value",
    payload_is_dict: true, commit_truthy: false,
    build_time_truthy: false,
    build_time_utc_truthy: false,
  }).stamped_source, "empty");
  assert.equal(judge("collect_identity", {
    commit_truthy: false, build_time_truthy: true,
  }).identity, true);
  assert.deepEqual(judge("collect_final", {
    identity: true, stamped_build_time_truthy: false,
    backend_version_truthy: false, root_is_none: false,
  }), {
    build_time_pick: "stamped_build_time_utc",
    build_source_pick: "build_info_file",
    commit_pick: "stamped",
    backend_pick: "version",
    dirs_pick: "base",
  });
});

test("malformed facts, unknown method, space guard", () => {
  assert.equal(reason("package_version", {
    metadata_found: true, pyproject_is_file: true,
  }), "bad_facts");
  assert.equal(reason("build_time", {
    build_info_is_dict: true,
    build_info_value_is_str: true,
    build_info_value_truthy: true,
    ui2_is_file: true,
  }), "bad_facts");
  assert.equal(reason("nope", {}), "unknown_method");
  assert.throws(() => dispatchDesktopAbout({
    space_id: "global_legacy",
    method: "git_cache",
    params: { cached: false, space_id: "other" },
  }), /does not match/);
  assert.throws(() => dispatchDesktopAbout({
    space_id: " ",
    method: "git_cache",
    params: { cached: false },
  }), /required/);
});
