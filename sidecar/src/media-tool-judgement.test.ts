import assert from "node:assert/strict";
import test from "node:test";

import {
  MediaToolCoreError,
  dispatchMediaTool,
} from "./media-tool-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchMediaTool({
    space_id: "global_legacy",
    method: "media_tool_judgement",
    params,
  });
}

test("image prompt and size gates", () => {
  assert.deepEqual(call({ phase: "image_prompt", prompt_nonempty: true }), {
    action: "proceed",
  });
  assert.deepEqual(call({ phase: "image_prompt", prompt_nonempty: false }), {
    action: "fail_prompt",
  });
  assert.deepEqual(
    call({ phase: "image_prompt", error_source: "prompt_probe" }),
    { action: "raise", source: "prompt_probe" },
  );
  assert.deepEqual(
    call({ phase: "image_size", width_text: "1024", height_text: "-3" }),
    { action: "proceed", width: "1024", height: "-3" },
  );
  assert.deepEqual(call({ phase: "image_size", error_kind: "fail" }), {
    action: "fail_size",
  });
  assert.deepEqual(
    call({
      phase: "image_size",
      error_kind: "raise",
      error_source: "width_probe",
    }),
    { action: "raise", source: "width_probe" },
  );
});

test("image out, seed, engine, result gates", () => {
  assert.deepEqual(call({ phase: "image_out", explicit_out: true }), {
    action: "proceed",
    explicit_out: true,
  });
  assert.deepEqual(call({ phase: "image_out", explicit_out: false }), {
    action: "proceed",
    explicit_out: false,
  });
  assert.deepEqual(call({ phase: "image_seed", seed_is_none: true }), {
    action: "proceed",
    seed: null,
  });
  assert.deepEqual(
    call({ phase: "image_seed", seed_is_none: false, seed_text: "42" }),
    { action: "proceed", seed: "42" },
  );
  assert.deepEqual(call({ phase: "image_seed", error_kind: "fail" }), {
    action: "fail_seed",
  });
  assert.deepEqual(call({ phase: "image_engine", engine_truthy: true }), {
    action: "proceed",
    engine_form: "given",
  });
  assert.deepEqual(call({ phase: "image_engine", engine_truthy: false }), {
    action: "proceed",
    engine_form: "auto",
  });
  assert.deepEqual(call({ phase: "image_engine", error_kind: "fail" }), {
    action: "fail_engine",
  });
  assert.deepEqual(call({ phase: "image_result", fallback_truthy: true }), {
    action: "proceed",
    include_fallback: true,
  });
  assert.deepEqual(call({ phase: "image_result", fallback_truthy: false }), {
    action: "proceed",
    include_fallback: false,
  });
});

test("video duration and source gates", () => {
  assert.deepEqual(
    call({ phase: "video_duration", duration_text: "5.0" }),
    { action: "proceed", duration: "5.0" },
  );
  for (const bad of ["0.5", "30.1", "nan", "inf", "-inf"]) {
    assert.deepEqual(call({ phase: "video_duration", duration_text: bad }), {
      action: "fail_range",
    });
  }
  assert.deepEqual(
    call({ phase: "video_duration", error_kind: "fail" }),
    { action: "fail_duration" },
  );
  assert.deepEqual(call({ phase: "video_image", image_nonempty: true }), {
    action: "source_image",
  });
  assert.deepEqual(call({ phase: "video_image", image_nonempty: false }), {
    action: "need_prompt",
  });
  assert.deepEqual(call({ phase: "video_prompt", prompt_nonempty: true }), {
    action: "source_prompt",
  });
  assert.deepEqual(call({ phase: "video_prompt", prompt_nonempty: false }), {
    action: "fail_empty",
  });
});

test("space guard and bad phase fail closed", () => {
  assert.throws(
    () =>
      dispatchMediaTool({
        space_id: "global_legacy",
        method: "media_tool_judgement",
        params: { phase: "image_prompt", space_id: "other" },
      }),
    MediaToolCoreError,
  );
  assert.throws(() => call({ phase: "nope" }), MediaToolCoreError);
  assert.throws(
    () =>
      dispatchMediaTool({
        space_id: "",
        method: "media_tool_judgement",
        params: {},
      }),
    MediaToolCoreError,
  );
});
