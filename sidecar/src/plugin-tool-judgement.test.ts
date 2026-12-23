import assert from "node:assert/strict";
import test from "node:test";

import {
  PluginToolCoreError,
  dispatchPluginTool,
} from "./plugin-tool-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchPluginTool({
    space_id: "global_legacy",
    method: "plugin_tool_judgement",
    params,
  });
}

test("base64 and hash dispatch gates", () => {
  assert.deepEqual(
    call({ phase: "base64_op", text_truthy: true, encode_eq: true }),
    { action: "encode", body_form: "text" },
  );
  assert.deepEqual(
    call({
      phase: "base64_op",
      text_truthy: false,
      kw_truthy: true,
      encode_eq: false,
    }),
    { action: "need_decode", body_form: "kw" },
  );
  assert.deepEqual(call({ phase: "base64_decode", decode_eq: true }), {
    action: "decode",
  });
  assert.deepEqual(call({ phase: "base64_decode", decode_eq: false }), {
    action: "fail_op",
  });
  assert.deepEqual(
    call({
      phase: "hash_gate",
      text_truthy: false,
      kw_truthy: false,
      algo_eq: [false, false, true],
    }),
    { action: "proceed", body_form: "empty" },
  );
  assert.deepEqual(
    call({ phase: "hash_gate", text_truthy: true, algo_eq: [false] }),
    { action: "fail_algo", body_form: "text" },
  );
  assert.deepEqual(
    call({ phase: "hash_gate", error_source: "algo_probe" }),
    { action: "raise", source: "algo_probe", body_form: "empty" },
  );
});

test("convert, timezone, uuid gates", () => {
  assert.deepEqual(
    call({
      phase: "convert_gate",
      src_truthy: true,
      dst_truthy: false,
      kw_dst_truthy: false,
      src_missing: false,
      dst_missing: true,
    }),
    { action: "fail_units", src_form: "given", dst_form: "empty" },
  );
  assert.deepEqual(
    call({ phase: "convert_value", value_text: "1.5" }),
    { action: "proceed", value: "1.5" },
  );
  assert.deepEqual(call({ phase: "convert_value", error_kind: "fail" }), {
    action: "fail_value",
  });
  assert.deepEqual(call({ phase: "timezone_op", now_eq: true }), {
    action: "now",
  });
  assert.deepEqual(
    call({ phase: "timezone_now", to_truthy: false, kw_truthy: true }),
    { action: "proceed", tz_form: "kw" },
  );
  assert.deepEqual(
    call({
      phase: "timezone_body",
      time_truthy: false,
      kw_truthy: false,
      body_missing: true,
    }),
    { action: "fail_time", body_form: "empty" },
  );
  assert.deepEqual(
    call({
      phase: "timezone_args",
      from_truthy: false,
      to_truthy: true,
    }),
    { action: "proceed", from_form: "default", to_form: "given" },
  );
  assert.deepEqual(call({ phase: "uuid_gate", version_text: "4" }), {
    action: "proceed",
    version: "4",
  });
  assert.deepEqual(call({ phase: "uuid_gate", version_text: "2" }), {
    action: "fail_version",
  });
  assert.deepEqual(call({ phase: "uuid_gate", error_kind: "fail" }), {
    action: "fail_version",
  });
  assert.deepEqual(call({ phase: "uuid_result", failed: true }), {
    action: "fail_generate",
  });
});

test("roman and slug gates", () => {
  assert.deepEqual(call({ phase: "roman_op", from_eq: false }), {
    action: "to_roman",
  });
  assert.deepEqual(
    call({
      phase: "roman_body",
      value_truthy: true,
      body_nonempty: true,
    }),
    { action: "proceed", body_form: "value" },
  );
  assert.deepEqual(
    call({ phase: "roman_value", error_kind: "fail" }),
    { action: "fail_value" },
  );
  assert.deepEqual(
    call({
      phase: "slug_body",
      text_truthy: false,
      kw_truthy: true,
      body_nonempty: false,
    }),
    { action: "fail_text", body_form: "kw" },
  );
  assert.deepEqual(
    call({ phase: "slug_limit", limit_present: false }),
    { action: "proceed", limit: null },
  );
  assert.deepEqual(
    call({
      phase: "slug_limit",
      limit_present: true,
      limit_text: "12",
    }),
    { action: "proceed", limit: "12" },
  );
  assert.deepEqual(call({ phase: "slug_limit", error_kind: "fail" }), {
    action: "fail_limit",
  });
});

test("space guard and bad phase fail closed", () => {
  assert.throws(
    () =>
      dispatchPluginTool({
        space_id: "global_legacy",
        method: "plugin_tool_judgement",
        params: { phase: "uuid_gate", space_id: "other" },
      }),
    PluginToolCoreError,
  );
  assert.throws(() => call({ phase: "nope" }), PluginToolCoreError);
  assert.throws(
    () =>
      dispatchPluginTool({
        space_id: "",
        method: "plugin_tool_judgement",
        params: {},
      }),
    PluginToolCoreError,
  );
});
