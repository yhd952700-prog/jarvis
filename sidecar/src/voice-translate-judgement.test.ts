import assert from "node:assert/strict";
import test from "node:test";

import { dispatchVoiceTranslate } from "./voice-translate-judgement.ts";

function call(method: string, params: Record<string, unknown> = {}) {
  return dispatchVoiceTranslate({
    space_id: "global_legacy",
    method,
    params,
  });
}

test("text gates: error, empty, too long, ok", () => {
  assert.deepEqual(
    call("translate", { phase: "text", error: true }),
    { action: "raise", source: "text" },
  );
  assert.deepEqual(
    call("translate", { phase: "text", cleaned_empty: true }),
    { action: "raise_empty_text" },
  );
  assert.deepEqual(
    call("translate", { phase: "text", cleaned_len: 5001 }),
    { action: "raise_too_long", max_chars: 5000 },
  );
  assert.deepEqual(
    call("translate", { phase: "text", cleaned_len: 5000 }),
    { action: "probe_target" },
  );
});

test("target and source gates with auto fallback", () => {
  assert.deepEqual(
    call("translate", { phase: "target", error: true }),
    { action: "raise", source: "target" },
  );
  assert.deepEqual(
    call("translate", { phase: "target", target_empty: true }),
    { action: "raise_empty_target" },
  );
  assert.deepEqual(
    call("translate", { phase: "target", target_empty: false }),
    { action: "probe_source" },
  );
  assert.deepEqual(
    call("translate", {
      phase: "source", error: true, provider_arg_present: true,
    }),
    { action: "raise", source: "source" },
  );
  assert.deepEqual(
    call("translate", {
      phase: "source", source_empty: true, provider_arg_present: false,
    }),
    { action: "resolve_provider", source_fallback: true },
  );
  assert.deepEqual(
    call("translate", {
      phase: "source", source_empty: false, provider_arg_present: true,
    }),
    { action: "probe_provider", source_fallback: false },
  );
});

test("provider gate: resolve error, absent, mock, real", () => {
  assert.deepEqual(
    call("translate", { phase: "provider", resolve_error: true }),
    { action: "raise", source: "resolve" },
  );
  assert.deepEqual(
    call("translate", { phase: "provider", provider_present: false }),
    { action: "raise_unavailable" },
  );
  assert.deepEqual(
    call("translate", {
      phase: "provider", provider_present: true, class_error: true,
    }),
    { action: "raise", source: "class_name" },
  );
  assert.deepEqual(
    call("translate", {
      phase: "provider", provider_present: true,
      class_name_lower: "mockprovider",
    }),
    { action: "raise_unavailable" },
  );
  assert.deepEqual(
    call("translate", {
      phase: "provider", provider_present: true,
      class_name_lower: "openaiadapter",
    }),
    { action: "probe_chat" },
  );
});

test("chat and model gates", () => {
  assert.deepEqual(
    call("translate", { phase: "chat", error: true }),
    { action: "raise", source: "chat" },
  );
  assert.deepEqual(
    call("translate", { phase: "chat", translated_empty: true }),
    { action: "raise_empty_translation" },
  );
  assert.deepEqual(
    call("translate", { phase: "chat", translated_empty: false }),
    { action: "probe_model" },
  );
  assert.deepEqual(
    call("translate", { phase: "model", error: true }),
    { action: "raise", source: "model" },
  );
  assert.deepEqual(
    call("translate", { phase: "model", model_empty: true }),
    { action: "done", tier: "model-gateway", model_fallback: true },
  );
  assert.deepEqual(
    call("translate", { phase: "model", model_empty: false }),
    { action: "done", tier: "model-gateway", model_fallback: false },
  );
});

test("segments resolve-first gate", () => {
  assert.deepEqual(
    call("segments", { phase: "start", provider_arg_present: false }),
    { action: "resolve_provider" },
  );
  assert.deepEqual(
    call("segments", { phase: "start", provider_arg_present: true }),
    { action: "iterate" },
  );
  assert.deepEqual(
    call("segments", { phase: "resolved", error: true }),
    { action: "raise", source: "resolve" },
  );
  assert.deepEqual(
    call("segments", { phase: "resolved", error: false }),
    { action: "iterate" },
  );
});

test("space guard and unknown method fail closed", () => {
  assert.throws(
    () => dispatchVoiceTranslate({
      space_id: "global_legacy", method: "translate",
      params: { phase: "text", cleaned_len: 1, space_id: "other" },
    }),
    /space/,
  );
  assert.throws(() => call("bogus", {}), /unknown/);
  assert.throws(
    () => dispatchVoiceTranslate({ method: "translate", params: {} }),
    /space_id/,
  );
});
