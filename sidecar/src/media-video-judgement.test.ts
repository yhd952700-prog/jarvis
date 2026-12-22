import assert from "node:assert/strict";
import test from "node:test";

import { dispatchMediaVideo } from "./media-video-judgement.ts";

function call(params: Record<string, unknown>, method: string) {
  return dispatchMediaVideo({ space_id: "global_legacy", method, params });
}

const fin = (value: number) => ({ error: null, kind: "finite", value });
const kind = (k: string) => ({ error: null, kind: k, value: null });
const fps = (value: number) => ({ error: null, value, value_str: null });

test("source gate and params clamps", () => {
  assert.deepEqual(call({ path_error: null, is_file_error: null,
    is_file: false }, "source_gate"), { action: "raise_missing" });
  assert.deepEqual(call({ path_error: "TypeError", is_file_error: null,
    is_file: false }, "source_gate"), { action: "raise", source: "path" });
  assert.deepEqual(call({ duration: fin(0.01), fps: fps(1),
    zoom: fin(0) }, "params"),
  { action: "clamp", duration: 1, fps: 12, zoom: 1 });
  assert.deepEqual(call({ duration: fin(99), fps: fps(99),
    zoom: fin(9) }, "params"),
  { action: "clamp", duration: 30, fps: 30, zoom: 1.5 });
  assert.deepEqual(call({ duration: kind("nan"), fps: fps(24),
    zoom: kind("nan") }, "params"),
  { action: "clamp", duration: 30, fps: 24, zoom: 1.5 });
  assert.deepEqual(call({ duration: kind("-inf"), fps:
    { error: null, value: null, value_str: "-99999999999999999" },
    zoom: kind("inf") }, "params"),
  { action: "clamp", duration: 1, fps: 12, zoom: 1.5 });
  assert.deepEqual(call({ duration: { error: "ValueError", kind: null,
    value: null }, fps: fps(24), zoom: fin(1.15) }, "params"),
  { action: "raise", source: "duration" });
});

test("ffmpeg and size gates", () => {
  const base = { ffmpeg_which_error: null, ffmpeg_truthy_error: null,
    ffmpeg_present: true, ffprobe_which_error: null,
    ffprobe_truthy_error: null, ffprobe_present: true };
  assert.deepEqual(call(base, "ffmpeg_gate"), { action: "proceed" });
  assert.deepEqual(call({ ...base, ffmpeg_present: false }, "ffmpeg_gate"),
    { action: "raise_ffmpeg" });
  assert.deepEqual(call({ ...base, ffprobe_present: false }, "ffmpeg_gate"),
    { action: "raise_ffprobe" });
  assert.deepEqual(call({ open_error: null, width_cmp_error: null,
    width_small: true, height_cmp_error: null, height_small: false },
  "size_gate"), { action: "raise_small" });
  assert.deepEqual(call({ open_error: "OSError", width_cmp_error: null,
    width_small: false, height_cmp_error: null, height_small: false },
  "size_gate"), { action: "raise", source: "open" });
});

test("render plan frames and step", () => {
  const plan = call({ duration: 5, fps: 24, zoom: 1.15 }, "render_plan");
  assert.equal(plan.frames, 120);
  assert.equal(plan.timeout, 300);
  assert.equal(plan.codec, "libx264");
  assert.ok(Math.abs((plan.step as number) - 0.15 / 120) < 1e-15);
  assert.equal(call({ duration: 1, fps: 12, zoom: 1 },
    "render_plan").frames, 12);
});

test("ffmpeg and probe outcomes", () => {
  assert.deepEqual(call({ run_error: null, returncode_cmp_error: null,
    returncode_nonzero: true, out_is_file_error: null,
    out_is_file: false }, "ffmpeg_outcome"),
  { action: "raise_ffmpeg_failed", stderr_cap: 300 });
  assert.deepEqual(call({ run_error: null, returncode_cmp_error: null,
    returncode_nonzero: false, out_is_file_error: null,
    out_is_file: true }, "ffmpeg_outcome"), { action: "accept" });
  assert.deepEqual(call({}, "probe_plan"), { action: "probe", timeout: 30,
    entries: ["format=duration", "stream=codec_name,width,height"] });
  assert.deepEqual(call({ run_error: null, returncode_cmp_error: null,
    returncode_nonzero: true, stage_error: null, has_stream: false },
  "probe_outcome"), { action: "raise_probe_failed", stderr_cap: 200 });
  assert.deepEqual(call({ run_error: null, returncode_cmp_error: null,
    returncode_nonzero: false, stage_error: null, has_stream: false },
  "probe_outcome"), { action: "raise_no_stream" });
  assert.deepEqual(call({ run_error: null, returncode_cmp_error: null,
    returncode_nonzero: false, stage_error: "loads", has_stream: false },
  "probe_outcome"), { action: "raise", source: "loads" });
});

test("final gate tolerance and nan quirk", () => {
  assert.deepEqual(call({ info_duration: fin(5.6), duration: 5 },
    "final_gate"), { action: "accept", engine: "kenburns" });
  assert.deepEqual(call({ info_duration: fin(5.61), duration: 5 },
    "final_gate"), { action: "raise_duration_mismatch" });
  assert.deepEqual(call({ info_duration: kind("nan"), duration: 5 },
    "final_gate"), { action: "accept", engine: "kenburns" });
  assert.deepEqual(call({ info_duration: kind("inf"), duration: 5 },
    "final_gate"), { action: "raise_duration_mismatch" });
  assert.throws(() => dispatchMediaVideo({
    space_id: "global_legacy", method: "nope", params: {},
  }), /unknown media-video method/);
  assert.throws(() => dispatchMediaVideo({
    space_id: "global_legacy", method: "probe_plan",
    params: { media_video_space_id: "other" },
  }), /space does not match/);
});
