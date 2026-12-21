import assert from "node:assert/strict";
import test from "node:test";

import { dispatchOpsGuard, OpsGuardCoreError } from "./ops-guard.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchOpsGuard({ space_id: "global_legacy", method, params }) as any;
const dict = (entries: unknown[]) => ({ kind: "dict", entries });
const entry = (id: number, key_code: number, value: unknown) => ({
  id, key_code, value,
});
const other = { kind: "other" };

test("owner_clean: first forbidden in DFS pre-order wins", () => {
  const root = dict([
    entry(0, 1, { kind: "list", items: [dict([entry(1, 9, other)])] }),
    entry(2, 9, other),
  ]);
  assert.equal(call("owner_clean", { root, forbidden_codes: [9] })
    .forbidden_entry, 1);
  const clean = dict([entry(0, 1, other)]);
  assert.equal(call("owner_clean", { root: clean, forbidden_codes: [9] })
    .forbidden_entry, null);
  // Key checked before recursing into its value.
  const keyFirst = dict([entry(0, 9, dict([entry(1, 9, other)]))]);
  assert.equal(call("owner_clean", { root: keyFirst, forbidden_codes: [9] })
    .forbidden_entry, 0);
});

test("export_format: csv case-insensitive, else json", () => {
  assert.deepEqual(call("export_format", { fmt_text: "CSV" }),
    { format: "csv", content_type: "text/csv", error: null });
  assert.deepEqual(call("export_format", { fmt_text: " csv" }),
    { format: "json", content_type: "application/json", error: null });
});

test("batch: init clamp, add flush, flush empty, validate count", () => {
  assert.equal(call("batch_init", {
    max_batch: { value: "0", error: null } }).max_batch, "1");
  assert.equal(call("batch_init", {
    max_batch: { value: "-5", error: null } }).max_batch, "1");
  assert.equal(call("batch_init", {
    max_batch: { value: "99999999999999999999", error: null } })
    .max_batch, "99999999999999999999");
  assert.equal(call("batch_init", {
    max_batch: { value: null, error: "ValueError" } }).error,
    "ValueError");
  assert.equal(call("batch_add", { queue_len: 3, max_batch: "3" }).flush,
    true);
  assert.equal(call("batch_add", { queue_len: 2, max_batch: "3" }).flush,
    false);
  assert.deepEqual(call("batch_flush", { queue_len: 0 }),
    { empty: true, batch_size: 0, error: null });
  assert.equal(call("batch_validate",
    { batch_size: 2, result_count: 2 }).ok, true);
  assert.equal(call("batch_validate",
    { batch_size: 2, result_count: 1 }).ok, false);
});

test("space guard fail-closed", () => {
  assert.throws(() => dispatchOpsGuard({
    space_id: "global_legacy", method: "export_format",
    params: { fmt_text: "csv", space_id: "other" },
  }), OpsGuardCoreError);
  assert.throws(() => dispatchOpsGuard({
    space_id: "", method: "export_format", params: {},
  }), OpsGuardCoreError);
});
