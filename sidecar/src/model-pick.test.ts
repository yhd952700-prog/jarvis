import assert from "node:assert/strict";
import test from "node:test";

import { ModelPickCoreError, dispatchModelPick } from "./model-pick.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchModelPick({
    space_id: "global_legacy",
    method,
    params,
  }) as any;
const priced = (value: number) => ({
  present: true,
  error: null,
  kind: "finite",
  value,
});
const unpriced = { present: false, error: null, kind: "finite", value: null };
const pick = (params: Record<string, unknown>) => call("pick", params);

test("light picks cheapest priced, tie keeps first, savings rounded", () => {
  const v = pick({
    difficulty: "light",
    estimated_tokens: 1256,
    candidates: [priced(0.005), priced(0.0004), priced(0.0004)],
    reference: priced(0.005),
  });
  assert.equal(v.difficulty, "light");
  assert.equal(v.picked_index, 1);
  assert.equal(v.picked_is_reference, false);
  assert.equal(v.reason_kind, "light_cheapest");
  assert.equal(v.price_known, true);
  assert.equal(v.note_kind, "none");
  assert.deepEqual(v.savings, {
    kind: "finite",
    value: 0.005778,
    neg_zero: false,
  });
});

test("light all unpriced picks first; unknown price never zero", () => {
  const v = pick({
    difficulty: "light",
    estimated_tokens: 300,
    candidates: [unpriced, unpriced],
    reference: unpriced,
  });
  assert.equal(v.picked_index, 0);
  assert.equal(v.reason_kind, "light_unpriced");
  assert.equal(v.savings, null);
  assert.equal(v.price_known, false);
  assert.equal(v.note_kind, "missing_reference");
});

test("hard and pinned use reference, no downgrade", () => {
  for (const difficulty of ["hard", "pinned", "other"]) {
    const v = pick({
      difficulty,
      estimated_tokens: 1000,
      candidates: [priced(0.0004)],
      reference: priced(0.005),
    });
    assert.equal(v.picked_is_reference, true);
    assert.equal(v.reason_kind, "hard_reference");
    assert.deepEqual(v.savings, {
      kind: "finite",
      value: 0,
      neg_zero: false,
    });
  }
  assert.equal(
    pick({
      difficulty: "pinned",
      estimated_tokens: 1,
      candidates: [priced(1)],
      reference: priced(1),
    }).difficulty,
    "hard",
  );
});

test("empty pool verdict", () => {
  const v = pick({
    difficulty: "pinned",
    estimated_tokens: 258,
    candidates: [],
    reference: null,
  });
  assert.equal(v.empty, true);
  assert.equal(v.difficulty, "hard");
  assert.equal(v.reason_kind, "empty");
  assert.equal(v.note_kind, "empty");
  assert.equal(v.savings, null);
  assert.equal(v.price_known, false);
});

test("missing picked price note; null reference falls to first candidate", () => {
  const v = pick({
    difficulty: "light",
    estimated_tokens: 100,
    candidates: [unpriced],
    reference: null,
  });
  // reference = candidate 0 (unpriced) -> missing reference wins the note.
  assert.equal(v.reference_index, 0);
  assert.equal(v.note_kind, "missing_reference");
  const v2 = pick({
    difficulty: "light",
    estimated_tokens: 100,
    candidates: [unpriced, priced(0.001)],
    reference: priced(0.005),
  });
  assert.equal(v2.picked_index, 1);
  assert.equal(v2.price_known, true);
});

test("reference fallback: most expensive priced, else first, else null", () => {
  assert.equal(
    call("reference", {
      candidates: [priced(0.001), unpriced, priced(0.009), priced(0.009)],
    }).reference_index,
    2,
  );
  assert.equal(
    call("reference", { candidates: [unpriced, unpriced] }).reference_index,
    0,
  );
  assert.equal(call("reference", { candidates: [] }).reference_index, null);
});

test("NaN price min/max keep first like Python", () => {
  const nan = { present: true, error: null, kind: "nan", value: null };
  const v = pick({
    difficulty: "light",
    estimated_tokens: 1000,
    candidates: [nan, priced(0.001)],
    reference: priced(0.005),
  });
  assert.equal(v.picked_index, 0);
  assert.equal(v.savings.kind, "nan");
  assert.equal(
    call("reference", { candidates: [nan, priced(9)] }).reference_index,
    0,
  );
  assert.equal(
    call("reference", { candidates: [priced(9), nan] }).reference_index,
    0,
  );
});

test("conversion errors only when the judgement touches the price", () => {
  const bad = { present: true, error: "ValueError", kind: "finite", value: null };
  // hard: unpicked bad candidate untouched.
  const v = pick({
    difficulty: "hard",
    estimated_tokens: 100,
    candidates: [bad],
    reference: priced(0.005),
  });
  assert.equal(v.error, null);
  // light: min touches every priced candidate.
  assert.equal(
    pick({
      difficulty: "light",
      estimated_tokens: 100,
      candidates: [priced(0.001), bad],
      reference: priced(0.005),
    }).error,
    "ValueError",
  );
  // savings: reference float() before picked float().
  assert.equal(
    pick({
      difficulty: "hard",
      estimated_tokens: 100,
      candidates: [priced(0.001)],
      reference: bad,
    }).error,
    "ValueError",
  );
  assert.equal(call("reference", { candidates: [bad] }).error, "ValueError");
});

test("space claim mismatch refused; unknown method refused", () => {
  assert.throws(
    () =>
      call("pick", {
        space_id: "other-space",
        difficulty: "light",
        estimated_tokens: 1,
        candidates: [],
        reference: null,
      }),
    ModelPickCoreError,
  );
  assert.throws(() => call("nope", {}), ModelPickCoreError);
});
