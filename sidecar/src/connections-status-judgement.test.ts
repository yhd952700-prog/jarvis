import assert from "node:assert/strict";
import test from "node:test";
import {
  dispatchConnectionsStatus,
} from "./connections-status-judgement.ts";

function call(params: Record<string, unknown>, space = "global_legacy") {
  return dispatchConnectionsStatus({
    space_id: space, method: "connections_status", params,
  });
}

test("meet derivation status and missing kinds", () => {
  const base = call({
    phase: "meet", status_configured: true,
    missing_configured: true, missing_truthy: null,
  });
  assert.equal(base.status, "configured");
  assert.equal(base.missing_kind, "empty");
  assert.equal(
    call({
      phase: "meet", status_configured: false,
      missing_configured: false, missing_truthy: true,
    }).missing_kind,
    "first",
  );
  assert.equal(
    call({
      phase: "meet", status_configured: false,
      missing_configured: false, missing_truthy: false,
    }).missing_kind,
    "default",
  );
  // Second and third configured probes may disagree.
  const split = call({
    phase: "meet", status_configured: true,
    missing_configured: false, missing_truthy: false,
  });
  assert.equal(split.status, "configured");
  assert.equal(split.missing_kind, "default");
});

test("statuses plan seven entries source mapping and slot order", () => {
  const verdict = call({
    phase: "statuses",
    counts: { google_gmail: 3, google_calendar: 3, github: 2, whatsapp: 2, slack: 2 },
    meet: {
      status_configured: false, missing_configured: false,
      missing_truthy: true,
    },
  });
  assert.deepEqual(
    (verdict.entries as Array<Record<string, unknown>>)
      .map((entry) => entry.source),
    ["google_gmail", "google_calendar", "github", "whatsapp", "slack",
     "meet", "jiefuai"],
  );
  assert.deepEqual(verdict.slot_order, [
    "platform", "display_name", "source",
    "capabilities", "not_connected_note",
  ]);
});

test("lookup first match wins, no match is null", () => {
  assert.deepEqual(call({
    phase: "lookup",
    matches: [false, false, true, true, false, false, false],
  }), { action: "lookup", index: 2 });
  assert.deepEqual(call({
    phase: "lookup",
    matches: [false, false, false, false, false, false, false],
  }), { action: "lookup", index: null });
});

test("bad facts and space mismatch refuse", () => {
  assert.throws(() => call({
    phase: "meet", status_configured: true,
    missing_configured: true, missing_truthy: true,
  }));
  assert.throws(() => call(
    { phase: "jiefuai", space_id: "other" }));
  assert.throws(() => dispatchConnectionsStatus({
    space_id: "", method: "connections_status",
    params: { phase: "jiefuai" },
  }));
});
