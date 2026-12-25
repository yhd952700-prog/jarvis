// Image format judgement core: the
// deterministic verdicts behind probe_image in
// src/common/image_format.py (read by avatar
// upload, desktop-control frames, upload MIME
// detection, knowledge image sizing, OCR and
// barcode decode) -- allowed-formats
// unknown-name refusal, bytes-like/empty data
// refusal, Pillow structure/verify failure
// fail-closed, format/dimension gates, allowed
// membership gate, and media-type/extension/int
// picks. The former Python judgement in
// src/common/image_format.py is deleted; this
// core is the ONE authority. It stores nothing
// and reads nothing -- Python probes only
// (allowed-name normalisation,
// isinstance/truthiness/bytes conversion,
// Pillow open/size/verify, dict get and int
// coercion) and extracts typed facts. Image
// bytes, format names and exception text never
// cross IPC; the Python adapter refills the
// exact old values locally per this verdict.
// A core outage fails closed: no verdict is
// fabricated, and a bad image still returns
// None rather than a guessed format.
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
// Python probe execution stays Python (Pillow
// real structure parsing -- mature library, no
// second image parser here); only typed facts
// enter IPC. Quirks preserved: unknown allowed
// names raise before the data is even looked
// at, a forged magic header still fails the
// Pillow probe, verify failure discards an
// otherwise readable format/size, an empty
// allowed set refuses every real image, and a
// format outside the closed media table keeps
// null media type/extension. Unknown methods
// and malformed facts are refused, never faked.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: image format probing is not bound to
// a Space, so calls travel under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ImageFormatCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ImageFormatCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ImageFormatCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function badFacts(fact: string): never {
  return fail(
    "bad_facts", `image format fact ${fact} is not valid`);
}

// A staged probe fact: boolean when the old code
// reached that probe, null when it short-circuited
// before it. Anything else is malformed.
function stagedBool(
  params: Record<string, unknown>,
  name: string,
): boolean | null {
  const value = params[name];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") return badFacts(name);
  return value;
}

function reqBool(
  params: Record<string, unknown>,
  name: string,
): boolean {
  const value = stagedBool(params, name);
  if (value === null) return badFacts(name);
  return value;
}

function judgeAllowed(
  params: Record<string, unknown>,
): Verdict {
  const present = reqBool(params, "allowed_present");
  const outcome = params.allowed_outcome;
  if (outcome !== "not_present" && outcome !== "error"
      && outcome !== "value") {
    return badFacts("allowed_outcome");
  }
  const unknownTruthy = stagedBool(params, "unknown_truthy");
  if (!present) {
    if (outcome !== "not_present" || unknownTruthy !== null) {
      return badFacts("allowed_outcome");
    }
    return { pick: "proceed" };
  }
  if (outcome === "not_present") {
    return badFacts("allowed_outcome");
  }
  if (outcome === "error") {
    if (unknownTruthy !== null) return badFacts("unknown_truthy");
    return { pick: "raise_probe" };
  }
  if (unknownTruthy === null) return badFacts("unknown_truthy");
  return { pick: unknownTruthy ? "raise_unknown" : "proceed" };
}

function judgeData(
  params: Record<string, unknown>,
): Verdict {
  const byteslike = reqBool(params, "data_byteslike");
  const truthy = stagedBool(params, "data_truthy");
  const outcome = params.raw_outcome;
  if (outcome !== "not_converted" && outcome !== "error"
      && outcome !== "value") {
    return badFacts("raw_outcome");
  }
  if (!byteslike) {
    if (truthy !== null || outcome !== "not_converted") {
      return badFacts("data_truthy");
    }
    return { pick: "return_none" };
  }
  if (truthy === null) {
    // Truthiness probe itself raised.
    if (outcome !== "error") return badFacts("data_truthy");
    return { pick: "raise_probe" };
  }
  if (!truthy) {
    if (outcome !== "not_converted") return badFacts("raw_outcome");
    return { pick: "return_none" };
  }
  if (outcome === "not_converted") return badFacts("raw_outcome");
  return { pick: outcome === "error" ? "raise_probe" : "proceed" };
}

function judgeProbe(
  params: Record<string, unknown>,
): Verdict {
  const outcome = params.probe_outcome;
  if (outcome !== "error" && outcome !== "value"
      && outcome !== "post_error") {
    return badFacts("probe_outcome");
  }
  const fmtTruthy = stagedBool(params, "fmt_truthy");
  const widthNonpos = stagedBool(params, "width_nonpos");
  const heightNonpos = stagedBool(params, "height_nonpos");
  const allowedPresent = reqBool(params, "allowed_present");
  const member = stagedBool(params, "fmt_member");
  if (outcome === "error") {
    if (fmtTruthy !== null || widthNonpos !== null
        || heightNonpos !== null || member !== null) {
      return badFacts("fmt_truthy");
    }
    return { pick: "return_none" };
  }
  if (outcome === "post_error") {
    // A post-probe evil comparison/membership raised;
    // facts after the raising stage stay unprobed.
    const staged = fmtTruthy === null
      ? widthNonpos === null && heightNonpos === null
        && member === null
      : !fmtTruthy ? false
      : widthNonpos === null
        ? heightNonpos === null && member === null
        : widthNonpos ? false
        : heightNonpos === null ? member === null
        : heightNonpos ? false
        : allowedPresent && member === null;
    if (!staged) return badFacts("probe_outcome");
    return { pick: "raise_probe" };
  }
  if (fmtTruthy === null) return badFacts("fmt_truthy");
  if (!fmtTruthy) {
    if (widthNonpos !== null || heightNonpos !== null
        || member !== null) {
      return badFacts("width_nonpos");
    }
    return { pick: "return_none" };
  }
  if (widthNonpos === null) return badFacts("width_nonpos");
  if (widthNonpos) {
    if (heightNonpos !== null || member !== null) {
      return badFacts("height_nonpos");
    }
    return { pick: "return_none" };
  }
  if (heightNonpos === null) return badFacts("height_nonpos");
  if (heightNonpos) {
    if (member !== null) return badFacts("fmt_member");
    return { pick: "return_none" };
  }
  if (!allowedPresent) {
    if (member !== null) return badFacts("fmt_member");
    return { pick: "proceed" };
  }
  if (member === null) return badFacts("fmt_member");
  return { pick: member ? "proceed" : "return_none" };
}

function judgeBuild(
  params: Record<string, unknown>,
): Verdict {
  const outcome = params.build_outcome;
  if (outcome !== "error" && outcome !== "value") {
    return badFacts("build_outcome");
  }
  const mediaPresent = stagedBool(params, "media_present");
  const extensionPresent = stagedBool(params, "extension_present");
  if (outcome === "error") {
    if (mediaPresent !== null || extensionPresent !== null) {
      return badFacts("media_present");
    }
    return { pick: "raise_probe" };
  }
  if (mediaPresent === null) return badFacts("media_present");
  if (extensionPresent === null) {
    return badFacts("extension_present");
  }
  return {
    pick: "build",
    media: mediaPresent ? "value" : "none",
    extension: extensionPresent ? "value" : "none",
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method === "allowed") return judgeAllowed(params);
  if (method === "data") return judgeData(params);
  if (method === "probe") return judgeProbe(params);
  if (method === "build") return judgeBuild(params);
  return fail(
    "unknown_method",
    `unknown image format method: ${method}`);
}

export interface ImageFormatRequest {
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

export function dispatchImageFormat(
  request: ImageFormatRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.image_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ImageFormatRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true, result: dispatchImageFormat(request),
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
