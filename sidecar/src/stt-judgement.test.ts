import assert from "node:assert/strict";
import test from "node:test";

import { dispatchStt } from "./stt-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchStt({
    space_id: "global_legacy",
    method: "stt",
    params,
  });
}

test("normalize fallback selection", () => {
  assert.deepEqual(
    call({ phase: "normalize", stripped_truthy: true }),
    { action: "use_stripped" },
  );
  assert.deepEqual(
    call({ phase: "normalize", stripped_truthy: false }),
    { action: "use_default" },
  );
  assert.deepEqual(
    call({ phase: "normalize", error_source: "strip" }),
    { action: "raise", source: "strip" },
  );
});

test("check_audio suffix empty size gates", () => {
  assert.deepEqual(call({
    phase: "check_audio",
    suffix_present: true,
    suffix_allowed: false,
  }), {
    action: "raise_suffix",
    prefix: "不支持的录音格式：",
    middle: "；支持 ",
  });
  assert.equal(call({
    phase: "check_audio",
    suffix_present: true,
    suffix_allowed: true,
    len_a: 0,
  }).action, "raise_empty");
  const big = call({
    phase: "check_audio",
    suffix_present: false,
    len_a: 30 * 1024 * 1024,
    len_b: 30 * 1024 * 1024,
    len_c: 30 * 1024 * 1024,
    max: 25 * 1024 * 1024,
  });
  assert.equal(big.action, "raise_too_big");
  assert.equal(big.mb, 30);
  assert.deepEqual(call({
    phase: "check_audio",
    suffix_present: false,
    len_a: 5,
    len_b: 5,
    max: 25 * 1024 * 1024,
  }), { action: "ok", suffix_source: "default", suffix: ".webm" });
});

test("status engine hint note selection", () => {
  const faster = call({
    phase: "status",
    faster: true,
    cpp_present: true,
    model_ready: true,
    model_stripped_truthy: false,
  });
  assert.equal(faster.engine, "faster-whisper");
  assert.equal(faster.available, true);
  assert.equal(faster.hint_source, "empty");
  assert.equal(faster.model_source, "use_default");
  const none = call({
    phase: "status",
    faster: false,
    cpp_present: false,
    model_ready: false,
    model_stripped_truthy: true,
  });
  assert.equal(none.engine, null);
  assert.equal(none.available, false);
  assert.equal(none.hint_source, "faster_hint");
  assert.match(String(none.note), /还没下载/);
});

test("dispatch and segments gate", () => {
  assert.deepEqual(
    call({ phase: "dispatch", faster: true }),
    { action: "faster" },
  );
  assert.deepEqual(
    call({ phase: "dispatch", faster: false, cpp_present: true }),
    { action: "cpp" },
  );
  const unavailable = call({
    phase: "dispatch",
    faster: false,
    cpp_present: false,
  });
  assert.equal(unavailable.action, "raise_unavailable");
  assert.equal(unavailable.hint_source, "cpp_hint");
  assert.equal(
    call({ phase: "segments_gate", faster: false }).hint_source,
    "faster_hint",
  );
});

test("model load error classification priority", () => {
  assert.equal(call({
    phase: "model_load_error",
    keys: { k429: true, connection: true },
  }).category, "rate_limit");
  assert.equal(call({
    phase: "model_load_error",
    keys: { timeout: true },
  }).category, "offline");
  assert.equal(call({
    phase: "model_load_error",
    keys: {},
  }).category, "generic");
});

test("collect filtering and time clamping", () => {
  const verdict = call({
    phase: "collect",
    error_at: -1,
    facts: [
      { keep: false, start: 0, end: 1 },
      { keep: true, start: -2, end: null },
      { keep: true, start: 3, end: 2 },
      { keep: true, start: "nan", end: "inf" },
    ],
  });
  assert.deepEqual(verdict.kept, [
    { index: 1, start: 0, end: 0 },
    { index: 2, start: 3, end: 3 },
    { index: 3, start: 0, end: "inf" },
  ]);
  assert.deepEqual(call({
    phase: "collect",
    error_at: 1,
    error_source: "float",
    facts: [{ keep: true, start: 0, end: 1 }, { keep: false }],
  }), { action: "raise", source: "float" });
});

test("wrap phases and space guard", () => {
  assert.deepEqual(call({
    phase: "type_error_fallback",
    has_metadata_errors: true,
    suffix_is_wav: true,
  }), { action: "wav_fallback" });
  assert.equal(call({
    phase: "type_error_fallback",
    has_metadata_errors: false,
    suffix_is_wav: true,
  }).action, "reraise");
  assert.equal(call({
    phase: "whisper_gate",
    path_present: true,
    is_file: false,
  }).action, "raise_unavailable");
  assert.equal(call({
    phase: "whisper_result",
    returncode: 2,
  }).action, "raise_runtime");
  assert.throws(
    () => dispatchStt({
      space_id: "global_legacy",
      method: "stt",
      params: { phase: "normalize", stt_space_id: "other" },
    }),
    /space does not match/,
  );
});
