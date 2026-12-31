import assert from "node:assert/strict";
import test from "node:test";
import {
  dispatchMarketIntel,
} from "./market-intel-judgement.ts";

function call(params: Record<string, unknown>, space = "space-a") {
  return dispatchMarketIntel({
    space_id: space, method: "market_intel", params,
  });
}

test("gate phases refuse in legacy order shapes", () => {
  assert.equal(call(
    { phase: "space", space_blank: true }, "global_legacy",
  ).action, "refuse_space");
  assert.equal(call({ phase: "space", space_blank: false }).action,
    "space_ok");
  assert.equal(call({
    phase: "entries_gate", entries_is_list: false, entries_len: 0,
  }).action, "refuse_entries");
  assert.equal(call({
    phase: "entries_gate", entries_is_list: true, entries_len: 2001,
  }).action, "refuse_entries");
  assert.equal(call({
    phase: "entries_gate", entries_is_list: true, entries_len: 2000,
  }).action, "entries_ok");
  assert.equal(call({
    phase: "topics_gate", topics_is_dict: true, topics_len: 51,
  }).action, "refuse_topics");
  assert.equal(call({
    phase: "limit_gate", limit_is_int: true, limit_below_one: true,
  }).action, "refuse_limit");
  assert.equal(call({
    phase: "limit_gate", limit_is_int: true, limit_below_one: false,
  }).action, "limit_ok");
});

test("digest drops foreign, blank and duplicates", () => {
  const verdict = call({
    phase: "digest",
    rows: [
      {
        is_dict: true, entry_index: 0, owner_nonempty: true,
        owner_eq_space: true, title_nonempty: true, title_id: 0,
        topic_matches: [true, false], source_nonempty: true,
        summary_nonempty: true,
      },
      {
        is_dict: true, entry_index: 1, owner_nonempty: true,
        owner_eq_space: true, title_nonempty: true, title_id: 0,
        topic_matches: [], source_nonempty: false,
        summary_nonempty: false,
      },
      {
        is_dict: true, entry_index: 2, owner_nonempty: true,
        owner_eq_space: false, title_nonempty: false, title_id: -1,
        topic_matches: [], source_nonempty: false,
        summary_nonempty: false,
      },
      {
        is_dict: true, entry_index: 3, owner_nonempty: false,
        owner_eq_space: null, title_nonempty: false, title_id: -1,
        topic_matches: [], source_nonempty: false,
        summary_nonempty: false,
      },
      {
        is_dict: true, entry_index: 4, owner_nonempty: false,
        owner_eq_space: null, title_nonempty: true, title_id: 1,
        topic_matches: [false, false], source_nonempty: false,
        summary_nonempty: false,
      },
    ],
  });
  assert.equal(verdict.duplicates_dropped, 1);
  assert.equal(verdict.foreign_dropped, 1);
  assert.equal(verdict.summary_limit, 500);
  assert.deepEqual(verdict.items, [
    {
      entry_index: 0, topics: [0], has_tag: true,
      has_source: true, has_summary: true,
    },
    {
      entry_index: 4, topics: [], has_tag: false,
      has_source: false, has_summary: false,
    },
  ]);
});

test("digest limit slice and huge limit text", () => {
  const row = (index: number) => ({
    is_dict: true, entry_index: index, owner_nonempty: false,
    owner_eq_space: null, title_nonempty: true, title_id: index,
    topic_matches: [], source_nonempty: false,
    summary_nonempty: false,
  });
  assert.equal(row(0).entry_index, 0);
  const one = call({
    phase: "slice", limit_text: "1", item_count: 3,
  });
  assert.equal(one.kept, 1);
  const huge = call({
    phase: "slice",
    limit_text: "100000000000000000000000000000",
    item_count: 3,
  });
  assert.equal(huge.kept, 3);
  assert.equal(call({
    phase: "slice", limit_text: "-1", item_count: 3,
  }).kept, 2);
  assert.equal(call({
    phase: "slice", limit_text: "-9", item_count: 3,
  }).kept, 0);
  assert.equal(call({
    phase: "finish", total_in: 3,
  }).total_in, 3);
});

test("non-dict entry refuses", () => {
  const verdict = call({
    phase: "digest",
    rows: [{ is_dict: false }],
  });
  assert.equal(verdict.action, "refuse_entry");
});

test("space guard and bad facts fail closed", () => {
  assert.throws(
    () => call({ phase: "space", space_blank: false }, ""),
    /space_id is required/,
  );
  assert.throws(
    () => call({
      phase: "slice", limit_text: "x", item_count: 0,
    }),
    /not decimal text/,
  );
  assert.throws(
    () => dispatchMarketIntel({
      space_id: "space-a", method: "market_intel",
      params: { phase: "space", space_blank: false, space_id: "other" },
    }),
    /does not match envelope/,
  );
});
