import assert from "node:assert/strict";
import test from "node:test";

import { dispatchGithubDigest } from "./github-digest-judgement.ts";

function call(params: Record<string, unknown>, method: string) {
  return dispatchGithubDigest({ space_id: "global_legacy", method, params });
}

test("configured short-circuit and status source selection", () => {
  assert.deepEqual(call({ pat: true, center: null }, "configured"), {
    need_center: false, configured: true,
  });
  assert.deepEqual(call({ pat: false, center: null }, "configured"), {
    need_center: true, configured: null,
  });
  assert.deepEqual(call({ pat: false, center: true }, "configured"), {
    need_center: false, configured: true,
  });
  assert.deepEqual(call({ pat: true, center: true }, "status"), {
    configured: true, source: "pat", missing_env: false,
  });
  assert.deepEqual(call({ pat: false, center: true }, "status"), {
    configured: true, source: "connection_center", missing_env: false,
  });
  assert.deepEqual(call({ pat: false, center: false }, "status"), {
    configured: false, source: "", missing_env: true,
  });
});

test("digest plan, targets cap and list error", () => {
  assert.deepEqual(call({ explicit_count: 2 }, "digest_plan"), {
    mode: "explicit",
  });
  assert.deepEqual(call({ explicit_count: 0 }, "digest_plan"), {
    mode: "list",
  });
  const present = Array.from({ length: 15 }, (_, i) => i !== 1);
  const out = call(
    { list_error: false, error_len: 0, present, fatal: false },
    "digest_targets",
  );
  assert.deepEqual(out.selected, [0, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
  const err = call(
    { list_error: true, error_len: 999, present: [], fatal: false },
    "digest_targets",
  );
  assert.deepEqual(err, { status: "error", error_cap: 300 });
});

test("digest slice python semantics", () => {
  assert.deepEqual(call({
    per_repo: { kind: "int", value: "-1" }, issues_len: 5, prs_len: 0,
  }, "digest_slice"), { valid: true, issues_stop: 4, prs_stop: 0 });
  assert.deepEqual(call({
    per_repo: { kind: "none" }, issues_len: 5, prs_len: 3,
  }, "digest_slice"), { valid: true, issues_stop: 5, prs_stop: 3 });
  assert.deepEqual(call({
    per_repo: { kind: "bool", value: true }, issues_len: 5, prs_len: 3,
  }, "digest_slice"), { valid: true, issues_stop: 1, prs_stop: 1 });
  assert.deepEqual(call({
    per_repo: { kind: "invalid" }, issues_len: 5, prs_len: 3,
  }, "digest_slice"), { valid: false });
});

test("digest numbers python int conversion", () => {
  const out = call({
    extraction_fatal_index: -1,
    items: [
      { kind: "int", value: "42" },
      { kind: "bool", value: true },
      { kind: "float", value: "-1.9" },
      {
        kind: "str",
        chars: [
          { kind: "space" }, { kind: "sign", value: -1 },
          { kind: "digit", value: 1 }, { kind: "underscore" },
          { kind: "digit", value: 2 }, { kind: "space" },
        ],
      },
    ],
  }, "digest_numbers");
  assert.deepEqual(out.numbers, ["42", "1", "-1", "-12"]);
  assert.equal(out.fatal, null);
  const bad = call({
    extraction_fatal_index: 1,
    items: [
      { kind: "float", value: "inf" },
      { kind: "probe", probe_error: true },
    ],
  }, "digest_numbers");
  assert.deepEqual(bad.fatal, { index: 0, kind: "overflow" });
});

test("digest assemble status and last error", () => {
  const out = call({
    fatal: false,
    repos: [
      { error_len: 10 }, { error_len: null }, { error_len: 999 },
    ],
  }, "digest_assemble");
  assert.equal(out.status, "partial");
  assert.equal(out.error_index, 2);
  assert.deepEqual(out.error_caps, [10, null, 300]);
  const ok = call({
    fatal: false, repos: [{ error_len: null }],
  }, "digest_assemble");
  assert.equal(ok.status, "ok");
  assert.equal(ok.error_index, -1);
});
