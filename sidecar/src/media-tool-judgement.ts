// Media-tool judgement core: the deterministic
// verdicts behind image_generate and
// video_generate in src/ai/tools/media_tools.py --
// the image prompt-empty gate, the size int gate,
// the explicit out_path strip gate, the seed
// None/int gate, the engine auto-fallback form,
// the fallback_from inclusion gate, the video
// duration float gate with its 1-30 second range
// gate, and the image-over-prompt-over-empty
// source selection form. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing
// -- Python keeps the probes (truthiness, strip,
// int/float coercion, in the old order, staged so
// a failing gate never probes later operands),
// the path containment and the image/video
// generation as the data plane, passing typed
// facts only (probe booleans, numeric decimal
// strings, probe error kind/source); the prompt,
// the paths and the engine name never cross, and
// error text is refilled locally from the verdict
// returned here. A probe exception is re-raised
// locally from the source this core selects in
// the old evaluation order. A core outage fails
// closed and no media-tool verdict is fabricated.
// Cold path only: a few judgements per tool call,
// never a per-row loop.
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
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own media
// tool contract, moved here verbatim. Quirks
// preserved: an empty stripped prompt fails
// before size is probed; width is probed before
// height and a width failure never probes height;
// the explicit-out strip gate runs before the
// seed gate, and out_path resolution (Python data
// plane) still sits between them; seed None stays
// None, any other seed must coerce to int; a
// falsy engine becomes the literal auto form; a
// truthy fallback_from adds fallback_from and
// note to the payload; a duration that coerces
// but is NaN, infinite or outside 1-30 seconds
// fails the range gate (the old chained
// comparison is false for NaN); a non-empty
// stripped image_path wins over prompt, a
// non-empty stripped prompt generates the source
// image, both empty fails. Narrowing registered:
// non-standard operands (evil truthiness/strip/
// int/float probes) keep their Python probes
// locally in the old order and this core selects
// the error source / verdict form for the
// extracted facts; int/float coercion itself is
// a Python probe, the gate decision is here.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (tool operation rules
// are owner-global and no Space data crosses);
// a payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MediaToolCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "MediaToolCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new MediaToolCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function raiseSource(source: unknown): Verdict {
  return { action: "raise", source: String(source) };
}

// A captured probe failure: "fail" is the old
// TypeError/ValueError tool-fail form, "raise"
// re-raises the probe exception locally.
function probeError(
  params: Record<string, unknown>,
  failAction: string,
): Verdict | null {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.error_kind === "raise") {
    return raiseSource(params.error_probe ?? "probe");
  }
  if (params.error_kind === "fail") return { action: failAction };
  return null;
}

function imagePromptOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return params.prompt_nonempty === true
    ? { action: "proceed" }
    : { action: "fail_prompt" };
}

function imageSizeOp(params: Record<string, unknown>): Verdict {
  const err = probeError(params, "fail_size");
  if (err) return err;
  return {
    action: "proceed",
    width: String(params.width_text ?? ""),
    height: String(params.height_text ?? ""),
  };
}

function imageOutOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return {
    action: "proceed",
    explicit_out: params.explicit_out === true,
  };
}

function imageSeedOp(params: Record<string, unknown>): Verdict {
  const err = probeError(params, "fail_seed");
  if (err) return err;
  return {
    action: "proceed",
    seed:
      params.seed_is_none === true
        ? null
        : String(params.seed_text ?? ""),
  };
}

function imageEngineOp(params: Record<string, unknown>): Verdict {
  // The old engine-or-auto probe sat inside the
  // generation try, so its failure is the tool-fail
  // form, not a re-raise.
  const err = probeError(params, "fail_engine");
  if (err) return err;
  return {
    action: "proceed",
    engine_form: params.engine_truthy === true ? "given" : "auto",
  };
}

function imageResultOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return {
    action: "proceed",
    include_fallback: params.fallback_truthy === true,
  };
}

function videoDurationOp(params: Record<string, unknown>): Verdict {
  const err = probeError(params, "fail_duration");
  if (err) return err;
  const text = String(params.duration_text ?? "");
  const value = Number(text);
  // The old chained comparison 1.0 <= d <= 30.0 is
  // false for NaN and the infinities.
  return value >= 1.0 && value <= 30.0
    ? { action: "proceed", duration: text }
    : { action: "fail_range" };
}

function videoImageOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return params.image_nonempty === true
    ? { action: "source_image" }
    : { action: "need_prompt" };
}

function videoPromptOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return params.prompt_nonempty === true
    ? { action: "source_prompt" }
    : { action: "fail_empty" };
}

export interface MediaToolRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchMediaTool(
  request: MediaToolRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.media_tool_space_id);
  switch (request.method) {
    case "media_tool_judgement":
      switch (params.phase) {
        case "image_prompt":
          return imagePromptOp(params);
        case "image_size":
          return imageSizeOp(params);
        case "image_out":
          return imageOutOp(params);
        case "image_seed":
          return imageSeedOp(params);
        case "image_engine":
          return imageEngineOp(params);
        case "image_result":
          return imageResultOp(params);
        case "video_duration":
          return videoDurationOp(params);
        case "video_image":
          return videoImageOp(params);
        case "video_prompt":
          return videoPromptOp(params);
        default:
          return fail(
            "bad_phase",
            `unknown media tool phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown media tool method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MediaToolRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchMediaTool(request) }),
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
