import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSkillDependency } from "./skill-dependency-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchSkillDependency({
    space_id: "global_legacy", method, params,
  });
}

function item(over: Record<string, unknown> = {}) {
  return {
    kind: "str", conv_ref: null, sep_error: false,
    version_error: false, name_present: true,
    constraint_present: false, constraint_ok: true, constraint_ref: null,
    name_token: 1, casefold_ref: null,
    ...over,
  };
}

test("normalize keeps first of casefold duplicates", () => {
  assert.deepEqual(call("normalize", {
    raw_kind: "list", iter_ref: null,
    items: [item(), item({ name_token: 1 }), item({ name_token: 2 })],
  }), { outcome: "ok", keep: [0, 2] });
});

test("normalize rejects bad constraint before dedup", () => {
  assert.deepEqual(call("normalize", {
    raw_kind: "list", iter_ref: null,
    items: [item(), item({ constraint_present: true, constraint_ok: false })],
  }), { outcome: "invalid", code: "constraint_unparsable", index: 1 });
});

test("normalize cap after dedup", () => {
  const items = Array.from({ length: 21 }, (_, i) =>
    item({ name_token: i }));
  assert.deepEqual(call("normalize", {
    raw_kind: "list", iter_ref: null, items,
  }), { outcome: "invalid", code: "too_many", count: 21 });
});

test("check statuses and last record wins", () => {
  const verdict = call("check", {
    exclude_present: false, exclude_token: -1,
    records_iter_ref: null, deps_bool_ref: null, deps_iter_ref: null,
    records: [
      { id_ref: null, id_token: 1, name_ref: null, name_token: 1,
        version_present: true },
      { id_ref: null, id_token: 2, name_ref: null, name_token: 1,
        version_present: false },
    ],
    deps: [
      { conv_ref: null, casefold_ref: null, name_token: 1,
        constraint_present: true, version_ref: null, version_ok: null },
      { conv_ref: null, casefold_ref: null, name_token: 9,
        constraint_present: false, version_ref: null, version_ok: null },
    ],
  });
  assert.deepEqual(verdict, {
    outcome: "ok",
    rows: [
      { status: "version_unmet", note_kind: "uncomparable",
        problem: true, found_index: 1 },
      { status: "missing", note_kind: "missing",
        problem: true, found_index: -1 },
    ],
  });
});

test("dependents selects matching records once", () => {
  assert.deepEqual(call("dependents", {
    target_ref: null, target_token: 5,
    exclude_present: true, exclude_token: 3,
    records_iter_ref: null,
    records: [
      { id_ref: null, id_token: 1, deps_ref: null, deps_iter_ref: null,
        refill_ref: null,
        deps: [{ conv_ref: null, name_token: 5 },
               { conv_ref: null, name_token: 5 }] },
      { id_ref: null, id_token: 3, deps_ref: null, deps_iter_ref: null,
        refill_ref: null,
        deps: [{ conv_ref: null, name_token: 5 }] },
    ],
  }), { outcome: "ok", indices: [0] });
});

test("space mismatch refused", () => {
  assert.throws(
    () => call("normalize", { space_id: "other", raw_kind: "none" }),
    /space/);
});
