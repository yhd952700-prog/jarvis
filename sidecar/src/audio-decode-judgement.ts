// Audio decode judgement core: the deterministic
// verdicts behind src/voice/audio_decode.py --
// engine-missing refusal, empty-recording gate,
// container-open failure wrapping, no-audio-stream
// gate, decoded-sample hard cap, decode-failure
// ValueError passthrough vs wrapping, empty-samples
// gate, and single/concat chunk selection. The
// former Python judgement is deleted; this core is
// the ONE authority. It stores nothing and reads
// nothing -- Python keeps PyAV decoding,
// libswresample downmix/resampling, numpy assembly
// and all data, passing typed facts only (gate
// booleans, stream/chunk counts, exact sample
// totals); recording bytes and decoded samples
// never cross, they are refilled locally. A probe
// exception is re-raised locally from the source
// this core selects in the old evaluation order.
// Cold path (user-triggered voice recording
// decode); a core outage fails closed and no
// samples are fabricated.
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
// preserved: the engine gate runs before the
// empty-recording gate; the cap message still
// says 20 minutes even when the sample-limit fact
// is monkeypatched smaller; a ValueError raised
// mid-decode passes through unwrapped while any
// other decode failure is wrapped; zero total
// samples is refused even when zero-size chunks
// were appended. Narrowing registered:
// non-standard operands (evil truthiness / stream
// iteration / type probes) keep their Python
// probes locally and this core selects the error
// source / verdict for the extracted facts; a
// non-standard sample limit keeps its comparison
// probe locally (local_over fact) while this core
// still selects the verdict; standard totals and
// limits cross as exact int decimal strings and
// the cap comparison here is exact BigInt. A core
// outage inside the decode loop or an error
// handler masks the in-flight decode error and
// fails closed, never a fabricated verdict.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (decode gates are
// owner-global; no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class AudioDecodeCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "AudioDecodeCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new AudioDecodeCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const ENGINE_MESSAGE = "音频解码组件 PyAV 没装好，这段录音解不开。";
const ENGINE_HINT =
  "音频解码组件 PyAV 没装好：重装 Jarvis 随包依赖即可" +
  "（pip install \"av>=18.1,<19\"），装好后重新发这段录音。";
const EMPTY_MESSAGE = "录音是空的，请重新录一段再发。";
const OPEN_MESSAGE =
  "这段录音读不出来（格式不对或文件坏了），请重新录一段。";
const NO_STREAM_MESSAGE = "这段文件里没有声音轨道，请重新录一段。";
const TOO_LONG_MESSAGE = "这段录音太长（超过 20 分钟），请分段发。";
const WRAPPED_MESSAGE =
  "这段录音解不出来（格式不对或文件坏了），请重新录一段。";
const NO_SOUND_MESSAGE = "这段录音里没有声音，请重新录一段。";

function raiseSource(source: unknown): Verdict {
  return { action: "raise", source: String(source) };
}

function intFact(raw: unknown): bigint {
  const text = String(raw ?? "i:0");
  return BigInt(text.startsWith("i:") ? text.slice(2) : text);
}

function decodeOp(params: Record<string, unknown>): Verdict {
  switch (params.phase) {
    case "engine":
      return params.import_error === true
        ? {
          action: "raise_engine",
          message: ENGINE_MESSAGE,
          hint: ENGINE_HINT,
        }
        : { action: "ok" };
    case "empty":
      if (params.error_source) return raiseSource(params.error_source);
      return params.data_empty === true
        ? { action: "raise_empty", message: EMPTY_MESSAGE }
        : { action: "ok" };
    case "open":
      return params.error === true
        ? { action: "raise_open", message: OPEN_MESSAGE }
        : { action: "ok" };
    case "streams":
      if (params.error_source) return raiseSource(params.error_source);
      return Number(params.stream_count ?? 0) === 0
        ? { action: "raise_no_stream", message: NO_STREAM_MESSAGE }
        : { action: "ok" };
    case "chunk": {
      const over = typeof params.local_over === "boolean"
        ? params.local_over
        : intFact(params.total) > intFact(params.max);
      return over
        ? { action: "raise_too_long", message: TOO_LONG_MESSAGE }
        : { action: "append" };
    }
    case "decode_error":
      return params.is_value_error === true
        ? { action: "raise_original" }
        : { action: "raise_wrapped", message: WRAPPED_MESSAGE };
    case "finish":
      if (params.total_zero === true) {
        return { action: "raise_no_sound", message: NO_SOUND_MESSAGE };
      }
      return Number(params.chunk_count ?? 0) > 1
        ? { action: "concat" }
        : { action: "single" };
    default:
      return fail(
        "bad_phase",
        `unknown decode phase: ${String(params.phase)}`,
      );
  }
}

export interface AudioDecodeRequest {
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

export function dispatchAudioDecode(
  request: AudioDecodeRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.audio_decode_space_id);
  switch (request.method) {
    case "decode":
      return decodeOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown audio decode method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AudioDecodeRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchAudioDecode(request) }),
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
