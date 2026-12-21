import assert from "node:assert/strict";
import test from "node:test";
import { dispatchConnectAppsSummary } from "./connect-apps-summary.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchConnectAppsSummary({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}
const S = (value: string) => ({ kind: "str", value });

test("summary zero-fills nine statuses, unknown appended in first-seen order", () => {
  const out = call("summary", {
    statuses: [S("connected"), S("degraded"), S("weird"), S("connected"), S("weird"), S("pending_authorization")],
  });
  assert.deepEqual(Object.keys(out.status_counts as object), [
    "not_connected", "pending_authorization", "saved_unverified",
    "connected", "degraded", "expired", "invalid", "revoked",
    "disabled", "weird",
  ]);
  assert.equal((out.status_counts as Record<string, number>).connected, 2);
  assert.equal(out.total_accounts, 6);
  assert.equal(out.needs_attention, 2);
  assert.equal((out.statuses as string[]).length, 9);
  assert.deepEqual(out.tool_policies, ["allow", "ask_each_time", "read_only", "deny"]);
});

test("exceptions selects attention and visible open incidents", () => {
  const out = call("exceptions", {
    statuses: [S("degraded"), S("connected"), S("expired"), S("revoked")],
    incidents: [
      { status: S("open"), visible: true },
      { status: S("acknowledged"), visible: false },
      { status: S("resolved"), visible: true },
      { status: S("acknowledged"), visible: true },
    ],
  });
  assert.deepEqual(out.attention_indices, [0, 2]);
  assert.deepEqual(out.open_incident_indices, [0, 3]);
  assert.equal(out.needs_attention, 2);
  assert.equal(out.open_incident_count, 2);
});

test("activepieces connected precedence, probe degraded, revoked ignored", () => {
  const acct = (status: string, updated_at: number) => ({
    status: S(status),
    updated_at: { kind: "number", py_type: "float", value: updated_at },
  });
  assert.deepEqual(
    call("activepieces", { accounts: [acct("revoked", 9), acct("connected", 1)], probe_ok: true }),
    { status: "connected", status_kind: "str", status_label: "已连接（已验证）", verified: true, can_connect: false },
  );
  assert.equal(
    call("activepieces", { accounts: [acct("connected", 1)], probe_ok: false }).status,
    "degraded",
  );
  // No connected: latest updated_at among visible wins, ties keep first.
  assert.equal(
    call("activepieces", { accounts: [acct("expired", 5), acct("invalid", 5), acct("revoked", 99)], probe_ok: true }).status,
    "expired",
  );
  assert.deepEqual(
    call("activepieces", { accounts: [acct("revoked", 1)], probe_ok: false }),
    { status: "not_connected", status_kind: "str", status_label: "未连接", verified: false, can_connect: true },
  );
});

test("space mismatch refused", () => {
  assert.throws(
    () => call("summary", { statuses: [], space_id: "other" }),
    /space/,
  );
});
