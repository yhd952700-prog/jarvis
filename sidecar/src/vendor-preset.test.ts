import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchVendorPreset,
  VendorPresetError,
} from "./vendor-preset.ts";

const SUPPORTED = ["mock", "openai", "anthropic", "google", "ollama", "moonshot", "deepseek"];

function validate(providerPresets: unknown, compatPresets: unknown, supported: unknown = SUPPORTED) {
  return dispatchVendorPreset({
    space_id: "global_legacy",
    method: "validate",
    params: {
      provider_presets: providerPresets,
      compat_presets: compatPresets,
      supported_providers: supported,
    },
  }) as { problems: string[] };
}

function provider(name: string, extra: Record<string, unknown> = {}) {
  return {
    name,
    keys: ["label", "base_url", "model"],
    base_url: "https://api.example.com/v1",
    model: "m1",
    ...extra,
  };
}

function compat(id: string, extra: Record<string, unknown> = {}) {
  return {
    keys: ["id", "label", "base_url", "model", "hint"],
    id,
    base_url: "https://api.example.com/v1",
    model: "m1",
    ...extra,
  };
}

test("clean tables validate with no problems", () => {
  const out = validate(
    [provider("openai"), provider("ollama", { base_url: "http://127.0.0.1:11434" })],
    [compat("zhipu"), compat("volcengine_ark", { model: "" })],
  );
  assert.deepEqual(out.problems, []);
});

test("api_key presence is judged by key name in both tables", () => {
  const out = validate(
    [provider("openai", { keys: ["label", "base_url", "model", "api_key"] })],
    [compat("zhipu", { keys: ["id", "label", "base_url", "model", "api_key"] })],
  );
  assert.deepEqual(out.problems, [
    "预设 openai 带 api_key（预设永不带 Key）",
    "预设 zhipu 带 api_key（预设永不带 Key）",
  ]);
});

test("https rule: loopback exception is built-in only, raw prefix", () => {
  const out = validate(
    [provider("openai", { base_url: "http://example.com" })],
    [
      compat("a", { base_url: "http://127.0.0.1:11434" }),
      compat("b", { base_url: " https://api.example.com" }),
      compat("c", { base_url: null }),
    ],
  );
  assert.deepEqual(out.problems, [
    "预设 openai 的 base_url 不是 https：http://example.com",
    "预设 a 的 base_url 不是 https：http://127.0.0.1:11434",
    "预设 b 的 base_url 不是 https： https://api.example.com",
  ]);
});

test("unsupported provider, duplicate ids and empty model", () => {
  const out = validate(
    [provider("unknown-x", { model: " " }), provider("openai"), provider("openai")],
    [compat("openai"), compat(""), compat("zhipu", { model: null })],
  );
  assert.deepEqual(out.problems, [
    "预设 unknown-x 的 provider 不在 SUPPORTED_PROVIDERS 里",
    "预设 unknown-x 没有默认模型名",
    "内置预设 id 重复：openai",
    "兼容预设 id 重复：openai",
    "兼容预设有空 id",
    "预设 zhipu 没有默认模型名",
  ]);
});

test("compat missing keys are reported per key", () => {
  const out = validate([], [compat("zhipu", { keys: ["id"] })]);
  assert.deepEqual(out.problems, [
    "预设 zhipu 缺少 label",
    "预设 zhipu 缺少 base_url",
    "预设 zhipu 缺少 model",
  ]);
});

test("python strip whitespace decides empty model", () => {
  const out = validate(
    [provider("openai", { model: "\x1c\x85\u3000" }), provider("deepseek", { model: "\ufeff" })],
    [],
  );
  assert.deepEqual(out.problems, ["预设 openai 没有默认模型名"]);
});

function registerPlan(item: Record<string, unknown>, itemKeys?: string[], compatPresets: unknown = [compat("zhipu")]) {
  return dispatchVendorPreset({
    space_id: "global_legacy",
    method: "register_plan",
    params: {
      item_keys: itemKeys ?? Object.keys(item),
      item,
      provider_presets: [provider("openai"), provider("ollama", { base_url: "http://127.0.0.1:11434" })],
      compat_presets: compatPresets,
      supported_providers: SUPPORTED,
    },
  }) as { candidate: Record<string, string> };
}

test("register_plan normalises candidate fields", () => {
  const out = registerPlan({
    id: " newco ",
    label: " New Vendor ",
    base_url: " https://api.newco.example/v1 ",
    model: " m1 ",
    hint: " hint ",
  });
  assert.deepEqual(out.candidate, {
    id: "newco",
    label: "New Vendor",
    base_url: "https://api.newco.example/v1",
    model: "m1",
    hint: "hint",
  });
});

test("register_plan refusals carry exact texts", () => {
  const base = { id: "newco", label: "L", base_url: "https://x.example", model: "m", hint: "" };
  assert.throws(
    () => registerPlan(base, [...Object.keys(base), "api_key"]),
    (e: unknown) => e instanceof VendorPresetError && e.reason === "preset_refused" &&
      e.message === "预设永不带 Key：请去掉 api_key 字段，Key 在接入时单独填。",
  );
  assert.throws(
    () => registerPlan({ ...base, id: "  " }),
    /预设 id 不能为空/,
  );
  assert.throws(
    () => registerPlan({ ...base, id: "openai" }),
    /预设 id 与内置厂商重名：openai/,
  );
  assert.throws(
    () => registerPlan({ ...base, id: "zhipu" }),
    /兼容预设 id 重复：zhipu/,
  );
  assert.throws(
    () => registerPlan({ ...base, base_url: "http://x.example", model: "" }),
    /预设 newco 的 base_url 不是 https：http:\/\/x\.example；预设 newco 没有默认模型名/,
  );
});

test("space guard refuses payload claiming another space", () => {
  assert.throws(
    () => dispatchVendorPreset({
      space_id: "global_legacy",
      method: "validate",
      params: { preset_space_id: "other-space", provider_presets: [], compat_presets: [], supported_providers: [] },
    }),
    (e: unknown) => e instanceof VendorPresetError && e.reason === "space_mismatch",
  );
  assert.throws(
    () => dispatchVendorPreset({ method: "validate", params: {} }),
    (e: unknown) => e instanceof VendorPresetError && e.reason === "space_missing",
  );
});

test("unknown method and non-string judged values are refused", () => {
  assert.throws(
    () => dispatchVendorPreset({ space_id: "global_legacy", method: "nope", params: {} }),
    (e: unknown) => e instanceof VendorPresetError && e.reason === "unknown_method",
  );
  assert.throws(
    () => validate([provider("openai", { model: 42 })], []),
    (e: unknown) => e instanceof VendorPresetError && e.reason === "preset_invalid",
  );
});
