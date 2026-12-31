import assert from "node:assert/strict";
import test from "node:test";
import { dispatchMeetingLink } from "./meeting-link.ts";

function call(
  params: Record<string, unknown>,
  space = "global_legacy",
) {
  return dispatchMeetingLink({
    space_id: space,
    method: "resolve",
    params,
  }) as Record<string, unknown>;
}

function reason(params: Record<string, unknown>): string {
  try {
    call(params);
  } catch (error) {
    return (error as { reason: string }).reason;
  }
  throw new Error("expected refusal");
}

const FACTS = [
  { meet: true, teams: true, zoom: true },
  { meet: false, teams: true, zoom: true },
  { meet: false, teams: false, zoom: true },
  { meet: false, teams: false, zoom: false },
  { meet: true, teams: false, zoom: false },
];

test("platform priority meet over teams over zoom, order kept", () => {
  assert.deepEqual(call({ event_facts: FACTS }), {
    entries: [
      { platform: "meet", has_link: true, join_hint: "open" },
      { platform: "teams", has_link: true, join_hint: "open" },
      { platform: "zoom", has_link: true, join_hint: "open" },
      { platform: "", has_link: false, join_hint: "missing" },
      { platform: "meet", has_link: true, join_hint: "open" },
    ],
    total: 5,
    with_link: 4,
    without_link: 1,
    by_platform: { meet: 2, teams: 1, zoom: 1, none: 1 },
  });
});

test("empty and all-missing batches", () => {
  assert.deepEqual(call({ event_facts: [] }), {
    entries: [],
    total: 0,
    with_link: 0,
    without_link: 0,
    by_platform: { meet: 0, teams: 0, zoom: 0, none: 0 },
  });
  assert.deepEqual(
    call({
      event_facts: [{ meet: false, teams: false, zoom: false }],
    }),
    {
      entries: [
        { platform: "", has_link: false, join_hint: "missing" },
      ],
      total: 1,
      with_link: 0,
      without_link: 1,
      by_platform: { meet: 0, teams: 0, zoom: 0, none: 1 },
    },
  );
});

test("malformed facts fail closed to no link", () => {
  assert.deepEqual(call({}), {
    entries: [],
    total: 0,
    with_link: 0,
    without_link: 0,
    by_platform: { meet: 0, teams: 0, zoom: 0, none: 0 },
  });
  // Truthy non-booleans do not count; only exact true.
  assert.deepEqual(
    call({
      event_facts: [
        { meet: 1, teams: "yes", zoom: null },
        null,
        "x",
      ],
    }),
    {
      entries: [
        { platform: "", has_link: false, join_hint: "missing" },
        { platform: "", has_link: false, join_hint: "missing" },
        { platform: "", has_link: false, join_hint: "missing" },
      ],
      total: 3,
      with_link: 0,
      without_link: 3,
      by_platform: { meet: 0, teams: 0, zoom: 0, none: 3 },
    },
  );
});

test("space guard and unknown method refuse", () => {
  assert.equal(
    reason({ space_id: "other-space", event_facts: FACTS }),
    "space_mismatch",
  );
  assert.equal(
    reason({ meeting_link_space_id: "other-space", event_facts: FACTS }),
    "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchMeetingLink({
        space_id: "global_legacy",
        method: "bogus",
        params: {},
      }),
    (error: unknown) =>
      (error as { reason: string }).reason === "unknown_method",
  );
  assert.throws(
    () =>
      dispatchMeetingLink({
        space_id: " ",
        method: "resolve",
        params: {},
      }),
    (error: unknown) =>
      (error as { reason: string }).reason === "space_missing",
  );
});
