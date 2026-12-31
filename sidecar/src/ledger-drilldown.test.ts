import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchLedgerDrilldown,
  LedgerDrilldownCoreError,
} from "./ledger-drilldown.ts";

const intFact = (truthy: boolean, value: string | null, error: string | null = null) => ({
  truthy,
  value,
  error,
});
const filter = (truthy: boolean, kind: string, code: number | null) => ({
  truthy,
  kind,
  code,
});
const noFilter = () => filter(false, "other", null);
const row = (over: Record<string, unknown> = {}) => ({
  bad: null,
  actor_code: 0,
  session_code: 0,
  correlation_code: 0,
  model_code: 0,
  key_code: 0,
  created_rank: 0,
  total: intFact(true, "150"),
  tokens_in: intFact(true, "100"),
  tokens_out: intFact(true, "50"),
  ...over,
});
const judge = (params: Record<string, unknown>) =>
  dispatchLedgerDrilldown({
    space_id: "global_legacy",
    method: "judge",
    params: {
      rows: [],
      bot: noFilter(),
      task: noFilter(),
      model: noFilter(),
      key_id: noFilter(),
      since: noFilter(),
      until: noFilter(),
      limit: intFact(true, "200"),
      ...params,
    },
  }) as any;

test("filters, token fallback, limit and total", () => {
  const out = judge({
    bot: filter(true, "str", 1),
    since: filter(true, "str", 2),
    until: filter(true, "str", 5),
    limit: intFact(true, "2"),
    rows: [
      row({ actor_code: 0, created_rank: 3 }),
      row({ actor_code: 1, created_rank: 1 }),
      row({
        actor_code: 1,
        created_rank: 2,
        total: intFact(false, "0"),
        tokens_in: intFact(true, "7"),
        tokens_out: intFact(false, null, "TypeError"),
      }),
      row({ actor_code: 1, created_rank: 5, total: intFact(true, "-3") }),
      row({ actor_code: 1, created_rank: 5, total: intFact(true, "999") }),
    ],
  });
  assert.equal(out.error, null);
  assert.equal(out.count, 2);
  assert.equal(out.total_tokens, "4");
  assert.deepEqual(
    out.items.map((i: any) => [i.index, i.total_tokens]),
    [
      [2, "7"],
      [3, "-3"],
    ],
  );
});

test("task matches session or correlation; non-string filter never matches", () => {
  const out = judge({
    task: filter(true, "str", 9),
    rows: [
      row({ session_code: 9, correlation_code: 1 }),
      row({ session_code: 1, correlation_code: 9 }),
      row({ session_code: 1, correlation_code: 2 }),
    ],
  });
  assert.deepEqual(out.items.map((i: any) => i.index), [0, 1]);
  const none = judge({
    bot: filter(true, "other", null),
    rows: [row()],
  });
  assert.equal(none.count, 0);
});

test("conversion errors surface in old evaluation order", () => {
  // Filtered-out row never converts tokens; bad limit only
  // evaluated after a kept row.
  const filtered = judge({
    bot: filter(true, "str", 5),
    limit: intFact(true, null, "ValueError"),
    rows: [row({ total: intFact(true, null, "OverflowError") })],
  });
  assert.equal(filtered.error, null);
  assert.equal(filtered.count, 0);
  const badLimit = judge({
    limit: intFact(true, null, "ValueError"),
    rows: [row()],
  });
  assert.equal(badLimit.error, "ValueError");
  const badSince = judge({
    since: filter(true, "other", null),
    rows: [row()],
  });
  assert.equal(badSince.error, "TypeError");
  const badRowAfterLimit = judge({
    limit: intFact(true, "1"),
    rows: [row(), row({ bad: "list" })],
  });
  assert.equal(badRowAfterLimit.error, null);
  assert.equal(badRowAfterLimit.count, 1);
  const badRow = judge({ rows: [row({ bad: "list" })] });
  assert.equal(badRow.error, "AttributeError");
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () =>
      dispatchLedgerDrilldown({
        space_id: "global_legacy",
        method: "judge",
        params: { space_id: "other" },
      }),
    LedgerDrilldownCoreError,
  );
  assert.throws(
    () =>
      dispatchLedgerDrilldown({ space_id: "", method: "judge", params: {} }),
    LedgerDrilldownCoreError,
  );
  assert.throws(
    () =>
      dispatchLedgerDrilldown({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    LedgerDrilldownCoreError,
  );
});
