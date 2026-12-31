import assert from "node:assert/strict";
import test from "node:test";
import { dispatchModelFailure } from "./model-failure-judgement.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchModelFailure({
    space_id: "global_legacy",
    method,
    params,
  }) as Record<string, unknown>;
}

const ALL = {
  quota: true,
  key: true,
  timeout: true,
  rate_limit: true,
  not_configured: true,
};

test("describe classes in priority order quota>key>timeout>rate>config", () => {
  const order: Array<[string, string, string]> = [
    ["quota", "额度不足", "请充值或换用有额度的模型后重试。"],
    ["key", "密钥无效", "请到「设置 → 模型与 Key」更新密钥后重试。"],
    ["timeout", "调用超时", "这通常是临时故障，请稍后重试。"],
    ["rate_limit", "请求被限流", "请稍后重试；持续限流请降低并发或更换模型。"],
    ["not_configured", "模型未配置", "请先到「设置 → 模型与 Key」配置并启用一个真实模型。"],
  ];
  for (const [key, label, advice] of order) {
    const hits: Record<string, boolean> = {};
    let seen = false;
    for (const [k] of order) {
      if (k === key) seen = true;
      hits[k] = seen;
    }
    assert.deepEqual(call("describe", { hits, text_error: false }), {
      source: "judged",
      label,
      advice,
    });
  }
  assert.equal(call("describe", { hits: ALL, text_error: false }).label, "额度不足");
});

test("describe unknown fallback and text error replay", () => {
  assert.deepEqual(call("describe", { hits: {}, text_error: false }), {
    source: "judged",
    label: "原因未知",
    advice: "请检查模型配置与网络后重试，或补充更明确的需求。",
  });
  assert.deepEqual(call("describe", { hits: ALL, text_error: true }), {
    source: "error",
    fact: "text",
  });
});

test("retry advice transient vs fix-first", () => {
  assert.deepEqual(
    call("retry_advice", { transient_hit: true, text_error: false }),
    {
      source: "judged",
      advice: "这类错误通常是临时故障，建议直接重试失败的任务。",
    },
  );
  assert.deepEqual(
    call("retry_advice", { transient_hit: false, text_error: false }),
    {
      source: "judged",
      advice: "这类错误需要先修正配置或目标描述，直接重试大概率仍会失败。",
    },
  );
  assert.deepEqual(
    call("retry_advice", { transient_hit: true, text_error: true }),
    { source: "error", fact: "text" },
  );
});

test("space guard refuses cross-space claim and missing space", () => {
  assert.throws(
    () => call("describe", { hits: {}, space_id: "other-space" }),
    /space does not match/,
  );
  assert.throws(
    () => call("describe", { hits: {}, model_failure_space_id: "other" }),
    /space does not match/,
  );
  assert.throws(
    () =>
      dispatchModelFailure({
        space_id: "",
        method: "describe",
        params: { hits: {} },
      }),
    /space_id is required/,
  );
});

test("unknown method refused", () => {
  assert.throws(
    () => call("nope", {}),
    /unknown model failure method/,
  );
});
