import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSelfmodEvidence } from "./selfmod-evidence.ts";

function call(params: Record<string, unknown>) {
  return dispatchSelfmodEvidence({
    space_id: "global_legacy", method: "validate", params,
  });
}
const okFacts = {
  is_dict: true,
  missing_fields: [] as string[],
  schema_ok: true,
  result_kind: "pass",
  stage_kind: "copy",
  edits_shape: "list",
  edit_ok: [true],
  gates_shape: "list15",
  gate_ids_match: true,
  gate_rows: Array.from({ length: 15 }, () => ({
    is_dict: true, status_ok: true, reason_present: true,
  })),
  test_ok: true,
  approvals_shape: "dict",
  approvals_test_kind: "dict",
  approvals_test_approver: true,
  approvals_promote_kind: "missing",
  approvals_promote_approver: false,
  rollback_ok: true,
  diff_hash: "match",
  content_hash: "match",
};

test("valid evidence passes with checked count", () => {
  assert.deepEqual(call({ ...okFacts }),
    { ok: true, problems: [], checked_fields: 20 });
});

test("problem order preserved", () => {
  const r = call({
    ...okFacts,
    missing_fields: ["test", "gates"],
    schema_ok: false,
    result_kind: "other",
    stage_kind: "other",
    edits_shape: "empty",
    edit_ok: [],
    gates_shape: "bad",
    gate_rows: [],
    test_ok: false,
    approvals_test_approver: false,
    rollback_ok: false,
    diff_hash: "mismatch",
    content_hash: "mismatch",
  });
  assert.equal(r.ok, false);
  assert.equal(r.checked_fields, 18);
  assert.deepEqual(
    (r.problems as Array<{ code: string }>).map((p) => p.code),
    ["missing_fields", "schema", "result", "stage", "edits_empty",
     "gates_shape", "test_exit", "approvals_test", "rollback",
     "diff_hash", "content_hash"]);
});

test("not object, gate rows, finalize promote", () => {
  assert.deepEqual(call({ ...okFacts, is_dict: false }),
    { ok: false, problems: [{ code: "not_object" }], checked_fields: 0 });
  const rows = okFacts.gate_rows.map((g, i) =>
    i === 3 ? { is_dict: true, status_ok: false, reason_present: false }
      : i === 4 ? { is_dict: false, status_ok: false, reason_present: false }
        : g);
  const r = call({ ...okFacts, gate_ids_match: false, gate_rows: rows });
  assert.deepEqual(r.problems, [
    { code: "gates_order" },
    { code: "gate_status", index: 3 },
    { code: "gate_reason", index: 3 },
  ]);
  const f = call({ ...okFacts, stage_kind: "finalize" });
  assert.deepEqual(f.problems, [{ code: "approvals_promote" }]);
});

test("approvals crash shapes and space guard", () => {
  assert.deepEqual(
    call({ ...okFacts, approvals_test_kind: "truthy_non_dict" }).problems,
    [{ code: "crash_approvals_test" }]);
  assert.deepEqual(
    call({ ...okFacts, approvals_shape: "not_dict",
           stage_kind: "finalize" }).problems,
    [{ code: "approvals_test" }, { code: "crash_approvals_not_dict" }]);
  assert.throws(() => dispatchSelfmodEvidence({
    space_id: "global_legacy", method: "validate",
    params: { ...okFacts, space_id: "other" },
  }), /space/);
  assert.throws(() => dispatchSelfmodEvidence({
    space_id: "global_legacy", method: "nope", params: {},
  }), /unknown/);
});
