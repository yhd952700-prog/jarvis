import assert from "node:assert/strict";
import test from "node:test";

import { dispatchMediaImage } from "./media-image-judgement.ts";

function call(params: Record<string, unknown>, method: string) {
  return dispatchMediaImage({ space_id: "global_legacy", method, params });
}

const side = (value: unknown) => ({ error: null, caught: false, value });

test("generate gate prompt and clamp", () => {
  assert.deepEqual(call({
    prompt_error: null, prompt_empty: true,
    width: side(512), height: side(512),
  }, "generate_gate"), { action: "raise_prompt" });
  assert.deepEqual(call({
    prompt_error: null, prompt_empty: false,
    width: side(10), height: side(99999),
  }, "generate_gate"), { action: "clamp", width: 256, height: 1024 });
  assert.deepEqual(call({
    prompt_error: null, prompt_empty: false,
    width: { error: null, caught: true, value: null },
    height: side(300.9),
  }, "generate_gate"), { action: "clamp", width: 1024, height: 300 });
  assert.deepEqual(call({
    prompt_error: "AttributeError", prompt_empty: false,
    width: side(512), height: side(512),
  }, "generate_gate"), { action: "raise", source: "prompt" });
  assert.deepEqual(call({
    prompt_error: null, prompt_empty: false,
    width: { error: "RuntimeError", caught: false, value: null },
    height: side(512),
  }, "generate_gate"), { action: "raise", source: "width" });
});

test("engine gate and auto outcome", () => {
  assert.deepEqual(call({ engine_error: null, engine_token: "auto" },
    "engine_gate"), { action: "auto", suffix: "jpg" });
  assert.deepEqual(call({ engine_error: null, engine_token: "procedural" },
    "engine_gate"), { action: "procedural", suffix: "png" });
  assert.deepEqual(call({ engine_error: null, engine_token: "pollinations" },
    "engine_gate"), { action: "pollinations", suffix: "jpg" });
  assert.deepEqual(call({ engine_error: null, engine_token: "other" },
    "engine_gate"), { action: "raise_unknown" });
  assert.deepEqual(call({ engine_error: "AttributeError", engine_token: "other" },
    "engine_gate"), { action: "raise", source: "engine" });
  assert.deepEqual(call({ pollinations_error: false }, "auto_outcome"),
    { action: "return" });
  assert.deepEqual(call({ pollinations_error: true }, "auto_outcome"), {
    action: "fallback", fallback_from: "pollinations", note_max: 300,
  });
});

test("pollinations plan and response gates", () => {
  assert.deepEqual(call({
    seed_present: false, seed_error: null, seed_value: null,
  }, "pollinations_plan"), {
    action: "request", include_seed: false, seed: null,
    nologo: "true", model: "flux",
  });
  assert.deepEqual(call({
    seed_present: true, seed_error: null, seed_value: 7,
  }, "pollinations_plan"), {
    action: "request", include_seed: true, seed: 7,
    nologo: "true", model: "flux",
  });
  assert.deepEqual(call({
    seed_present: true, seed_error: "ValueError", seed_value: null,
  }, "pollinations_plan"), { action: "raise", source: "seed" });
  const ok = {
    request_error: false, ct_error: null, ct_image: true,
    size: 2048, image_error: false, format_truthy: true,
  };
  assert.deepEqual(call(ok, "pollinations_response"),
    { action: "accept", format_source: "image" });
  assert.deepEqual(call({ ...ok, format_truthy: false },
    "pollinations_response"), { action: "accept", format_source: "jpeg" });
  assert.deepEqual(call({ ...ok, request_error: true },
    "pollinations_response"), { action: "raise_request" });
  assert.deepEqual(call({ ...ok, ct_image: false },
    "pollinations_response"), { action: "raise_content_type" });
  assert.deepEqual(call({ ...ok, size: 1023 }, "pollinations_response"),
    { action: "raise_size" });
  assert.deepEqual(call({ ...ok, size: 1024 }, "pollinations_response"),
    { action: "accept", format_source: "image" });
  assert.deepEqual(call({ ...ok, image_error: true },
    "pollinations_response"), { action: "raise_image" });
});

test("palette night providers out_name", () => {
  assert.deepEqual(call({
    lower_error: null,
    matches: [false, true, false, false, false, false],
  }, "palette_plan"), { action: "keyword", palette_index: 1 });
  assert.deepEqual(call({
    lower_error: null,
    matches: [false, false, false, false, false, false],
  }, "palette_plan"), { action: "rng", rng_bound: 7 });
  assert.deepEqual(call({ lower_error: "AttributeError", matches: [] },
    "palette_plan"), { action: "raise", source: "lower" });
  assert.deepEqual(call({
    lower_error: null, contains_night: false,
    contains_ye: false, contains_xing: true,
  }, "night"), { night: true });
  assert.deepEqual(call({
    lower_error: null, contains_night: false,
    contains_ye: false, contains_xing: false,
  }, "night"), { night: false });
  const rows = call({}, "providers") as { rows: unknown[] };
  assert.equal(rows.rows.length, 3);
  assert.deepEqual(call({ encode_error: null }, "out_name"),
    { action: "name", digest_chars: 8 });
  assert.deepEqual(call({ encode_error: "UnicodeEncodeError" }, "out_name"),
    { action: "raise", source: "encode" });
});

test("space guard", () => {
  assert.throws(() => dispatchMediaImage({
    space_id: "global_legacy", method: "providers",
    params: { media_image_space_id: "other" },
  }));
});
