import assert from "node:assert/strict";
import test from "node:test";

import { dispatchSearchFusion, SearchFusionCoreError } from "./search-fusion.ts";

const fact = (value: unknown) => {
  if (value === null || value === undefined)
    return { kind: "null", value: null, truthy: false };
  if (typeof value === "boolean")
    return { kind: "bool", value, truthy: value };
  if (typeof value === "number")
    return Number.isInteger(value)
      ? { kind: "int", value: String(value), truthy: value !== 0 }
      : { kind: "float", value, truthy: value !== 0 };
  if (typeof value === "string")
    return { kind: "string", value, truthy: value.length > 0 };
  return { kind: "other", value: null, truthy: true };
};

const judge = (params: Record<string, unknown>) =>
  dispatchSearchFusion({
    space_id: "global_legacy",
    method: "judge",
    params,
  }) as any;

// codes: a=0 rank0, b=1 rank1, c=2 rank2, d=3 rank3
const entry = (code: number, weight?: unknown) =>
  weight === undefined
    ? { code, rank: code }
    : { code, rank: code, weight: fact(weight) };

test("weighted fusion: strong lexical hit wins, duplicates accumulate", () => {
  const out = judge({
    mode: "weighted",
    rrf_k: fact(60),
    lists: [
      [entry(0), entry(1), entry(2), entry(3)],
      [entry(3, 1.0), entry(0, 0.25), entry(1, 0.2)],
    ],
  });
  assert.equal(out.error, null);
  assert.equal(out.items[0].code, 3);
  const byCode = new Map(out.items.map((i: any) => [i.code, Number(i.score)]));
  assert.equal(byCode.get(3), 1 / 64 + 1 / 61);
  assert.equal(byCode.get(0), 1 / 61 + 0.25 / 62);
});

test("plain fusion: tie broken by id rank, no k validation", () => {
  const out = judge({
    mode: "plain",
    rrf_k: fact(0),
    lists: [[entry(1), entry(0)], [entry(0), entry(2)]],
  });
  assert.equal(out.error, null);
  assert.deepEqual(out.items.map((i: any) => i.code), [0, 1, 2]);
  assert.equal(Number(out.items[0].score), 1 / 2 + 1 / 1);
});

test("weighted validation errors keep Python error classes", () => {
  const badWeight = judge({
    mode: "weighted", rrf_k: fact(60),
    lists: [[], [entry(0, 2.0)]],
  });
  assert.equal(badWeight.error, "ValueError");
  const badK = judge({
    mode: "weighted", rrf_k: fact(true), lists: [[], []],
  });
  assert.equal(badK.error, "ValueError");
  const zeroDiv = judge({
    mode: "plain", rrf_k: fact(-1), lists: [[entry(0)]],
  });
  assert.equal(zeroDiv.error, "ZeroDivisionError");
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () => dispatchSearchFusion({
      space_id: "global_legacy", method: "judge",
      params: { space_id: "other" },
    }),
    SearchFusionCoreError,
  );
  assert.throws(
    () => dispatchSearchFusion({
      space_id: "", method: "judge", params: {},
    }),
    SearchFusionCoreError,
  );
  assert.throws(
    () => dispatchSearchFusion({
      space_id: "global_legacy", method: "nope", params: {},
    }),
    SearchFusionCoreError,
  );
});
