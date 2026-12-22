// VAD judgement core: the deterministic verdicts
// behind src/voice/vad.py -- model-path env/default
// selection, vad_status three-tier selection with
// detail/engine strings, RMS-fallback speech
// threshold comparison, sherpa Silero config
// constants, sherpa feed/detected verdict, and
// create_speech_detector factory choice with
// construction-failure fallback. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python keeps the numpy RMS computation, the
// sherpa-onnx engine and all filesystem probes,
// passing typed facts only (probe booleans, the
// RMS value, the threshold fact); model paths and
// env values never cross, they are refilled
// locally. A probe exception is re-raised locally
// from the source this core selects in the old
// evaluation order. RMS speech verdicts run per
// audio chunk (0.1s chunks, ~10 verdicts/s through
// the resident sidecar); a core outage fails
// closed and no speech verdict is fabricated.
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
// judgement): the rules are JARVIS's own
// judgement, moved here verbatim. Quirks
// preserved: engine absence outranks model
// absence (model file is not even probed when
// the engine is missing); the RMS verdict is
// >= threshold, so exactly-at-threshold counts
// as speech; a sherpa construction failure of
// any Exception kind falls back to RMS while
// BaseException (KeyboardInterrupt etc.) still
// propagates; an empty chunk is never fed to
// the sherpa detector but its detected state
// is still read. Narrowing registered:
// non-standard operands (evil truthiness /
// strip / comparison / size probes) keep their
// Python probes locally in the old order and
// this core selects the error source / verdict
// for the extracted facts; probe side-effect
// interleaving for such operands may differ
// because facts are probed before the verdict
// call; module-global monkeypatch surfaces
// (SILENCE_RMS, MODEL_ENV, MODEL_FILENAME)
// cross or refill as facts. A core outage
// inside an error handler masks the in-flight
// error and fails closed, never a fabricated
// verdict.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (voice activity gates
// are owner-global; no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class VadCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "VadCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new VadCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const DETAIL_ENGINE_MISSING =
  "sherpa-onnx 引擎未安装，打断/说完判定回落能量（RMS）口径";
const DETAIL_MODEL_MISSING_PREFIX =
  "Silero VAD 模型未下载（放到 ";
const DETAIL_MODEL_MISSING_SUFFIX =
  " 后即启用真 VAD），当前回落能量（RMS）口径";
const DETAIL_AVAILABLE =
  "sherpa-onnx Silero VAD 可用（本机离线）";

function raiseSource(source: unknown): Verdict {
  return { action: "raise", source: String(source) };
}

function modelPathOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return params.stripped_truthy === true
    ? { action: "use_env" }
    : { action: "use_default" };
}

function statusOp(params: Record<string, unknown>): Verdict {
  if (params.model_path_error) {
    return raiseSource(params.model_path_error);
  }
  if (params.engine_error) return raiseSource(params.engine_error);
  if (params.engine_present !== true) {
    return {
      action: "status",
      tier: "engine_missing",
      available: false,
      engine: "rms_fallback",
      detail: DETAIL_ENGINE_MISSING,
    };
  }
  if (params.model_file_error) {
    return raiseSource(params.model_file_error);
  }
  if (params.model_is_file !== true) {
    return {
      action: "status",
      tier: "model_missing",
      available: false,
      engine: "rms_fallback",
      detail_prefix: DETAIL_MODEL_MISSING_PREFIX,
      detail_suffix: DETAIL_MODEL_MISSING_SUFFIX,
    };
  }
  return {
    action: "status",
    tier: "available",
    available: true,
    engine: "sherpa-onnx-silero",
    detail: DETAIL_AVAILABLE,
  };
}

function decodeNum(value: unknown): number {
  if (value === "inf") return Infinity;
  if (value === "-inf") return -Infinity;
  if (value === "nan") return NaN;
  return Number(value ?? 0);
}

function rmsSpeechOp(params: Record<string, unknown>): Verdict {
  if (params.rms_error) return raiseSource(params.rms_error);
  if (params.compare_error) return raiseSource(params.compare_error);
  const speech = typeof params.local_speech === "boolean"
    ? params.local_speech
    : decodeNum(params.rms_value) >= decodeNum(params.silence_rms);
  return { action: "speech", is_speech: speech };
}

function sileroConfigOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return {
    action: "config",
    threshold: 0.5,
    min_silence_duration: 0.1,
    min_speech_duration: 0.1,
    buffer_size_in_seconds: 30,
    name: "sherpa-onnx-silero",
    tier: "available",
  };
}

function sherpaSpeechOp(params: Record<string, unknown>): Verdict {
  if (params.size_error) return raiseSource(params.size_error);
  if (params.feed_error) return raiseSource(params.feed_error);
  if (params.detected_error) {
    return raiseSource(params.detected_error);
  }
  if (params.bool_error) return raiseSource(params.bool_error);
  return {
    action: "speech",
    fed: params.size_nonzero === true,
    is_speech: params.detected_truthy === true,
  };
}

function factoryOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return params.tier_available === true
    ? { action: "try_sherpa" }
    : { action: "use_rms" };
}

function factoryFallbackOp(
  params: Record<string, unknown>,
): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return { action: "use_rms" };
}

export interface VadRequest {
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

export function dispatchVad(
  request: VadRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.vad_space_id);
  switch (request.method) {
    case "vad":
      switch (params.phase) {
        case "model_path":
          return modelPathOp(params);
        case "status":
          return statusOp(params);
        case "rms_speech":
          return rmsSpeechOp(params);
        case "silero_config":
          return sileroConfigOp(params);
        case "sherpa_speech":
          return sherpaSpeechOp(params);
        case "factory":
          return factoryOp(params);
        case "factory_fallback":
          return factoryFallbackOp(params);
        default:
          return fail(
            "bad_phase",
            `unknown vad phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown vad method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as VadRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchVad(request) }),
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
