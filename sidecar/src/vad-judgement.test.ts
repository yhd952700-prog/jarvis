import assert from "node:assert/strict";
import test from "node:test";

import { dispatchVad } from "./vad-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchVad({
    space_id: "global_legacy",
    method: "vad",
    params,
  });
}

test("model_path env/default selection", () => {
  assert.deepEqual(
    call({ phase: "model_path", stripped_truthy: true }),
    { action: "use_env" },
  );
  assert.deepEqual(
    call({ phase: "model_path", stripped_truthy: false }),
    { action: "use_default" },
  );
  assert.deepEqual(
    call({ phase: "model_path", error_source: "model_path_env" }),
    { action: "raise", source: "model_path_env" },
  );
});

test("status three tiers, engine absence outranks model", () => {
  const engineMissing = call({
    phase: "status",
    engine_present: false,
    model_is_file: true,
  });
  assert.equal(engineMissing.tier, "engine_missing");
  assert.equal(engineMissing.available, false);
  assert.equal(engineMissing.engine, "rms_fallback");
  const modelMissing = call({
    phase: "status",
    engine_present: true,
    model_is_file: false,
  });
  assert.equal(modelMissing.tier, "model_missing");
  assert.equal(modelMissing.available, false);
  assert.match(String(modelMissing.detail_prefix), /Silero VAD/);
  const available = call({
    phase: "status",
    engine_present: true,
    model_is_file: true,
  });
  assert.equal(available.tier, "available");
  assert.equal(available.available, true);
  assert.equal(available.engine, "sherpa-onnx-silero");
});

test("status error source order", () => {
  assert.deepEqual(
    call({
      phase: "status",
      model_path_error: "model_path",
      engine_error: "engine",
    }),
    { action: "raise", source: "model_path" },
  );
  assert.deepEqual(
    call({ phase: "status", engine_error: "engine" }),
    { action: "raise", source: "engine" },
  );
  assert.deepEqual(
    call({
      phase: "status",
      engine_present: true,
      model_file_error: "model_file",
    }),
    { action: "raise", source: "model_file" },
  );
  // Model file error is not selected when engine is missing.
  assert.equal(
    call({
      phase: "status",
      engine_present: false,
      model_file_error: "model_file",
    }).tier,
    "engine_missing",
  );
});

test("rms_speech threshold comparison incl. boundary/non-finite", () => {
  assert.equal(
    call({ phase: "rms_speech", rms_value: 0.01, silence_rms: 0.01 })
      .is_speech,
    true,
  );
  assert.equal(
    call({ phase: "rms_speech", rms_value: 0.009, silence_rms: 0.01 })
      .is_speech,
    false,
  );
  assert.equal(
    call({ phase: "rms_speech", rms_value: "nan", silence_rms: 0.01 })
      .is_speech,
    false,
  );
  assert.equal(
    call({ phase: "rms_speech", rms_value: "inf", silence_rms: "inf" })
      .is_speech,
    true,
  );
  assert.equal(
    call({ phase: "rms_speech", local_speech: true }).is_speech,
    true,
  );
  assert.deepEqual(
    call({ phase: "rms_speech", rms_error: "rms" }),
    { action: "raise", source: "rms" },
  );
});

test("silero config constants", () => {
  assert.deepEqual(call({ phase: "silero_config" }), {
    action: "config",
    threshold: 0.5,
    min_silence_duration: 0.1,
    min_speech_duration: 0.1,
    buffer_size_in_seconds: 30,
    name: "sherpa-onnx-silero",
    tier: "available",
  });
  assert.deepEqual(
    call({ phase: "silero_config", error_source: "import" }),
    { action: "raise", source: "import" },
  );
});

test("sherpa_speech feed/detected verdict and error order", () => {
  assert.deepEqual(
    call({
      phase: "sherpa_speech",
      size_nonzero: true,
      detected_truthy: true,
    }),
    { action: "speech", fed: true, is_speech: true },
  );
  assert.deepEqual(
    call({
      phase: "sherpa_speech",
      size_nonzero: false,
      detected_truthy: false,
    }),
    { action: "speech", fed: false, is_speech: false },
  );
  assert.deepEqual(
    call({
      phase: "sherpa_speech",
      size_error: "asarray",
      feed_error: "feed",
    }),
    { action: "raise", source: "asarray" },
  );
  assert.deepEqual(
    call({ phase: "sherpa_speech", bool_error: "bool" }),
    { action: "raise", source: "bool" },
  );
});

test("factory choice and fallback", () => {
  assert.deepEqual(
    call({ phase: "factory", tier_available: true }),
    { action: "try_sherpa" },
  );
  assert.deepEqual(
    call({ phase: "factory", tier_available: false }),
    { action: "use_rms" },
  );
  assert.deepEqual(
    call({ phase: "factory", error_source: "status" }),
    { action: "raise", source: "status" },
  );
  assert.deepEqual(
    call({ phase: "factory_fallback" }),
    { action: "use_rms" },
  );
});

test("space guard and unknown phase/method refuse", () => {
  assert.throws(
    () => call({ phase: "factory", space_id: "other" }),
    /space does not match/,
  );
  assert.throws(() => call({ phase: "nope" }), /unknown vad phase/);
  assert.throws(
    () => dispatchVad({
      space_id: "global_legacy",
      method: "nope",
      params: {},
    }),
    /unknown vad method/,
  );
  assert.throws(
    () => dispatchVad({ method: "vad", params: {} }),
    /space_id is required/,
  );
});
