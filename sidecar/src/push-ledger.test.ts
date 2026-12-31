import assert from "node:assert/strict";
import test from "node:test";

import { dispatchPushLedger, PushLedgerCoreError } from "./push-ledger.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchPushLedger({ space_id: "global_legacy", method, params });

test("gate: no id, duplicates, ledger check, proceed", () => {
  assert.deepEqual(
    call("gate", { has_item_id: false, in_attempted: false, ledger_checked: false, in_ledger: false, account_blank: false }),
    { action: "skip_no_id", mark_attempted: false, send_mode: null },
  );
  assert.equal(
    call("gate", { has_item_id: true, in_attempted: true, ledger_checked: false, in_ledger: false, account_blank: false }).action,
    "skip_duplicate",
  );
  assert.equal(
    call("gate", { has_item_id: true, in_attempted: false, ledger_checked: false, in_ledger: false, account_blank: false }).action,
    "check_ledger",
  );
  const dup = call("gate", { has_item_id: true, in_attempted: false, ledger_checked: true, in_ledger: true, account_blank: false });
  assert.deepEqual(dup, { action: "skip_duplicate", mark_attempted: true, send_mode: null });
  const go = call("gate", { has_item_id: true, in_attempted: false, ledger_checked: true, in_ledger: false, account_blank: true });
  assert.deepEqual(go, { action: "proceed", mark_attempted: true, send_mode: "no_account" });
  assert.equal(
    call("gate", { has_item_id: true, in_attempted: false, ledger_checked: true, in_ledger: false, account_blank: false }).send_mode,
    "send",
  );
});

const fact = (kind: string, value: unknown, truthy = true) => ({ kind, value, truthy });

test("classify: reason precedence and int() quirks", () => {
  const base = { raw_kind: "dict", sent: fact("int", "1"), failed: fact("int", "0"), reason: fact("string", "", false) };
  assert.equal(call("classify", base).status, "sent");
  assert.equal(call("classify", { ...base, reason: fact("string", "disabled") }).status, "skipped_disabled");
  assert.equal(call("classify", { ...base, reason: fact("string", "no_subscriptions") }).status, "skipped_no_subscriptions");
  assert.equal(call("classify", { ...base, sent: fact("string", " +1_0 ") }).sent, "10");
  assert.equal(call("classify", { ...base, sent: fact("float", 2.9) }).sent, "2");
  assert.equal(call("classify", { ...base, sent: fact("bool", true) }).sent, "1");
  assert.equal(call("classify", { ...base, sent: fact("null", null, false) }).status, "failed");
  assert.equal(call("classify", { ...base, sent: fact("string", "3.0") }).error, "ValueError");
  assert.equal(call("classify", { ...base, sent: fact("float", "inf") }).error, "OverflowError");
  assert.equal(call("classify", { ...base, raw_kind: "list" }).error, "AttributeError");
});

test("ledger_shape and space guard", () => {
  assert.equal(call("ledger_shape", { parse_ok: true, is_dict: true, has_entries: true }).shape, "keep");
  assert.equal(call("ledger_shape", { parse_ok: true, is_dict: true, has_entries: false }).shape, "keep_add_entries");
  assert.equal(call("ledger_shape", { parse_ok: false, is_dict: false, has_entries: false }).shape, "empty");
  assert.equal(call("ledger_shape", { parse_ok: true, is_dict: false, has_entries: false }).shape, "empty");
  assert.throws(
    () => dispatchPushLedger({ space_id: "global_legacy", method: "gate", params: { space_id: "other" } }),
    PushLedgerCoreError,
  );
  assert.throws(
    () => dispatchPushLedger({ space_id: "", method: "gate", params: {} }),
    PushLedgerCoreError,
  );
});
