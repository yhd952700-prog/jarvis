import assert from "node:assert/strict";
import test from "node:test";

import { dispatchModelDiscovery } from "./model-discovery.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchModelDiscovery({ space_id: "global_legacy", method, params });
}
const num = (value: number) => ({ kind: "number", value });
const plan = (over: Record<string, unknown> = {}) => call("plan", {
  provider: "openai",
  base_given: false,
  given_ends_v1: false,
  given_ends_v1beta: false,
  default_present: true,
  default_ends_v1: true,
  default_ends_v1beta: false,
  key_present: true,
  ...over,
});

test("plan: path, auth header, base source, timeout clamp", () => {
  assert.deepEqual(plan(), {
    path: "/models", is_ollama: false, anthropic_version: false,
    auth_header: "Authorization", auth_bearer: true,
    base_source: "default",
  });
  assert.equal(plan({ provider: "ollama" }).path, "/api/tags");
  assert.equal(plan({ provider: "ollama" }).is_ollama, true);
  assert.equal(plan({ provider: "anthropic", default_ends_v1: false }).path,
    "/v1/models");
  assert.equal(plan({ provider: "anthropic" }).auth_header, "x-api-key");
  assert.equal(plan({ provider: "anthropic" }).anthropic_version, true);
  assert.equal(plan({ provider: "google", default_ends_v1: false }).path,
    "/v1beta/models");
  assert.equal(plan({ provider: "google", base_given: true,
    given_ends_v1beta: true }).path, "/models");
  assert.equal(plan({ provider: "google" }).auth_header, "x-goog-api-key");
  assert.equal(plan({ key_present: false }).auth_header, "none");
  assert.deepEqual(call("timeout", { timeout: num(99) }),
    { timeout_clamped: num(20) });
  assert.equal(plan({ base_given: true, given_ends_v1: false }).path,
    "/v1/models");
  assert.equal(plan({ default_present: false }).base_source, "none");
});

test("event/failure/status verdicts", () => {
  assert.deepEqual(call("event", { event: "normalize_failed" }),
    { reason: "unsupported", detail_code: "message" });
  assert.deepEqual(call("event", { event: "rejected_b" }),
    { reason: "rejected_target", detail_code: "rejected_b" });
  assert.deepEqual(call("event", { event: "timeout" }),
    { reason: "timeout", detail_code: "message" });
  assert.deepEqual(call("failure", { reason: "bogus", explicit_detail: false }),
    { detail_code: "upstream" });
  assert.deepEqual(call("failure", { reason: "timeout", explicit_detail: true }),
    { detail_code: "explicit" });
  assert.deepEqual(call("status", { status: 302, kind: "x" }),
    { action: "failure", reason: "redirect", detail_code: "message" });
  assert.deepEqual(call("status", { status: 429 }),
    { action: "classify", reason: null, detail_code: null });
  assert.deepEqual(call("status", { status: 404, kind: "x" }),
    { action: "failure", reason: "unsupported", detail_code: "message" });
  assert.deepEqual(call("status", { status: 418, kind: "x" }),
    { action: "failure", reason: "upstream_error", detail_code: "message" });
  assert.deepEqual(call("status", { status: 200, kind: "x" }),
    { action: "parse", reason: null, detail_code: null });
});

test("parse shape/items: google filter, prefix, dedup, empty verdict", () => {
  assert.deepEqual(call("parse_shape", {
    provider: "google", is_dict: true,
    models_is_list: true, data_is_list: false,
  }), { shape: "google", raw_key: "models" });
  assert.deepEqual(call("parse_shape", {
    provider: "openai", is_dict: true,
    models_is_list: true, data_is_list: false,
  }), { shape: "none", raw_key: null });
  const item = (over: Record<string, unknown> = {}) => ({
    is_dict: true, candidate_present: true, candidate_empty: false,
    prefix_models: false, after_prefix_empty: false,
    methods_is_list: false, methods_nonempty: false,
    methods_has_generate: false, group: 0, ...over,
  });
  const verdict = call("parse_items", {
    shape: "google",
    items: [
      item({ prefix_models: true, group: 1 }),
      item({ methods_is_list: true, methods_nonempty: true, group: 2 }),
      item({ candidate_empty: true, group: 3 }),
      item({ prefix_models: true, group: 1 }),
    ],
  });
  assert.deepEqual(verdict, {
    kept: [
      { index: 0, strip_prefix: true },
      { index: 3, strip_prefix: true },
    ],
    unique_indices: [0],
    verdict: "ok",
  });
  assert.equal(call("parse_items", { shape: "ollama", items: [] }).verdict,
    "local_model_missing");
  assert.equal(call("parse_items", { shape: "generic", items: [] }).verdict,
    "unsupported_empty");
});
