import assert from "node:assert/strict";
import test from "node:test";

import {
  DateShapeCoreError,
  dispatchDateShape,
} from "./date-shape-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchDateShape({
    space_id: "global_legacy",
    method: "date_shape_judgement",
    params,
  });
}

function facts(skeleton: string): Record<string, unknown> {
  return { value_kind: "str", skeleton };
}

test("year-first shapes judge yearfirst", () => {
  for (const skeleton of [
    "0000-00-00",
    "0000/0/0",
    "00000000",
    "AAnAArA 0, 0000",
    "0nd AAnAArA 0000",
    "0-AAn-0000",
    "0000-00-00T00:00:00Z",
    "0000-00-00 00:00 +0000",
    "0000-00-00 00:00:00.000000 UTC",
    "0000-00-00 00:00 GMT",
  ]) {
    assert.deepEqual(call(facts(skeleton)), { action: "yearfirst" });
  }
});

test("slash d/m/Y shape judges dayfirst first", () => {
  assert.deepEqual(call(facts("00/00/0000")), { action: "dayfirst" });
  assert.deepEqual(call(facts("0/0/0000 00:00")), {
    action: "dayfirst",
  });
});

test("incomplete or trailing-garbage shapes refuse", () => {
  for (const skeleton of [
    "",
    "0000",
    "0000-00",
    "00/00/00",
    "0000-00-00X",
    "AA 0 0000",
    "0000-00-00 000:00",
    "0000-00-00T00:00:00.0000000",
  ]) {
    assert.deepEqual(call(facts(skeleton)), { action: "refuse" });
  }
  assert.deepEqual(call({ value_kind: "other" }), {
    action: "refuse",
  });
});

test("legacy trailing-newline quirk preserved", () => {
  assert.deepEqual(call(facts("0000-00-00N")), {
    action: "yearfirst",
  });
  assert.deepEqual(call(facts("00/00/0000N")), { action: "dayfirst" });
  assert.deepEqual(call(facts("0000-00-00NN")), { action: "refuse" });
});

test("strip probe error source is selected for local re-raise", () => {
  assert.deepEqual(
    call({ value_kind: "str", skeleton: "", error_source: "strip_probe" }),
    { action: "raise", source: "strip_probe" },
  );
  assert.throws(
    () => call({ value_kind: "str", skeleton: "", error_source: "x" }),
    DateShapeCoreError,
  );
});

test("space guard, bad facts and unknown method refuse", () => {
  assert.throws(
    () =>
      dispatchDateShape({
        space_id: "global_legacy",
        method: "date_shape_judgement",
        params: { ...facts("0000-00-00"), space_id: "space-a" },
      }),
    DateShapeCoreError,
  );
  assert.throws(
    () =>
      dispatchDateShape({
        space_id: "",
        method: "date_shape_judgement",
        params: facts("0000-00-00"),
      }),
    DateShapeCoreError,
  );
  assert.throws(() => call({ value_kind: "str", skeleton: 42 }),
    DateShapeCoreError);
  assert.throws(() => call({ value_kind: "str", skeleton: "2026" }),
    DateShapeCoreError);
  assert.throws(
    () =>
      dispatchDateShape({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    DateShapeCoreError,
  );
});
