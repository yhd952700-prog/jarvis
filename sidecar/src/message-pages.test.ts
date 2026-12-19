// Message-pages core tests. Cursor/around semantics follow upstream
// Rakazo loadMessagePage (Apache-2.0
// @1cf4ae3349e602973d8212eb30edb941a26698b3,
// apps/api/src/threads/thread-message-pages.ts) as carried by the
// deleted Python judgement, plus the Space guard seam.
import assert from "node:assert/strict";
import { test } from "node:test";

import {
  dispatchMessagePages,
  loadMessagePage,
  MAX_PAGE_SIZE,
  MessagePagesError,
  toThreadMessageSkeleton,
} from "./message-pages.ts";

const rows = (n: number) =>
  Array.from({ length: n }, (_, i) => ({
    seq: i + 1,
    role: i % 2 ? "assistant" : "user",
    created_at: 1_700_000_000 + i,
  }));

test("newest page: page_size+1 probe sets olderCursor", () => {
  const page = loadMessagePage({
    rows: rows(10),
    thread_id: "t1",
    page_size: 3,
  });
  assert.equal(page.threadId, "t1");
  assert.deepEqual(
    (page.messages as { seq: number }[]).map((m) => m.seq),
    [8, 9, 10],
  );
  assert.equal(page.olderCursor, 8);
  assert.equal("coveredThroughSeq" in page, false);
});

test("before is an exclusive cursor; first page has no older cursor", () => {
  const older = loadMessagePage({
    rows: rows(10),
    thread_id: "t1",
    page_size: 3,
    before: 8,
  });
  assert.deepEqual(
    (older.messages as { seq: number }[]).map((m) => m.seq),
    [5, 6, 7],
  );
  assert.equal(older.olderCursor, 5);
  const first = loadMessagePage({
    rows: rows(10),
    thread_id: "t1",
    page_size: 10,
    before: 5,
  });
  assert.deepEqual(
    (first.messages as { seq: number }[]).map((m) => m.seq),
    [1, 2, 3, 4],
  );
  assert.equal(first.olderCursor, null);
});

test("around centres a half-window and reports coverage", () => {
  const around = loadMessagePage({
    rows: rows(20),
    thread_id: "t1",
    page_size: 4,
    around_seq: 10,
  });
  assert.deepEqual(
    (around.messages as { seq: number }[]).map((m) => m.seq),
    [8, 9, 10, 11],
  );
  assert.equal(around.coveredThroughSeq, 11);
  assert.equal(around.olderCursor, 8);
  const tail = loadMessagePage({
    rows: rows(20),
    thread_id: "t1",
    page_size: 4,
    around_seq: 20,
  });
  assert.deepEqual(
    (tail.messages as { seq: number }[]).map((m) => m.seq),
    [18, 19, 20],
  );
  assert.equal(tail.coveredThroughSeq, 22);
  const empty = loadMessagePage({
    rows: [],
    thread_id: "t1",
    page_size: 4,
    around_seq: 3,
  });
  assert.deepEqual(empty.messages, []);
  assert.equal(empty.olderCursor, null);
  assert.equal(empty.coveredThroughSeq, 5);
});

test("page size bound is judged here, 1..200", () => {
  assert.equal(MAX_PAGE_SIZE, 200);
  for (const bad of [0, 201, 1.5, -1]) {
    assert.throws(
      () => loadMessagePage({ rows: [], thread_id: "t", page_size: bad }),
      (e: unknown) =>
        e instanceof MessagePagesError && e.reason === "invalid_page_size",
    );
  }
});

test("skeleton: role map, id fallback, botId only on bot rows", () => {
  const bot = toThreadMessageSkeleton(
    { seq: 2, role: "assistant", created_at: 0 },
    "t1",
    "bot-9",
  );
  assert.deepEqual(bot, {
    id: "seq-2",
    threadId: "t1",
    seq: 2,
    role: "bot",
    createdAt: "1970-01-01T00:00:00.000Z",
    botId: "bot-9",
  });
  const user = toThreadMessageSkeleton(
    { seq: 3, id: "m3", role: "user", created_at: "junk" },
    "t1",
    "bot-9",
  );
  assert.equal(user.id, "m3");
  assert.equal(user.role, "user");
  assert.equal("botId" in user, false);
  assert.equal(user.createdAt, "1970-01-01T00:00:00.000Z");
  assert.equal(
    toThreadMessageSkeleton({ seq: 4, role: "tool" }, "t1").role,
    "system",
  );
});

test("dispatch Space guard: missing envelope and cross-space claim refused", () => {
  const ok = dispatchMessagePages({
    space_id: "global_legacy",
    method: "load_message_page",
    params: { rows: rows(2), thread_id: "t1", page_size: 2 },
  });
  assert.equal((ok.messages as unknown[]).length, 2);
  assert.throws(
    () =>
      dispatchMessagePages({
        method: "load_message_page",
        params: { rows: [], thread_id: "t1" },
      }),
    (e: unknown) =>
      e instanceof MessagePagesError && e.reason === "space_missing",
  );
  assert.throws(
    () =>
      dispatchMessagePages({
        space_id: "sp1",
        method: "load_message_page",
        params: { rows: [], thread_id: "t1", space_id: "sp2" },
      }),
    (e: unknown) =>
      e instanceof MessagePagesError && e.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchMessagePages({
        space_id: "sp1",
        method: "nope",
        params: {},
      }),
    (e: unknown) =>
      e instanceof MessagePagesError && e.reason === "unknown_method",
  );
  assert.throws(
    () =>
      dispatchMessagePages({
        space_id: "sp1",
        method: "load_message_page",
        params: { rows: [{ seq: "1" }], thread_id: "t1" },
      }),
    (e: unknown) =>
      e instanceof MessagePagesError && e.reason === "invalid_params",
  );
});
