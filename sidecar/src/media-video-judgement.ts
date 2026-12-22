// Media video judgement core: the deterministic
// verdicts behind the image-to-video surface
// (src/media/video.py) -- source-image existence
// gate and evaluation order, duration/fps/zoom
// conversion outcomes and 1..30 / 12..30 /
// 1.0..1.5 clamps including nan/inf outcomes,
// ffmpeg/ffprobe availability gate order,
// source-image size gate, frames/step render
// plan with timeout and codec shape, ffmpeg
// failure gate and stderr cap, ffprobe stream
// selection and field conversion order, duration
// tolerance gate and engine name. This core
// stores nothing and reads nothing -- Python
// keeps the shutil/PIL/subprocess/json/filesystem
// probes, passing typed facts only (probe
// outcomes, counts, equality tokens); paths and
// error originals never cross IPC and are
// refilled locally, and a probe exception is
// re-raised locally from the source this core
// selects in the old evaluation order. Cold path
// (user-triggered image-to-video tool); a core
// outage fails closed and no verdict is
// fabricated.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/media/video.py): the rules are JARVIS's
// own judgement, moved here verbatim so media
// video judgement has ONE authority; the Python
// copy is deleted. Quirks preserved: a missing
// source is refused before any parameter
// conversion; nan duration clamps to 30 and nan
// zoom to 1.5 (Python min/max order); ffmpeg is
// required before ffprobe is even probed; the
// output directory is created before rendering;
// a probed duration of nan passes the tolerance
// gate (abs(nan) > 0.6 is false).
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the media surface is
// owner-global at this seam); a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MediaVideoCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "MediaVideoCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new MediaVideoCoreError(reason, message, params);
}

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asBool(value: unknown): boolean {
  return value === true;
}

function errName(value: unknown): string | null {
  return typeof value === "string" && value ? value : null;
}

function raiseSource(source: string): Record<string, unknown> {
  return { action: "raise", source };
}

function sourceGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.path_error)) return raiseSource("path");
  if (errName(params.is_file_error)) return raiseSource("is_file");
  if (!asBool(params.is_file)) return { action: "raise_missing" };
  return { action: "proceed" };
}

function clampFloat(
  fact: Record<string, unknown>,
  lo: number,
  hi: number,
): number {
  // Python max(lo, min(hi, nan)) is hi: min keeps hi
  // because nan < hi is false.
  if (fact.kind === "nan" || fact.kind === "inf") return hi;
  if (fact.kind === "-inf") return lo;
  const value = typeof fact.value === "number" ? fact.value : hi;
  return Math.max(lo, Math.min(hi, value));
}

function clampFps(fact: Record<string, unknown>): number {
  if (typeof fact.value_str === "string" && fact.value_str) {
    return fact.value_str.startsWith("-") ? 12 : 30;
  }
  const value = typeof fact.value === "number" ? Math.trunc(fact.value) : 30;
  return Math.max(12, Math.min(30, value));
}

function paramsOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const duration = asObj(params.duration);
  if (errName(duration.error)) return raiseSource("duration");
  const fps = asObj(params.fps);
  if (errName(fps.error)) return raiseSource("fps");
  const zoom = asObj(params.zoom);
  if (errName(zoom.error)) return raiseSource("zoom");
  return {
    action: "clamp",
    duration: clampFloat(duration, 1.0, 30.0),
    fps: clampFps(fps),
    zoom: clampFloat(zoom, 1.0, 1.5),
  };
}

function ffmpegGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.ffmpeg_which_error)) {
    return raiseSource("ffmpeg_which");
  }
  if (errName(params.ffmpeg_truthy_error)) {
    return raiseSource("ffmpeg_truthy");
  }
  if (!asBool(params.ffmpeg_present)) return { action: "raise_ffmpeg" };
  if (errName(params.ffprobe_which_error)) {
    return raiseSource("ffprobe_which");
  }
  if (errName(params.ffprobe_truthy_error)) {
    return raiseSource("ffprobe_truthy");
  }
  if (!asBool(params.ffprobe_present)) return { action: "raise_ffprobe" };
  return { action: "proceed" };
}

function sizeGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.open_error)) return raiseSource("open");
  if (errName(params.width_cmp_error)) return raiseSource("width_cmp");
  if (asBool(params.width_small)) return { action: "raise_small" };
  if (errName(params.height_cmp_error)) return raiseSource("height_cmp");
  if (asBool(params.height_small)) return { action: "raise_small" };
  return { action: "proceed" };
}

function renderPlanOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const duration = typeof params.duration === "number" ? params.duration : 5.0;
  const fps = typeof params.fps === "number" ? Math.trunc(params.fps) : 24;
  const zoom = typeof params.zoom === "number" ? params.zoom : 1.15;
  const frames = Math.max(1, Math.trunc(duration * fps));
  const step = (zoom - 1.0) / Math.max(frames, 1);
  return {
    action: "render",
    program: "ffmpeg",
    frames,
    step,
    timeout: 300,
    codec: "libx264",
    pix_fmt: "yuv420p",
    movflags: "+faststart",
  };
}

function ffmpegOutcomeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.run_error)) return raiseSource("run");
  if (errName(params.returncode_cmp_error)) {
    return raiseSource("returncode_cmp");
  }
  if (asBool(params.returncode_nonzero)) {
    return { action: "raise_ffmpeg_failed", stderr_cap: 300 };
  }
  if (errName(params.out_is_file_error)) {
    return raiseSource("out_is_file");
  }
  if (!asBool(params.out_is_file)) {
    return { action: "raise_ffmpeg_failed", stderr_cap: 300 };
  }
  return { action: "accept" };
}

function probePlanOp(): Record<string, unknown> {
  return {
    action: "probe",
    timeout: 30,
    entries: ["format=duration", "stream=codec_name,width,height"],
  };
}

function probeOutcomeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.run_error)) return raiseSource("run");
  if (errName(params.returncode_cmp_error)) {
    return raiseSource("returncode_cmp");
  }
  if (asBool(params.returncode_nonzero)) {
    return { action: "raise_probe_failed", stderr_cap: 200 };
  }
  if (typeof params.stage_error === "string" && params.stage_error) {
    return raiseSource(params.stage_error);
  }
  if (!asBool(params.has_stream)) return { action: "raise_no_stream" };
  return { action: "accept" };
}

function finalGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const info = asObj(params.info_duration);
  const duration = typeof params.duration === "number" ? params.duration : 0;
  // Python abs(nan - duration) > 0.6 is false: nan passes.
  if (info.kind === "nan") return { action: "accept", engine: "kenburns" };
  if (info.kind === "inf" || info.kind === "-inf") {
    return { action: "raise_duration_mismatch" };
  }
  const value = typeof info.value === "number" ? info.value : 0;
  if (Math.abs(value - duration) > 0.6) {
    return { action: "raise_duration_mismatch" };
  }
  return { action: "accept", engine: "kenburns" };
}

export interface MediaVideoRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchMediaVideo(
  request: MediaVideoRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.media_video_space_id);
  switch (request.method) {
    case "source_gate":
      return sourceGateOp(params);
    case "params":
      return paramsOp(params);
    case "ffmpeg_gate":
      return ffmpegGateOp(params);
    case "size_gate":
      return sizeGateOp(params);
    case "render_plan":
      return renderPlanOp(params);
    case "ffmpeg_outcome":
      return ffmpegOutcomeOp(params);
    case "probe_plan":
      return probePlanOp();
    case "probe_outcome":
      return probeOutcomeOp(params);
    case "final_gate":
      return finalGateOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown media-video method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MediaVideoRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchMediaVideo(request),
      }),
    );
  } catch (error) {
    const err = error as Error & {
      reason?: string;
      params?: Record<string, unknown>;
    };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: {
          name: err.name,
          message: err.message,
          reason: err.reason,
          params: err.params,
        },
      }),
    );
    process.exitCode = 1;
  }
}
