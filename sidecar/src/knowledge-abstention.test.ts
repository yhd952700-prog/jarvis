import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchKnowledgeAbstention,
  embedderIdentity,
  judgeAssess,
  judgeResolveConfig,
  KnowledgeAbstentionError,
} from "./knowledge-abstention.ts";

test("identity normalisation keeps old judgement", () => {
  assert.equal(embedderIdentity(" Ollama ", "Nomic-Embed-Text"),
    "ollama:nomic-embed-text");
  assert.equal(embedderIdentity("mock", null), "mock");
  assert.equal(embedderIdentity(null, null), "unknown");
  assert.equal(embedderIdentity("", "model-x"), "model-x");
});

test("calibrated profiles and uncalibrated gate", () => {
  const ollama = judgeResolveConfig({
    provider: "ollama", model: "nomic-embed-text", env: {},
  });
  assert.deepEqual(ollama.config, {
    min_top_similarity: 0.65,
    min_top_gap: 0.05,
    strong_match_similarity: 0.85,
  });
  assert.equal(
    (ollama.calibration as Record<string, unknown>).calibrated, true);
  const unknown = judgeResolveConfig({
    provider: "openai", model: "text-embedding-3-large", env: {},
  });
  assert.deepEqual(unknown.config, {
    min_top_similarity: -1.0,
    min_top_gap: 0.0,
    strong_match_similarity: 0.85,
  });
  assert.equal(
    (unknown.calibration as Record<string, unknown>).thresholds_from,
    "uncalibrated");
});

test("declared calibration needs identity match and all thresholds", () => {
  const env = {
    calibrated_for: "ollama:nomic-embed-text",
    min_similarity: "0.7",
    min_gap: "0.02",
    strong_match: "0.9",
  };
  const declared = judgeResolveConfig({
    provider: "ollama", model: "nomic-embed-text", env,
  });
  assert.deepEqual(declared.config, {
    min_top_similarity: 0.7,
    min_top_gap: 0.02,
    strong_match_similarity: 0.9,
  });
  const half = judgeResolveConfig({
    provider: "ollama",
    model: "nomic-embed-text",
    env: { ...env, strong_match: null },
  });
  assert.equal(
    (half.calibration as Record<string, unknown>).thresholds_from,
    "uncalibrated");
  const other = judgeResolveConfig({
    provider: "openai", model: "x", env,
  });
  assert.equal(
    (other.calibration as Record<string, unknown>).thresholds_from,
    "uncalibrated");
  // Python float() shape: underscores, blanks, malformed fallback.
  const shaped = judgeResolveConfig({
    provider: "openai",
    model: "x",
    env: {
      calibrated_for: "openai:x",
      min_similarity: "bad",
      min_gap: " 0.1_0 ",
      strong_match: "+.95",
    },
  });
  assert.deepEqual(shaped.config, {
    min_top_similarity: 0.08,
    min_top_gap: 0.1,
    strong_match_similarity: 0.95,
  });
});

test("assess floor, gap, strong, lexical and degenerate rules", () => {
  const config = {
    min_top_similarity: 0.5,
    min_top_gap: 0.25,
    strong_match_similarity: 0.85,
  };
  const atFloor = judgeAssess({
    similarities: [["a#0", 0.5], ["b#0", 0.25]],
    lexical_candidates: 0, config, env: {},
  });
  assert.equal(atFloor.confident, true);
  const below = judgeAssess({
    similarities: [["a#0", 0.49], ["b#0", 0.1]],
    lexical_candidates: 0, config, env: {},
  });
  assert.equal(below.reason, "below_threshold");
  const ambiguous = judgeAssess({
    similarities: [["a#0", 0.7], ["b#0", 0.69]],
    lexical_candidates: 0, config, env: {},
  });
  assert.equal(ambiguous.reason, "ambiguous");
  const strong = judgeAssess({
    similarities: [["a#0", 0.85], ["b#0", 0.85]],
    lexical_candidates: 0, config, env: {},
  });
  assert.equal(strong.confident, true);
  // Sibling chunks of one document do not create ambiguity.
  const siblings = judgeAssess({
    similarities: [["a#0", 0.7], ["a#1", 0.69], ["b#0", 0.1]],
    lexical_candidates: 0, config, env: {},
  });
  assert.equal(siblings.confident, true);
  const degenerate = judgeAssess({
    similarities: [["a#0", 0.0], ["b#0", 0.0]],
    lexical_candidates: 1, config, env: {},
  });
  assert.equal(degenerate.confident, true);
  const empty = judgeAssess({
    similarities: [], lexical_candidates: 0, config, env: {},
    empty_corpus: true,
  });
  assert.equal(empty.reason, "empty_corpus");
  // Exact binary halfway rounds to even; decimal halfway spelling
  // that is above halfway in binary rounds up (Python round).
  const rounding = judgeAssess({
    similarities: [["a#0", 0.12345], ["b#0", 0.03125]],
    lexical_candidates: 0, config, env: {},
  });
  assert.equal(rounding.top_score, 0.1235);
  assert.equal(rounding.runner_up_score, 0.0312);
});

test("dispatch space guard refuses cross-space claims", () => {
  assert.throws(
    () => dispatchKnowledgeAbstention({
      space_id: "space-a",
      method: "assess",
      params: { similarities: [], knowledge_space_id: "space-b" },
    }),
    (error: unknown) =>
      error instanceof KnowledgeAbstentionError &&
      error.reason === "space_mismatch",
  );
  assert.throws(
    () => dispatchKnowledgeAbstention({
      space_id: "",
      method: "assess",
      params: {},
    }),
    (error: unknown) =>
      error instanceof KnowledgeAbstentionError &&
      error.reason === "space_missing",
  );
  const ok = dispatchKnowledgeAbstention({
    space_id: "space-a",
    method: "status",
    params: { assessment: { confident: 1 }, space_id: "space-a" },
  });
  assert.deepEqual(ok, { status: "ok" });
});
