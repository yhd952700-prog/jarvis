import assert from "node:assert/strict";
import test from "node:test";
import { dispatchAdapterCatalog } from "./adapter-catalog-judgement.ts";

function call(params: Record<string, unknown>, space = "global_legacy") {
  return dispatchAdapterCatalog({
    space_id: space, method: "adapter_catalog", params,
  });
}
const key = (value: string) => ({ kind: "str", value, type_name: "str" });

test("select phase unions, dedupes and sorts service ids", () => {
  assert.deepEqual(call({
    phase: "select", error_source: null,
    adapter_keys: [key("slack"), key("gmail"), key("gmail")],
    provider_keys: [key("gmail"), key("x"), key("apple")],
  }), { action: "select", service_ids: ["apple", "gmail", "slack", "x"] });
  assert.deepEqual(call({
    phase: "select", error_source: "coverage",
    adapter_keys: [], provider_keys: [],
  }), { action: "raise", source: "coverage" });
});

test("connect phase multifield wins without second oauth probe", () => {
  assert.deepEqual(call({
    phase: "connect", service_id: "wordpress", error_source: null,
  }), { action: "connect", need_oauth2: false, connect_path: "connect-wordpress" });
  assert.deepEqual(call({
    phase: "connect", service_id: "gmail", error_source: null,
  }), { action: "connect", need_oauth2: true, connect_path: null });
});

test("service phase fallbacks and precedence", () => {
  assert.deepEqual(call({
    phase: "service", service_id: "google_drive", error_source: null,
    display_truthy: false, class_truthy_module: true,
    class_truthy_write: true, write_count: 3,
    auth_truthy: false, class_truthy_auth: true, declared_present: true,
    scopes_truthy: true, oauth2_truthy: true,
    upstream_verifiable: true, channel: false,
  }), {
    action: "service", display_source: "fallback",
    display_fallback: "Google Drive",
    adapter_module: "src.integrations.google_drive_adapter",
    write_methods: 3, auth_source: "declared", scopes_source: "meta",
    connect_path: "oauth", upstream_verifiable: true, channel: false,
  });
  assert.deepEqual(call({
    phase: "service", service_id: "x", error_source: null,
    display_truthy: true, class_truthy_module: false,
    class_truthy_write: false, write_count: null,
    auth_truthy: false, class_truthy_auth: false, declared_present: false,
    scopes_truthy: false, oauth2_truthy: false,
    upstream_verifiable: false, channel: true,
  }), {
    action: "service", display_source: "meta", display_fallback: null,
    adapter_module: null, write_methods: 0, auth_source: "none",
    scopes_source: "empty", connect_path: "connect-api-key",
    upstream_verifiable: false, channel: true,
  });
});

test("final counts and space guard", () => {
  assert.deepEqual(call({
    phase: "final", error_source: null, service_count: 4,
    adapter_count: 3, provider_count: 2,
  }), { action: "final", service_count: 4, adapter_count: 3, provider_count: 2 });
  assert.throws(() => call({
    phase: "final", error_source: null, service_count: 0,
    adapter_count: 0, provider_count: 0, adapter_catalog_space_id: "other",
  }), /space does not match/);
});
