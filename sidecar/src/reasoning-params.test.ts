import assert from "node:assert/strict";
import test from "node:test";

import {
  ReasoningParamsCoreError,
  dispatchReasoningParams,
} from "./reasoning-params.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchReasoningParams({
    space_id: "global_legacy",
    method,
    params,
  }) as any;
const judge = (provider: string, model: string, grade: string) =>
  call("params", { provider, model, grade }).params;
const label = (provider: string, model: string, grade: string) =>
  call("label", { provider, model, grade }).label;

test("hard grade: supported provider/model families carry params", () => {
  assert.deepEqual(judge("openai", "gpt-5", "hard"), {
    reasoning_effort: "high",
  });
  assert.deepEqual(judge("openai", "o3-mini", "hard"), {
    reasoning_effort: "high",
  });
  assert.deepEqual(judge("anthropic", "claude-sonnet-4-5", "hard"), {
    thinking: { type: "enabled", budget_tokens: 8192 },
  });
  assert.deepEqual(judge("google", "gemini-2.5-pro", "hard"), {
    thinking_config: { thinking_budget: 8192 },
  });
  assert.deepEqual(judge("google", "gemini-3-pro", "hard"), {
    thinking_config: { thinking_level: "HIGH" },
  });
  assert.deepEqual(judge("deepseek", "deepseek-chat", "hard"), {
    thinking: { type: "enabled" },
    reasoning_effort: "high",
  });
  assert.deepEqual(judge("moonshot", "kimi-k2.5", "hard"), {
    thinking: { type: "enabled" },
  });
  assert.deepEqual(judge("moonshot", "kimi-k3", "hard"), {
    reasoning_effort: "high",
  });
  assert.deepEqual(judge("ollama", "qwen3:32b", "hard"), { think: true });
  assert.deepEqual(judge("ollama", "gpt-oss:20b", "hard"), {
    think: "high",
  });
});

test("unsupported model / unknown provider / excluded families empty", () => {
  for (const [provider, model] of [
    ["openai", "gpt-4"],
    ["openai", "gpt-3.5-turbo"],
    ["anthropic", "claude-3-5-sonnet"],
    ["anthropic", "claude-opus-4-6"],
    ["anthropic", "claude-opus-4-8-x"],
    ["google", "gemini-2.0-flash"],
    ["moonshot", "moonshot-v1-8k"],
    ["ollama", "llama3.1:8b"],
    ["mock", "gpt-5"],
    ["unknown-vendor", "gpt-5"],
    ["", "gpt-5"],
    ["openai", ""],
  ] as const) {
    assert.deepEqual(judge(provider, model, "hard"), {});
    assert.equal(label(provider, model, "hard"), "");
  }
});

test("non-hard grade never carries (exact grade match, no trim)", () => {
  for (const grade of ["light", "pinned", "", "HARD", " hard", "hard "]) {
    assert.deepEqual(judge("openai", "gpt-5", grade), {});
    assert.equal(label("openai", "gpt-5", grade), "");
  }
});

test("provider/model normalisation: strip + lower, markers anywhere", () => {
  assert.deepEqual(judge(" OpenAI ", " GPT-5 ", "hard"), {
    reasoning_effort: "high",
  });
  assert.deepEqual(judge("moonshot", "xx-KIMI-K3-yy", "hard"), {
    reasoning_effort: "high",
  });
  assert.deepEqual(judge("ollama", "my-deepseek-r1-distill", "hard"), {
    think: true,
  });
  // Anthropic exclusion wins over the thinking prefix.
  assert.deepEqual(judge("anthropic", "claude-opus-4-7", "hard"), {});
  assert.deepEqual(judge("anthropic", "claude-opus-4-5", "hard"), {
    thinking: { type: "enabled", budget_tokens: 8192 },
  });
});

test("label: compact ledger form, sorted inner keys", () => {
  assert.equal(
    label("openai", "gpt-5", "hard"),
    "openai:reasoning_effort=high",
  );
  assert.equal(
    label("anthropic", "claude-sonnet-4-5", "hard"),
    "anthropic:thinking={budget_tokens=8192,type=enabled}",
  );
  assert.equal(
    label("deepseek", "deepseek-chat", "hard"),
    "deepseek:thinking={type=enabled};reasoning_effort=high",
  );
  assert.equal(label("ollama", "qwen3:32b", "hard"), "ollama:think=True");
  assert.equal(
    label(" Google ", "gemini-3-pro", "hard"),
    "google:thinking_config={thinking_level=HIGH}",
  );
});

test("space guard: missing envelope and claimed mismatch refused", () => {
  assert.throws(
    () =>
      dispatchReasoningParams({ space_id: "", method: "params", params: {} }),
    ReasoningParamsCoreError,
  );
  assert.throws(
    () => call("params", { space_id: "other-space" }),
    ReasoningParamsCoreError,
  );
  assert.throws(() => call("nope", {}), ReasoningParamsCoreError);
});
