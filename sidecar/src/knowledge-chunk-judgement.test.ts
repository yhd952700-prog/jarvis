import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchKnowledgeChunk,
  KnowledgeChunkCoreError,
} from "./knowledge-chunk-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchKnowledgeChunk({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

const intFact = (v: number) => ({ t: "int", v: String(v) });

test("text window offsets and overlap normalisation", () => {
  const out = call("text", {
    truthy: true,
    length: 10,
    size: intFact(4),
    overlap: intFact(4),
  });
  assert.deepEqual(out.offsets, [[0, 4], [2, 6], [4, 8], [6, 10], [8, 12]]);
});

test("structured blocks heading stack inputs", () => {
  const out = call("structured_blocks", {
    truthy: true,
    stripped_nonempty: true,
    size: intFact(200),
    overlap: intFact(50),
    lines: [
      { stripped_len: 4, fence: 0, table: false, cls: "# xx" },
      { stripped_len: 5, fence: 0, table: false, cls: "xxxxx" },
      { stripped_len: 0, fence: 0, table: false, cls: "" },
      { stripped_len: 3, fence: 0, table: true, cls: "|x|" },
    ],
  });
  const blocks = out.blocks as Array<Record<string, unknown>>;
  assert.deepEqual(blocks.map((b) => b.kind),
    ["heading", "text", "table"]);
  assert.equal(blocks[0].level, 1);
});

test("structured size refusal", () => {
  assert.throws(
    () => call("structured_blocks", {
      truthy: true,
      stripped_nonempty: true,
      size: intFact(0),
      overlap: intFact(50),
      lines: [],
    }),
    (error: unknown) => error instanceof KnowledgeChunkCoreError
      && error.reason === "chunk_size_positive",
  );
});

test("space guard refuses payload space mismatch", () => {
  assert.throws(
    () => call("text", {
      truthy: false,
      length: 0,
      size: intFact(4),
      overlap: intFact(1),
      space_id: "other",
    }),
    (error: unknown) => error instanceof KnowledgeChunkCoreError
      && error.reason === "space_mismatch",
  );
});
