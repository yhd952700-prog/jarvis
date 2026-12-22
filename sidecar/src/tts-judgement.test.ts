import assert from "node:assert/strict";
import test from "node:test";

import { dispatchTts } from "./tts-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchTts({
    space_id: "global_legacy",
    method: "tts",
    params,
  });
}

function codes(text: string) {
  return {
    codes: [...text].map((ch) =>
      /[\p{L}\p{N}]/u.test(ch) ? 0 : ch.codePointAt(0)),
    spaces: [...text].map((ch) => /\s/.test(ch)),
  };
}

test("split boundaries and double ellipsis", () => {
  const verdict = call({ phase: "split", ...codes("你好。世界……再见") });
  assert.equal(verdict.action, "split");
  assert.deepEqual(verdict.candidates, [
    [0, 3, true],
    [3, 7, true],
    [7, 9, true],
  ]);
  const blank = call({ phase: "split", ...codes("。  ") });
  assert.deepEqual(blank.candidates, [
    [0, 1, true],
    [1, 3, false],
  ]);
  assert.deepEqual(
    call({ phase: "split", error_source: "len" }),
    { action: "raise", source: "len" },
  );
});

test("detect first complete set", () => {
  assert.deepEqual(call({
    phase: "detect",
    facts: [
      { model: true, voices: false },
      { model: true, voices: true },
    ],
    error_at: -1,
  }), { action: "select", index: 1 });
  assert.deepEqual(call({
    phase: "detect",
    facts: [{ model: false, voices: null }],
    error_at: -1,
  }), { action: "none" });
  assert.deepEqual(call({
    phase: "detect",
    facts: [{ model: null, voices: null }],
    error_source: "join",
    error_at: 0,
  }), { action: "raise", source: "join" });
});

test("status engine selection", () => {
  const onnx = call({
    phase: "status",
    detected: true,
    onnx_installed: true,
    torch_installed: true,
    voices_present: false,
  });
  assert.equal(onnx.engine, "kokoro-onnx");
  assert.equal(onnx.voices_source, "detected_default");
  const torch = call({
    phase: "status",
    detected: false,
    onnx_installed: true,
    torch_installed: true,
    voices_present: false,
  });
  assert.equal(torch.engine, "kokoro");
  assert.equal(torch.model_files_present, false);
  const none = call({
    phase: "status",
    detected: true,
    onnx_installed: false,
    torch_installed: false,
    voices_present: false,
  });
  assert.equal(none.engine, null);
  assert.equal(none.hint_source, "hint");
  assert.equal(none.model_files_present, true);
});

test("check text gates in old order", () => {
  assert.equal(call({
    phase: "check_text",
    clean_empty: true,
    max_error: "max",
  }).action, "raise_empty");
  const tooLong = call({
    phase: "check_text",
    clean_empty: false,
    clean_len: 2001,
    max: 2000,
    max_text: "2000",
  });
  assert.equal(tooLong.action, "raise_too_long");
  assert.equal(tooLong.len_text, "2001");
  const voice = call({
    phase: "check_text",
    clean_empty: false,
    clean_len: 3,
    max: 2000,
    max_text: "2000",
    allowed_truthy: true,
    voice_in: false,
    allowed_count: 13,
  });
  assert.equal(voice.action, "raise_voice");
  assert.equal(voice.suffix, "……");
  assert.equal(call({
    phase: "check_text",
    clean_empty: false,
    clean_len: 3,
    max: 2000,
    max_text: "2000",
    allowed_truthy: false,
    voice_in: null,
  }).action, "ok");
});

test("speed gate and dispatch", () => {
  assert.equal(call({ phase: "speed", speed_value: "0.5" }).action, "ok");
  assert.equal(call({ phase: "speed", speed_value: "2.0" }).action, "ok");
  assert.equal(
    call({ phase: "speed", speed_value: "nan" }).action,
    "raise_speed",
  );
  assert.equal(
    call({ phase: "speed", local_in_range: false }).action,
    "raise_speed",
  );
  assert.deepEqual(
    call({ phase: "dispatch", is_onnx: true, is_torch: false }),
    { action: "onnx" },
  );
  assert.equal(
    call({ phase: "dispatch", is_onnx: false, is_torch: false }).action,
    "raise_unavailable",
  );
});

test("wrap phases", () => {
  assert.deepEqual(
    call({ phase: "voices_file", error: true }),
    { action: "empty" },
  );
  assert.deepEqual(
    call({ phase: "onnx_version", model_name: "kokoro-v1.1-zh.onnx" }),
    { action: "version", version: "1.1" },
  );
  assert.deepEqual(
    call({ phase: "onnx_version", model_name: "kokoro-v1.0.onnx" }),
    { action: "version", version: "1.0" },
  );
  assert.equal(
    call({ phase: "misaki_error" }).action,
    "raise_misaki",
  );
  assert.deepEqual(
    call({ phase: "torch_finish", chunks_empty: false }),
    { action: "ok", sample_rate: 24000, engine: "kokoro" },
  );
  assert.equal(
    call({ phase: "torch_finish", chunks_empty: true }).action,
    "raise_no_audio",
  );
});

test("space guard and unknown method", () => {
  assert.throws(
    () => dispatchTts({
      space_id: "global_legacy",
      method: "tts",
      params: { phase: "speed", speed_value: "1", tts_space_id: "x" },
    }),
    /space does not match/,
  );
  assert.throws(
    () => dispatchTts({
      space_id: "global_legacy",
      method: "nope",
      params: {},
    }),
    /unknown tts method/,
  );
});
