// Media image judgement core: the deterministic
// verdicts behind the image-generation surface
// (src/media/providers.py) -- generate prompt
// strip/empty gate, width/height int conversion
// outcome and 256..1024 clamp, engine normalise
// outcome and unknown-engine gate, procedural /
// pollinations / auto dispatch with auto fallback
// marking and note cap, pollinations seed
// inclusion and int conversion, request params
// shape, response content-type / size / image
// gates and format refill selection, palette
// keyword-order selection with rng fallback bound,
// night detection, provider registry rows, and
// output-name digest length. This core stores
// nothing and reads nothing -- Python keeps the
// httpx/PIL/hash/rng/clock/filesystem probes and
// rendering, passing typed facts only (probe
// outcomes, counts, equality/containment tokens);
// the prompt and error originals never cross IPC
// and are refilled locally, and a probe exception
// is re-raised locally from the source this core
// selects in the old evaluation order. Cold path
// (user-triggered image generation); a core outage
// fails closed and no verdict is fabricated.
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
// in src/media/providers.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// media image judgement has ONE authority; the
// Python copy is deleted. Quirks preserved: a
// whitespace-only prompt is refused before any
// clamp; an unconvertible side falls back to
// 1024 then clamps; the output directory is
// created before the unknown-engine check; auto
// falls back to procedural on any pollinations
// failure and marks fallback_from with the note
// capped at 300 chars; a pollinations body
// under 1024 bytes is refused as an error page.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the media surface is
// owner-global at this seam); a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MediaImageCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "MediaImageCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new MediaImageCoreError(reason, message, params);
}

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function asBool(value: unknown): boolean {
  return value === true;
}

function errName(value: unknown): string | null {
  return typeof value === "string" && value ? value : null;
}

const MIN_SIDE = 256;
const MAX_SIDE = 1024;

function clampSide(fact: Record<string, unknown>): number {
  const side = asBool(fact.caught)
    ? MAX_SIDE
    : typeof fact.value === "number" && Number.isFinite(fact.value)
      ? Math.trunc(fact.value)
      : MAX_SIDE;
  return Math.max(MIN_SIDE, Math.min(MAX_SIDE, side));
}

function generateGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.prompt_error)) {
    return { action: "raise", source: "prompt" };
  }
  if (asBool(params.prompt_empty)) return { action: "raise_prompt" };
  const width = asObj(params.width);
  if (errName(width.error)) return { action: "raise", source: "width" };
  const height = asObj(params.height);
  if (errName(height.error)) return { action: "raise", source: "height" };
  return {
    action: "clamp",
    width: clampSide(width),
    height: clampSide(height),
  };
}

function engineGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.engine_error)) {
    return { action: "raise", source: "engine" };
  }
  switch (params.engine_token) {
    case "procedural":
      return { action: "procedural", suffix: "png" };
    case "pollinations":
      return { action: "pollinations", suffix: "jpg" };
    case "auto":
      return { action: "auto", suffix: "jpg" };
    default:
      return { action: "raise_unknown" };
  }
}

function autoOutcomeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (!asBool(params.pollinations_error)) return { action: "return" };
  return {
    action: "fallback",
    fallback_from: "pollinations",
    note_max: 300,
  };
}

function pollinationsPlanOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.seed_error)) {
    return { action: "raise", source: "seed" };
  }
  const include = asBool(params.seed_present);
  return {
    action: "request",
    include_seed: include,
    seed: include ? (params.seed_value ?? null) : null,
    nologo: "true",
    model: "flux",
  };
}

function pollinationsResponseOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (asBool(params.request_error)) return { action: "raise_request" };
  if (errName(params.ct_error)) return { action: "raise", source: "ct" };
  if (!asBool(params.ct_image)) return { action: "raise_content_type" };
  if (errName(params.size_error)) return { action: "raise", source: "size" };
  const size = typeof params.size === "number" ? params.size : 0;
  if (size < 1024) return { action: "raise_size" };
  if (asBool(params.image_error)) return { action: "raise_image" };
  return {
    action: "accept",
    format_source: asBool(params.format_truthy) ? "image" : "jpeg",
  };
}

function palettePlanOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (errName(params.lower_error)) {
    return { action: "raise", source: "lower" };
  }
  const matches = asArr(params.matches);
  for (let i = 0; i < 6; i += 1) {
    if (matches[i] === true) {
      return { action: "keyword", palette_index: i };
    }
  }
  return { action: "rng", rng_bound: 7 };
}

function nightOp(params: Record<string, unknown>): Record<string, unknown> {
  if (errName(params.lower_error)) {
    return { action: "raise", source: "lower" };
  }
  return {
    night: asBool(params.contains_night) ||
      asBool(params.contains_ye) ||
      asBool(params.contains_xing),
  };
}

function providersOp(): Record<string, unknown> {
  return {
    rows: [
      {
        name: "pollinations", kind: "image", free: true,
        needs_key: false, status: "available", note_token: "pollinations",
      },
      {
        name: "procedural", kind: "image", free: true,
        needs_key: false, status: "available", note_token: "procedural",
      },
      {
        name: "kenburns", kind: "video", free: true,
        needs_key: false, status: "available", note_token: "kenburns",
      },
    ],
  };
}

function outNameOp(params: Record<string, unknown>): Record<string, unknown> {
  if (errName(params.encode_error)) {
    return { action: "raise", source: "encode" };
  }
  return { action: "name", digest_chars: 8 };
}

export interface MediaImageRequest {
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

export function dispatchMediaImage(
  request: MediaImageRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.media_image_space_id);
  switch (request.method) {
    case "generate_gate":
      return generateGateOp(params);
    case "engine_gate":
      return engineGateOp(params);
    case "auto_outcome":
      return autoOutcomeOp(params);
    case "pollinations_plan":
      return pollinationsPlanOp(params);
    case "pollinations_response":
      return pollinationsResponseOp(params);
    case "palette_plan":
      return palettePlanOp(params);
    case "night":
      return nightOp(params);
    case "providers":
      return providersOp();
    case "out_name":
      return outNameOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown media-image method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MediaImageRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchMediaImage(request),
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
