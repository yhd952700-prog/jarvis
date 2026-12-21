import assert from "node:assert/strict";
import test from "node:test";
import { dispatchInboxTriage } from "./inbox-triage.ts";

function facts(extra: Record<string, unknown> = {}) {
  return {
    needle_hits: [
      Array(13).fill(0),
      Array(13).fill(0),
      Array(13).fill(0),
      Array(14).fill(0),
    ],
    high_hits: Array(9).fill(false),
    instruction_like: false,
    sentence_count: 1,
    title_present: true,
    ...extra,
  };
}

function call(params: Record<string, unknown>, space = "global_legacy") {
  return dispatchInboxTriage({
    space_id: space,
    method: "classify",
    params,
  }) as Record<string, unknown>;
}

test("other fallback, normal priority, points and draft plan", () => {
  assert.deepEqual(call(facts()), {
    category: "other",
    priority: "normal",
    reason_kind: "other",
    reason_needle_indices: [],
    instruction_reason: false,
    needs_owner_attention: false,
    point_sentence_count: 1,
    point_fallback_title: false,
    point_max_len: 160,
    draft_variant: "other",
    todo_variant: "other",
    subject_max: 80,
  });
});

test("title hit outweighs text hit and tie breaks by rule order", () => {
  const hits = [
    Array(13).fill(0),
    Array(13).fill(0),
    Array(13).fill(0),
    Array(14).fill(0),
  ];
  hits[0][0] = 1; // spam text hit: 3
  hits[3][0] = 2; // inquiry title hit: 4
  const verdict = call(facts({ needle_hits: hits }));
  assert.equal(verdict.category, "inquiry");
  assert.equal(verdict.priority, "high");
  assert.deepEqual(verdict.reason_needle_indices, [0]);

  const tie = [
    Array(13).fill(0),
    Array(13).fill(0),
    Array(13).fill(0),
    Array(14).fill(0),
  ];
  tie[0][1] = 1;
  tie[3][1] = 1;
  assert.equal(call(facts({ needle_hits: tie })).category, "spam");
  assert.equal(call(facts({ needle_hits: tie })).priority, "low");
  assert.equal(call(facts({ needle_hits: tie })).draft_variant, "");
  assert.equal(call(facts({ needle_hits: tie })).todo_variant, "");
});

test("instruction-like forces high and owner attention", () => {
  const verdict = call(facts({ instruction_like: true }));
  assert.equal(verdict.priority, "high");
  assert.equal(verdict.instruction_reason, true);
  assert.equal(verdict.needs_owner_attention, true);
});

test("high hint lifts spam to high; points cap and title fallback", () => {
  const hits = [
    Array(13).fill(0),
    Array(13).fill(0),
    Array(13).fill(0),
    Array(14).fill(0),
  ];
  hits[0][0] = 2;
  const high = Array(9).fill(false);
  high[0] = true;
  const verdict = call(
    facts({ needle_hits: hits, high_hits: high, sentence_count: 9 }),
  );
  assert.equal(verdict.priority, "high");
  assert.equal(verdict.point_sentence_count, 5);
  const fallback = call(facts({ sentence_count: 0, title_present: true }));
  assert.equal(fallback.point_sentence_count, 0);
  assert.equal(fallback.point_fallback_title, true);
  const none = call(facts({ sentence_count: 0, title_present: false }));
  assert.equal(none.point_fallback_title, false);
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () => call(facts({ space_id: "sp-other" })),
    /space/,
  );
  assert.throws(
    () =>
      dispatchInboxTriage({
        space_id: "global_legacy",
        method: "nope",
        params: facts(),
      }),
    /unknown inbox triage method/,
  );
  assert.throws(() => call(facts(), ""), /space_id is required/);
});
