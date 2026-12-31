import assert from "node:assert/strict";
import test from "node:test";

import {
  ReleaseRecordCoreError,
  dispatchReleaseRecord,
} from "./release-record.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchReleaseRecord({
    space_id: "global_legacy",
    method,
    params,
  });
}

const bump = (old: string, next: string) =>
  call("bump_kind", {
    old,
    new: next,
    old_triple: old.split(".").map(Number),
    new_triple: next.split(".").map(Number),
  });

test("bump_kind: exactly +1 in one component, lower reset", () => {
  assert.equal(bump("2.0.0", "2.0.1").kind, "PATCH");
  assert.equal(bump("2.0.1", "2.1.0").kind, "MINOR");
  assert.equal(bump("2.1.0", "3.0.0").kind, "MAJOR");
  assert.equal(
    bump("2.0.0", "2.0.0").error,
    "version must increase: 2.0.0 -> 2.0.0",
  );
  assert.equal(
    bump("2.0.0", "2.0.2").error,
    "PATCH step must be 2.0.1, got 2.0.2",
  );
  assert.equal(
    bump("2.0.0", "2.2.0").error,
    "MINOR step must be 2.1.0, got 2.2.0",
  );
  assert.equal(
    bump("2.0.0", "4.0.0").error,
    "MAJOR step must be 3.0.0, got 4.0.0",
  );
  assert.equal(
    bump("2.1.3", "3.0.1").error,
    "MAJOR step must be 3.0.0, got 3.0.1",
  );
});

const validParams = () => ({
  commit: "411b1aae",
  sha256: "a".repeat(64),
  field_empty: {
    dependencies: false,
    schema: false,
    api: false,
    compatibility: false,
    build_time: false,
    tests: false,
  },
  changes_count: 1,
  require_acceptance: true,
  acceptance: Array(12).fill(true),
  eight_pieces: Array(8).fill(true),
});

test("validate: complete record valid, first failure wins in order", () => {
  assert.equal(call("validate", validParams()).valid, true);
  const badCommit = { ...validParams(), commit: "XYZ", sha256: "no" };
  assert.equal(call("validate", badCommit).field, "commit");
  const badSha = { ...validParams(), sha256: "A".repeat(64) };
  assert.equal(call("validate", badSha).field, "sha256");
  const empty = validParams();
  empty.field_empty.tests = true;
  empty.field_empty.schema = true;
  assert.equal(call("validate", empty).field, "schema");
  assert.equal(
    call("validate", { ...validParams(), changes_count: 0 }).field,
    "changes",
  );
});

test("validate: acceptance before eight pieces, counts exact", () => {
  const params = validParams();
  params.acceptance[3] = false;
  params.acceptance[7] = false;
  params.eight_pieces[0] = false;
  const verdict = call("validate", params);
  assert.equal(verdict.field, "acceptance_12");
  assert.equal(verdict.missing_count, 2);
  assert.equal(verdict.first_missing, 3);
  const eightOnly = validParams();
  eightOnly.eight_pieces[5] = false;
  const eightVerdict = call("validate", eightOnly);
  assert.equal(eightVerdict.field, "eight_pieces");
  assert.equal(eightVerdict.first_missing, 5);
  const notRequired = {
    ...validParams(),
    require_acceptance: false,
    acceptance: Array(12).fill(false),
    eight_pieces: Array(8).fill(false),
  };
  assert.equal(call("validate", notRequired).valid, true);
});

test("validate: Python regex trailing-newline quirk preserved", () => {
  const params = {
    ...validParams(),
    commit: "411b1aa\n",
    sha256: `${"a".repeat(64)}\n`,
  };
  assert.equal(call("validate", params).valid, true);
  const crlf = { ...validParams(), commit: "411b1aa\r\n" };
  assert.equal(call("validate", crlf).field, "commit");
});

test("space guard: claimed space must match the envelope", () => {
  assert.throws(
    () => call("validate", { ...validParams(), space_id: "other" }),
    (error: unknown) =>
      error instanceof ReleaseRecordCoreError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchReleaseRecord({
        space_id: "",
        method: "validate",
        params: validParams(),
      }),
    (error: unknown) =>
      error instanceof ReleaseRecordCoreError &&
      error.reason === "space_missing",
  );
});
