// Image batch judgement core: the deterministic
// verdicts behind src/ai/image_batch.py --
// space/format/batch/bound gates, per-item pixel
// cap, thumbnail and JPEG mode-conversion plan,
// quality clamp, error keep-length and ok/failed
// counting. The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python keeps
// the probes staged in the old order and extracts
// typed facts only: truthiness/equality booleans,
// counts, dimension/bound/quality decimal text and
// a public format index. Image bytes, file names,
// Space text (beyond the envelope), target-format
// text and exception text never cross IPC and are
// refilled locally. A core outage fails closed: no
// verdict is fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Pillow decode/encode, str/int conversion probes
// and exception formatting stay Python; only their
// typed facts enter IPC. Quirks preserved: gate
// order space -> format -> batch -> bounds, JPG
// aliases JPEG, a falsy bound side falls back to
// the image dimension, quality clamps to 1..100
// only for JPEG/WEBP, per-item failure never sinks
// the batch, error text keeps 200 chars.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: calls are Space-scoped under the caller
// true Space envelope; a blank Space claim travels
// under global_legacy for the legacy refusal; a
// payload claiming a Space must claim the envelope
// Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ImageBatchCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ImageBatchCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ImageBatchCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

// Public format table (indices cross IPC, never
// caller text): 0 PNG, 1 JPEG, 2 WEBP, 3 GIF,
// 4 BMP.
const FORMAT_COUNT = 5;
const JPEG_INDEX = 1;
const WEBP_INDEX = 2;
const MAX_BATCH = 100;
const MAX_PIXELS = 40_000_000n;
const ERROR_KEEP = 200;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `image batch fact ${key} is not boolean`);
  }
  return value;
}

function nullableBoolFact(
  fact: Record<string, unknown>, key: string,
): boolean | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `image batch fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `image batch fact ${key} is not an integer`);
  }
  return value;
}

function decimalFact(
  fact: Record<string, unknown>, key: string,
): bigint {
  const value = fact[key];
  if (typeof value !== "string" || !/^-?\d+$/.test(value)) {
    return fail(
      "bad_facts", `image batch fact ${key} is not decimal text`);
  }
  return BigInt(value);
}

// Gates in legacy order; later facts may be null
// when staging stopped at an earlier refusal, and
// are only required once their gate is reached.
function preflightPhase(
  params: Record<string, unknown>,
): Verdict {
  if (boolFact(params, "space_blank")) {
    return { action: "refuse_space" };
  }
  const isJpg = boolFact(params, "format_is_jpg");
  const formatIndex = intFact(params, "format_index");
  if (!isJpg && (formatIndex < 0 || formatIndex >= FORMAT_COUNT)) {
    return { action: "refuse_format" };
  }
  const count = intFact(params, "batch_count");
  if (count > MAX_BATCH) return { action: "refuse_batch" };
  if (boolFact(params, "width_present")) {
    const leZero = nullableBoolFact(params, "width_le_zero");
    if (leZero === null) {
      return fail(
        "bad_facts", "image batch width_le_zero fact missing");
    }
    if (leZero) return { action: "refuse_bound" };
  }
  const heightPresent = nullableBoolFact(params, "height_present");
  if (heightPresent === null) {
    return fail(
      "bad_facts", "image batch height_present fact missing");
  }
  if (heightPresent) {
    const leZero = nullableBoolFact(params, "height_le_zero");
    if (leZero === null) {
      return fail(
        "bad_facts", "image batch height_le_zero fact missing");
    }
    if (leZero) return { action: "refuse_bound" };
  }
  const finalIndex = isJpg ? JPEG_INDEX : formatIndex;
  return {
    action: "preflight_ok",
    format_index: finalIndex,
    quality_applies: finalIndex === JPEG_INDEX
      || finalIndex === WEBP_INDEX,
  };
}

// Per-item plan: pixel cap first; thumbnail pair
// and JPEG conversion only when the item survives.
function itemPhase(params: Record<string, unknown>): Verdict {
  const width = decimalFact(params, "width_text");
  const height = decimalFact(params, "height_text");
  if (width * height > MAX_PIXELS) {
    return { action: "refuse_pixels" };
  }
  const formatIndex = intFact(params, "format_index");
  const anyBound = boolFact(params, "any_bound");
  let thumbnail: [string, string] | null = null;
  if (anyBound) {
    thumbnail = [
      decimalFact(params, "thumb_width_text").toString(),
      decimalFact(params, "thumb_height_text").toString(),
    ];
  }
  const convert = formatIndex === JPEG_INDEX
    && !boolFact(params, "mode_is_rgb")
    && !boolFact(params, "mode_is_l");
  return { action: "item_ok", thumbnail, convert };
}

function qualityPhase(params: Record<string, unknown>): Verdict {
  const quality = decimalFact(params, "quality_text");
  const clamped = quality < 1n ? 1n : quality > 100n ? 100n : quality;
  return { action: "quality", quality: Number(clamped) };
}

// Final counting + error keep-length lengths; the
// error text itself never crosses IPC.
function finalPhase(params: Record<string, unknown>): Verdict {
  const rows = params.rows;
  if (!Array.isArray(rows)) {
    return fail("bad_facts", "image batch rows is not a list");
  }
  let ok = 0;
  const errorKeep: number[] = [];
  for (const raw of rows) {
    const row = asObj(raw);
    if (boolFact(row, "ok")) {
      ok += 1;
      errorKeep.push(0);
    } else {
      const length = intFact(row, "error_length");
      errorKeep.push(Math.min(Math.max(length, 0), ERROR_KEEP));
    }
  }
  return {
    action: "final",
    ok,
    failed: rows.length - ok,
    error_keep: errorKeep,
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "image_batch") {
    return fail(
      "unknown_method",
      `unknown image batch method: ${method}`);
  }
  switch (params.phase) {
    case "preflight":
      return preflightPhase(params);
    case "item":
      return itemPhase(params);
    case "quality":
      return qualityPhase(params);
    case "final":
      return finalPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown image batch phase: ${String(params.phase)}`,
      );
  }
}

export interface ImageBatchRequest {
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

export function dispatchImageBatch(
  request: ImageBatchRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.image_batch_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ImageBatchRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchImageBatch(request),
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
