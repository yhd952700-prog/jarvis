import assert from "node:assert/strict";
import test from "node:test";
import { dispatchChatNav } from "./chat-nav.ts";

function call(
  params: Record<string, unknown>,
  space = "global_legacy",
) {
  return dispatchChatNav({
    space_id: space,
    method: "resolve",
    params,
  }) as Record<string, unknown>;
}

function hits(...indices: number[]): boolean[] {
  const pageHits = new Array<boolean>(18).fill(false);
  for (const index of indices) pageHits[index] = true;
  return pageHits;
}

function reason(params: Record<string, unknown>): string {
  try {
    call(params);
  } catch (error) {
    return (error as { reason: string }).reason;
  }
  throw new Error("expected refusal");
}

test("open intent plus first catalogue hit wins", () => {
  // ops (index 1) and connections (index 16) both hit: catalogue
  // order picks ops, exactly like the deleted Python loop.
  assert.deepEqual(
    call({ has_text: true, open_hint: true, page_hits: hits(1, 16) }),
    { matched: true, page_id: "ops", page_index: 1 },
  );
  // Operations (8) precedes Overview (9) so the enterprise
  // overview phrase is never swallowed by the plain overview.
  assert.deepEqual(
    call({ has_text: true, open_hint: true, page_hits: hits(8, 9) }),
    { matched: true, page_id: "Operations", page_index: 8 },
  );
  assert.deepEqual(
    call({ has_text: true, open_hint: true, page_hits: hits(17) }),
    { matched: true, page_id: "governance", page_index: 17 },
  );
});

test("no open intent or no text never navigates", () => {
  assert.deepEqual(
    call({ has_text: true, open_hint: false, page_hits: hits(1) }),
    { matched: false, page_id: null, page_index: -1 },
  );
  assert.deepEqual(
    call({ has_text: false, open_hint: true, page_hits: hits(1) }),
    { matched: false, page_id: null, page_index: -1 },
  );
  assert.deepEqual(
    call({ has_text: true, open_hint: true, page_hits: hits() }),
    { matched: false, page_id: null, page_index: -1 },
  );
});

test("malformed facts fail closed to no match", () => {
  assert.deepEqual(call({}), {
    matched: false,
    page_id: null,
    page_index: -1,
  });
  assert.deepEqual(
    call({ has_text: "yes", open_hint: 1, page_hits: "ops" }),
    { matched: false, page_id: null, page_index: -1 },
  );
  // Truthy non-boolean hits do not count; only exact true.
  const pageHits: unknown[] = hits();
  pageHits[1] = 1;
  pageHits[16] = true;
  assert.deepEqual(
    call({ has_text: true, open_hint: true, page_hits: pageHits }),
    { matched: true, page_id: "connections", page_index: 16 },
  );
  // Hits beyond the catalogue are ignored, never invented pages.
  assert.deepEqual(
    call({
      has_text: true,
      open_hint: true,
      page_hits: [...hits(), true],
    }),
    { matched: false, page_id: null, page_index: -1 },
  );
});

test("space guard and unknown method refuse", () => {
  assert.equal(
    reason({ space_id: "other-space", has_text: true }),
    "space_mismatch",
  );
  assert.equal(
    reason({ chat_nav_space_id: "other-space", has_text: true }),
    "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchChatNav({
        space_id: "global_legacy",
        method: "bogus",
        params: {},
      }),
    (error: unknown) =>
      (error as { reason: string }).reason === "unknown_method",
  );
  assert.throws(
    () =>
      dispatchChatNav({ space_id: " ", method: "resolve", params: {} }),
    (error: unknown) =>
      (error as { reason: string }).reason === "space_missing",
  );
});
