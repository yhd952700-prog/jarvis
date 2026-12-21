import assert from "node:assert/strict";
import test from "node:test";

import { dispatchRssStatus, RssStatusCoreError } from "./rss-status.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchRssStatus({ space_id: "sp-a", method, params }) as any;
const stamp = (value: number | null, kind = "finite", error: string | null = null) =>
  ({ kind, value, error });
const entry = (
  space_code: number,
  published: unknown,
  fetched: unknown,
  extra: Record<string, unknown> = {},
) => ({ space_code, published, fetched, has_title: true, published_truthy: true, ...extra });

test("entries: space filter, descending tuple sort, limit slice", () => {
  const out = call("entries", {
    space_code: 1,
    entries: [
      entry(1, stamp(10), stamp(1)),
      entry(2, stamp(99), stamp(99)),
      entry(1, stamp(10), stamp(5)),
      entry(1, stamp(20), stamp(0)),
    ],
    limit: { truthy: true, value: "2", error: null },
  });
  assert.deepEqual(out.kept, [3, 2]);
  assert.equal(out.error, null);
});

test("entries: falsy limit empties, negative limit empties, bad kept stamp errors first", () => {
  const base = {
    space_code: 1,
    entries: [entry(1, stamp(null, "finite", "ValueError"), stamp(1))],
  };
  assert.equal(
    call("entries", { ...base, limit: { truthy: false, value: null, error: null } }).error,
    "ValueError",
  );
  const ok = {
    space_code: 1,
    entries: [entry(1, stamp(1), stamp(1))],
  };
  assert.deepEqual(
    call("entries", { ...ok, limit: { truthy: true, value: "-3", error: null } }).kept,
    [],
  );
  assert.equal(
    call("entries", { ...ok, limit: { truthy: true, value: null, error: "TypeError" } }).error,
    "TypeError",
  );
});

test("status: counts, failing, latest pick and title gate", () => {
  const out = call("status", {
    space_code: 1,
    failure_codes: [10, 11],
    subs: [
      { space_code: 1, enabled: true, status_code: 10 },
      { space_code: 1, enabled: false, status_code: 12 },
      { space_code: 2, enabled: true, status_code: 11 },
    ],
    entries: [
      entry(1, stamp(5), stamp(9), { published_truthy: false }),
      entry(1, stamp(7), stamp(1)),
      entry(2, stamp(99), stamp(99)),
    ],
    first_entry_space_codes: [1, 2, 1, 1],
  });
  assert.deepEqual(out, {
    subscriptions: 2,
    enabled: 1,
    entries: 3,
    failing: 1,
    latest_index: 1,
    latest_at_from: "published_at",
    error: null,
  });
  const noTitle = call("status", {
    space_code: 1,
    failure_codes: [],
    subs: [],
    entries: [entry(1, stamp(5), stamp(9), { has_title: false })],
    first_entry_space_codes: [1],
  });
  assert.equal(noTitle.error, "KeyError");
});

test("space guard fail-closed", () => {
  assert.throws(
    () =>
      dispatchRssStatus({
        space_id: "sp-a",
        method: "entries",
        params: { entries: [], space_id: "other" },
      }),
    RssStatusCoreError,
  );
  assert.throws(
    () =>
      dispatchRssStatus({ space_id: "", method: "entries", params: { entries: [] } }),
    RssStatusCoreError,
  );
});
