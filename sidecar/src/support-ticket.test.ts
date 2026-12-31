import assert from "node:assert/strict";
import test from "node:test";

import {
  SupportTicketCoreError,
  dispatchSupportTicket,
} from "./support-ticket.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchSupportTicket({ space_id: "global_legacy", method, params });

test("create: empty subject refused, caps/default/initial judged", () => {
  assert.deepEqual(
    call("create", { subject_empty: true, category_empty: false }),
    { valid: false, kind: "subject_empty" },
  );
  assert.deepEqual(
    call("create", { subject_empty: false, category_empty: true }),
    {
      valid: true,
      subject_cap: 200,
      body_cap: 8000,
      category_cap: 64,
      use_default_category: true,
      default_category: "feedback",
      initial_status: "open",
    },
  );
});

test("transition: table, closed terminal, unknown refused first", () => {
  assert.deepEqual(
    call("transition", { current: "open", new_status: "in_progress" }),
    { valid: true, status: "in_progress", set_closed: false },
  );
  assert.deepEqual(
    call("transition", { current: "open", new_status: "closed" }),
    { valid: true, status: "closed", set_closed: true },
  );
  assert.deepEqual(
    call("transition", { current: "closed", new_status: "open" }),
    { valid: false, kind: "invalid_transition" },
  );
  assert.deepEqual(
    call("transition", { current: "done", new_status: "closed" }),
    { valid: false, kind: "invalid_transition" },
  );
  assert.deepEqual(
    call("transition", { current: "open", new_status: "done" }),
    { valid: false, kind: "unknown_status" },
  );
  assert.deepEqual(call("check_status", { status: "" }), {
    valid: false,
    kind: "unknown_status",
  });
});

test("list: filter validation, filter and rank order with ties", () => {
  const items = [
    { status: "open", created_rank: 1 },
    { status: "closed", created_rank: 3 },
    { status: "open", created_rank: 3 },
    { status: null, created_rank: 2 },
  ];
  assert.deepEqual(call("list", { has_filter: false, items }), {
    valid: true,
    order: [1, 2, 3, 0],
  });
  assert.deepEqual(
    call("list", { has_filter: true, status: "open", items }),
    { valid: true, order: [2, 0] },
  );
  assert.deepEqual(
    call("list", { has_filter: true, status: "", items }),
    { valid: false, kind: "unknown_status" },
  );
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () => dispatchSupportTicket({
      space_id: "", method: "create", params: {},
    }),
    SupportTicketCoreError,
  );
  assert.throws(
    () => call("create", {
      subject_empty: false, support_ticket_space_id: "other",
    }),
    SupportTicketCoreError,
  );
  assert.throws(
    () => dispatchSupportTicket({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    SupportTicketCoreError,
  );
});
