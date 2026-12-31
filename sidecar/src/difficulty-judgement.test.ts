import assert from "node:assert/strict";
import test from "node:test";
import { dispatchDifficulty } from "./difficulty-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchDifficulty({
    space_id: "global_legacy",
    method: "classify",
    params,
  }) as Record<string, unknown>;
}

test("explicit deep request is hard with verbatim reason", () => {
  assert.deepEqual(
    call({
      matched_explicit: ["深入分析"],
      matched_keywords: ["分析"],
      length: 16,
      text_error: false,
    }),
    {
      source: "judged",
      level: "hard",
      reasons: ["明确要求深度思考：深入分析"],
      matched_explicit: ["深入分析"],
      matched_keywords: ["分析"],
      length: 16,
    },
  );
});

test("two reasoning keywords is hard; one short is daily", () => {
  const hard = call({
    matched_explicit: [],
    matched_keywords: ["比较", "推导"],
    length: 20,
    text_error: false,
  });
  assert.equal(hard.level, "hard");
  assert.deepEqual(hard.reasons, ["含多个推理关键词：比较,推导"]);
  const daily = call({
    matched_explicit: [],
    matched_keywords: ["比较"],
    length: 20,
    text_error: false,
  });
  assert.equal(daily.level, "daily");
  assert.deepEqual(daily.reasons, ["没命中难度规则，走日常模型"]);
});

test("long with one keyword is hard at exactly 400, daily at 399", () => {
  const hard = call({
    matched_explicit: [],
    matched_keywords: ["比较"],
    length: 400,
    text_error: false,
  });
  assert.equal(hard.level, "hard");
  assert.deepEqual(hard.reasons, [
    "问题较长（400 字）且含推理关键词：比较",
  ]);
  const daily = call({
    matched_explicit: [],
    matched_keywords: ["比较"],
    length: 399,
    text_error: false,
  });
  assert.equal(daily.level, "daily");
});

test("all three rules stack reasons in order; long without keyword daily", () => {
  const out = call({
    matched_explicit: ["深度分析", "仔细分析"],
    matched_keywords: ["分析", "为什么"],
    length: 500,
    text_error: false,
  });
  assert.equal(out.level, "hard");
  assert.deepEqual(out.reasons, [
    "明确要求深度思考：深度分析,仔细分析",
    "含多个推理关键词：分析,为什么",
    "问题较长（500 字）且含推理关键词：分析,为什么",
  ]);
  const daily = call({
    matched_explicit: [],
    matched_keywords: [],
    length: 10000,
    text_error: false,
  });
  assert.equal(daily.level, "daily");
  assert.deepEqual(daily.reasons, ["没命中难度规则，走日常模型"]);
});

test("text error replays before judgement", () => {
  assert.deepEqual(
    call({
      matched_explicit: ["深度分析"],
      matched_keywords: ["分析", "比较"],
      length: 500,
      text_error: true,
    }),
    { source: "error", fact: "text" },
  );
});

test("space guard refuses cross-space claim and missing space", () => {
  assert.throws(
    () =>
      call({
        matched_explicit: [],
        matched_keywords: [],
        length: 0,
        space_id: "other-space",
      }),
    /space does not match/,
  );
  assert.throws(
    () =>
      call({
        matched_explicit: [],
        matched_keywords: [],
        length: 0,
        difficulty_space_id: "other",
      }),
    /space does not match/,
  );
  assert.throws(
    () =>
      dispatchDifficulty({
        space_id: "",
        method: "classify",
        params: {},
      }),
    /space_id is required/,
  );
});

test("unknown method refused", () => {
  assert.throws(
    () =>
      dispatchDifficulty({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    /unknown difficulty method/,
  );
});
