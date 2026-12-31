import assert from "node:assert/strict";
import test from "node:test";
import { dispatchContractExpiry } from "./contract-expiry.ts";

function call(
  method: string,
  params: Record<string, unknown>,
  space = "sp-a",
) {
  return dispatchContractExpiry({
    space_id: space,
    method,
    params,
  }) as Record<string, unknown>;
}

function row(extra: Record<string, unknown> = {}) {
  return {
    space_match: true,
    id_match: false,
    status_active: true,
    expiry_valid: true,
    expiry_ordinal: 739000,
    expiry_rank: 0,
    lead: 30,
    notified_matches: false,
    ...extra,
  };
}

test("register validation order and truncation plan", () => {
  assert.deepEqual(
    call("register", {
      space_present: true,
      title_present: true,
      date_valid: true,
      lead_state: "ok",
      lead: 30,
    }),
    { state: "ok", lead: 30, title_max: 200, counterparty_max: 200 },
  );
  for (const [params, reason] of [
    [{ space_present: false }, "space_missing"],
    [{ space_present: true, title_present: false }, "title_empty"],
    [
      { space_present: true, title_present: true, date_valid: false },
      "date_invalid",
    ],
    [
      {
        space_present: true,
        title_present: true,
        date_valid: true,
        lead_state: "ok",
        lead: -1,
      },
      "lead_negative",
    ],
  ] as const) {
    assert.throws(
      () => call("register", { ...params }),
      (error: Error & { reason?: string }) => error.reason === reason,
    );
  }
});

test("due window, days_left and ordering", () => {
  const verdict = call("due", {
    space_present: true,
    today_valid: true,
    today_ordinal: 738974,
    rows: [
      row({ expiry_ordinal: 739000, lead: 30 }),
      row({ expiry_ordinal: 739100, lead: 30 }),
      row({ expiry_ordinal: 738969, lead: 30 }),
      row({ space_match: false, expiry_ordinal: 738970 }),
      row({ status_active: false, expiry_ordinal: 738970 }),
    ],
  });
  assert.deepEqual(verdict.rows, [
    { index: 2, days_left: -5 },
    { index: 0, days_left: 26 },
  ]);
});

test("poll notify-once decision", () => {
  const verdict = call(
    "poll",
    {
      today_valid: true,
      today_ordinal: 738974,
      rows: [
        row({ expiry_ordinal: 739000 }),
        row({ expiry_ordinal: 739000, notified_matches: true }),
        row({ expiry_ordinal: 739100 }),
      ],
    },
    "global_legacy",
  );
  assert.deepEqual(verdict.rows, [
    { index: 0, days_left: 26, due: true, notify: true },
    { index: 1, days_left: 26, due: true, notify: false },
    { index: 2, days_left: 126, due: false, notify: false },
  ]);
});

test("space guard refuses cross-space payload claim", () => {
  assert.throws(
    () => call("list", { space_present: true, rows: [], space_id: "sp-b" }),
    (error: Error & { reason?: string }) =>
      error.reason === "space_mismatch",
  );
});
