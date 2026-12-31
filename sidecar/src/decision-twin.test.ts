import assert from "node:assert/strict";
import test from "node:test";

import { dispatchDecisionTwin } from "./decision-twin.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchDecisionTwin({ space_id: "s1", method, params });
}
const txt = (text: string) => ({ kind: "text", text });

test("add: consent gate first, then kind, empty, length", () => {
  assert.deepEqual(
    call("add", { consent_is_true: false, kind: txt("bogus"), clean_length: 0 }),
    { ok: false, reason: "consent_required" },
  );
  assert.deepEqual(
    call("add", { consent_is_true: true, kind: txt("bogus"), clean_length: 0 }),
    { ok: false, reason: "unknown_kind" },
  );
  assert.deepEqual(
    call("add", { consent_is_true: true, kind: { kind: "other" }, clean_length: 5 }),
    { ok: false, reason: "unknown_kind" },
  );
  assert.deepEqual(
    call("add", { consent_is_true: true, kind: txt("boundary"), clean_length: 0 }),
    { ok: false, reason: "empty_text" },
  );
  assert.deepEqual(
    call("add", { consent_is_true: true, kind: txt("boundary"), clean_length: 501 }),
    { ok: false, reason: "text_too_long" },
  );
  assert.deepEqual(
    call("add", { consent_is_true: true, kind: txt("relationship"), clean_length: 500 }),
    { ok: true, reason: null },
  );
});

test("delete: kept indices, deleted flag, clear-key only when emptied", () => {
  assert.deepEqual(
    call("delete", { rows: [{ id_matches: false }, { id_matches: true }, { id_matches: false }] }),
    { deleted: true, kept_indices: [0, 2], clear_key: false },
  );
  assert.deepEqual(
    call("delete", { rows: [{ id_matches: false }] }),
    { deleted: false, kept_indices: [0], clear_key: false },
  );
  assert.deepEqual(
    call("delete", { rows: [{ id_matches: true }] }),
    { deleted: true, kept_indices: [], clear_key: true },
  );
  assert.deepEqual(
    call("delete", { rows: [] }),
    { deleted: false, kept_indices: [], clear_key: false },
  );
});

test("clear: count and clear-key judgement", () => {
  assert.deepEqual(call("clear", { row_count: 3 }), { count: 3, clear_key: true });
  assert.deepEqual(call("clear", { row_count: 0 }), { count: 0, clear_key: false });
});

test("summary: three-kind counts, unknown kinds only in total", () => {
  assert.deepEqual(
    call("summary", {
      rows: [
        { kind: txt("decision_style") },
        { kind: txt("decision_style") },
        { kind: txt("boundary") },
        { kind: txt("bogus") },
        { kind: { kind: "other" } },
      ],
    }),
    {
      total: 5,
      counts: { decision_style: 2, relationship: 0, boundary: 1 },
      consent_required: true,
    },
  );
});

test("summary: unhashable stored kind refuses (Python TypeError)", () => {
  assert.throws(
    () => call("summary", { rows: [{ kind: { kind: "unhashable" } }] }),
    /unhashable/,
  );
});

test("space guard: payload cross-space claim refused", () => {
  assert.throws(
    () =>
      dispatchDecisionTwin({
        space_id: "s1",
        method: "clear",
        params: { row_count: 0, decision_twin_space_id: "s2" },
      }),
    /space/,
  );
});
