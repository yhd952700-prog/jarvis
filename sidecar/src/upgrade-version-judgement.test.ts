import assert from "node:assert/strict";
import test from "node:test";

import {
  UpgradeVersionCoreError,
  dispatchUpgradeVersion,
} from "./upgrade-version-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchUpgradeVersion({
    space_id: "global_legacy",
    method: "upgrade_version_judgement",
    params,
  });
}

const srcValue = {
  is_file: true,
  read_caught: false,
  match: true,
  value_truthy: true,
};
const srcNone = { is_file: false };
const pyprojectValue = {
  caught: false,
  project_is_dict: true,
  value_is_str: true,
  strip_truthy: true,
};
const releaseValue = {
  is_file: true,
  caught: false,
  data_is_dict: true,
  value_is_str: true,
  strip_truthy: true,
};

test("parse verdicts in old order", () => {
  assert.deepEqual(call({ op: "parse" }), { action: "ok" });
  assert.deepEqual(call({ op: "parse", invalid: true }), {
    action: "error_invalid",
  });
  assert.deepEqual(
    call({ op: "parse", probe_error: true, invalid: true }),
    { action: "raise_probe" },
  );
});

test("per-source shape gates", () => {
  assert.deepEqual(call({ op: "read_src", ...srcValue }), {
    action: "value",
  });
  assert.deepEqual(
    call({ op: "read_src", ...srcValue, match: false }),
    { action: "none" },
  );
  assert.deepEqual(
    call({
      op: "read_pyproject",
      ...pyprojectValue,
      project_is_dict: false,
    }),
    { action: "none" },
  );
  assert.deepEqual(call({ op: "read_release", ...releaseValue }), {
    action: "value",
  });
  assert.deepEqual(
    call({ op: "read_release", ...releaseValue, caught: true }),
    { action: "none" },
  );
});

test("source priority: src wins, invalid refuses", () => {
  assert.deepEqual(
    call({
      op: "read_current",
      src: srcValue,
      parse: {},
      pyproject_file: { is_file: true },
      pyproject: pyprojectValue,
    }),
    { action: "source", stage: "src", source: "src/version.py" },
  );
  assert.deepEqual(
    call({
      op: "read_current",
      src: srcValue,
      parse: { invalid: true },
      pyproject_file: { is_file: true },
      pyproject: pyprojectValue,
    }),
    { action: "error_invalid", stage: "src" },
  );
});

test("fall-through only for missing or misshapen sources", () => {
  assert.deepEqual(
    call({
      op: "read_current",
      src: srcNone,
      pyproject_file: { is_file: false },
      release: releaseValue,
      parse: {},
    }),
    {
      action: "source",
      stage: "release",
      source: "JARVIS_RELEASE.json",
    },
  );
  assert.deepEqual(
    call({
      op: "read_current",
      src: srcNone,
      pyproject_file: { is_file: true },
      pyproject: pyprojectValue,
      parse: {},
    }),
    { action: "source", stage: "pyproject", source: "pyproject.toml" },
  );
});

test("metadata is last resort and absence refuses", () => {
  const base = {
    op: "read_current",
    src: srcNone,
    pyproject_file: { is_file: false },
    release: { is_file: false },
  };
  assert.deepEqual(
    call({ ...base, metadata: { missing: true } }),
    { action: "error_metadata", stage: "metadata" },
  );
  assert.deepEqual(call({ ...base, metadata: {}, parse: {} }), {
    action: "source",
    stage: "metadata",
    source: "installed-metadata",
  });
});

test("is-newer parses candidate first; space guard", () => {
  assert.deepEqual(
    call({
      op: "is_newer",
      candidate: { invalid: true },
      current: { invalid: true },
    }),
    { action: "error_invalid", stage: "candidate" },
  );
  assert.deepEqual(
    call({ op: "is_newer", candidate: {}, current: {} }),
    { action: "ok" },
  );
  assert.throws(
    () => call({ op: "parse", upgrade_version_space_id: "other" }),
    UpgradeVersionCoreError,
  );
  assert.throws(() => call({ op: "nope" }), UpgradeVersionCoreError);
});
