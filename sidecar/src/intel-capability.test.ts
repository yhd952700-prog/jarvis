import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchIntelCapability,
  IntelCapabilityError,
  judgeGaps,
  judgeSelect,
  parseCapabilityMap,
} from "./intel-capability.ts";

const MAP = [
  "## 1. 感知层（Perception）",
  "",
  "| # | 能力 | 状态 | 证据 |",
  "|---|---|---|---|",
  "| 1.1 | 文本对话 | 🟢 真接线 | `src/chat.py` |",
  "| 1.3 | 语音 | 🟡 半成品 | `src/voice.py` |",
  "| 1.4 | 视觉 | 🔴 假实现 | - |",
  "| 1.5 | 嗅觉 | ⚫ 完全没有 | - |",
  "| 1.9 | 未知状态 | 也许有 | - |",
  "## 2. 运行时 Runtime",
  "| 2.2 | Agent Runtime | 🟢 真接线 | `src/ai/agent_runtime.py` |",
].join("\n");

test("parse keeps strict four states and skips unknown rows", () => {
  const rows = parseCapabilityMap(MAP);
  assert.equal(rows.length, 5);
  assert.deepEqual(
    rows.map((row) => [row.row_id, row.state, row.state_label]),
    [
      ["1.1", "existing", "真接线"],
      ["1.3", "partial", "半成品"],
      ["1.4", "fake", "假实现"],
      ["1.5", "missing", "完全没有"],
      ["2.2", "existing", "真接线"],
    ],
  );
  assert.equal(rows[0].layer, "1 感知层（Perception）");
  assert.equal(rows[4].layer, "2 运行时 Runtime");
  assert.deepEqual(rows[4].file_paths, ["src/ai/agent_runtime.py"]);
  assert.deepEqual(rows[2].file_paths, []);
});

test("parse before any layer heading is unlayered", () => {
  const rows = parseCapabilityMap("| 9.9 | 孤行 | 🟢 真接线 | src/a.py |");
  assert.equal(rows.length, 1);
  assert.equal(rows[0].layer, "未分层");
});

test("evidence paths dedupe and strip trailing punctuation", () => {
  const rows = parseCapabilityMap(
    "| 1.1 | x | 🟢 真接线 | src/a.py, src/a.py; (docs/b.md) xsrc/no.py |",
  );
  assert.deepEqual(rows[0].file_paths, ["src/a.py", "docs/b.md"]);
});

test("select matches topics against title and evidence path tokens", () => {
  const rows = parseCapabilityMap(MAP);
  const byTopic = judgeSelect({
    candidate: { name: "acme", description: null, topics: ["agent"] },
    rows,
  });
  assert.deepEqual(byTopic.indices, [4]);
  const byPath = judgeSelect({
    candidate: { name: "acme", description: "chat runtime", topics: [] },
    rows,
  });
  assert.deepEqual(byPath.indices, [0, 4]);
});

test("generic stopwords never match and empty tokens select nothing", () => {
  const rows = parseCapabilityMap(MAP);
  const generic = judgeSelect({
    candidate: {
      name: "http-client",
      description: "the best python library for http api",
      topics: ["framework"],
    },
    rows,
  });
  assert.deepEqual(generic.indices, []);
  const empty = judgeSelect({
    candidate: { name: "", description: null, topics: [] },
    rows,
  });
  assert.deepEqual(empty.indices, []);
});

test("gaps records every row, marks relevance, exact note text", () => {
  const rows = parseCapabilityMap(MAP);
  const result = judgeGaps({
    candidate: {
      name: "agent",
      description: null,
      topics: ["agent"],
      repo_url: "https://github.com/acme/agent",
    },
    rows,
    assessed_at: "2026-12-19T00:00:00",
  });
  const records = result.records as Array<Record<string, unknown>>;
  assert.equal(records.length, rows.length);
  assert.equal(records[4].relevant, true);
  assert.equal(records[0].relevant, false);
  assert.equal(records[4].capability, "2.2 Agent Runtime");
  assert.equal(records[4].status, "existing");
  assert.equal(
    records[4].note,
    "唯一对照源：docs/capability-map.md；层：2 运行时 Runtime；" +
      "状态：真接线；主题匹配：是；证据：`src/ai/agent_runtime.py`",
  );
});

test("gaps with no relevance says so and truncates evidence", () => {
  const rows = parseCapabilityMap(MAP);
  rows[0].evidence = "证".repeat(700);
  const result = judgeGaps({
    candidate: { name: "zzz", description: null, topics: ["zzz-topic"], repo_url: "r" },
    rows,
    assessed_at: "t",
    map_path: "docs/capability-map.md",
  });
  const records = result.records as Array<Record<string, unknown>>;
  assert.ok(String(records[0].note).includes("主题匹配：否（能力地图无对应项）"));
  assert.ok(String(records[0].note).endsWith("证".repeat(600)));
});

test("space guard refuses missing and cross-space claims", () => {
  assert.throws(
    () => dispatchIntelCapability({ method: "parse", params: { text: "" } }),
    (error: unknown) =>
      error instanceof IntelCapabilityError && error.reason === "space_missing",
  );
  assert.throws(
    () =>
      dispatchIntelCapability({
        space_id: "global_legacy",
        method: "parse",
        params: { text: "", capability_space_id: "other-space" },
      }),
    (error: unknown) =>
      error instanceof IntelCapabilityError && error.reason === "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchIntelCapability({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    (error: unknown) =>
      error instanceof IntelCapabilityError && error.reason === "unknown_method",
  );
});
