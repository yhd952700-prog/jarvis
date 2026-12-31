// STT judgement core: the deterministic verdicts
// behind src/voice/stt.py -- model-name and
// language fallback, audio suffix / empty / size
// gates with their messages, stt_status engine
// selection with install-hint and note selection,
// transcribe engine dispatch and unavailable
// refusal, timestamped-segments faster-whisper
// gate, model-load failure classification,
// segment collection filtering and time clamping,
// PyAV TypeError wav-fallback judgement, and the
// whisper.cpp model gate / return-code / text
// selection. The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// keeps faster-whisper / whisper.cpp recognition
// and all data, passing typed facts only (probe
// booleans, counts, lengths, keyword-presence
// flags); audio bytes, transcript text, file
// names, model names and paths never cross, they
// are refilled locally. A probe exception is
// re-raised locally from the source this core
// selects in the old evaluation order. Cold path
// (user-triggered transcription); a core outage
// fails closed and no status or transcript is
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
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own
// judgement, moved here verbatim. Quirks
// preserved: an empty suffix defaults to ".webm"
// and is accepted; the size message always prints
// the fixed 25MB cap text even when the cap fact
// is monkeypatched, while the MB figure is the
// live length floor-divided by 1MiB; the status
// note is chosen by model_ready alone, not by
// engine; the model-load classification checks
// rate-limit keywords before offline keywords;
// segment end clamps up to the clamped start and
// a falsy end falls back to that start; a
// non-finite segment time clamps exactly like
// Python max(). Narrowing registered:
// non-standard operands (evil truthiness / strip
// / membership / len / comparison / getattr /
// float probes) keep their Python probes locally
// in the old order and this core selects the
// error source / verdict for the extracted
// facts; probe side-effect interleaving for such
// operands may differ because facts are probed
// before the verdict call; standard numeric cap
// facts cross as typed values and the comparison
// here is exact; module-global monkeypatch
// surfaces (cap, suffix set, hints, defaults)
// cross or refill as facts. A core outage inside
// an error handler masks the in-flight error and
// fails closed, never a fabricated verdict.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (recognition gates are
// owner-global; no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SttCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SttCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SttCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const EMPTY_AUDIO_MESSAGE = "录音是空的，请重新录一段再发。";
const UNAVAILABLE_MESSAGE =
  "语音识别还没装好，无法把录音转成文字。";
const SEGMENTS_UNAVAILABLE_MESSAGE =
  "带时间戳的字幕段需要 faster-whisper 引擎，当前没装好。";
const CPP_MODEL_MESSAGE = "找到 whisper.cpp，但没找到模型文件。";
const CPP_MODEL_HINT =
  "把 JARVIS_WHISPER_CPP_MODEL 指向 whisper.cpp 的 .bin 模型文件" +
  "（例如 ggml-small.bin，约 466MB）。";
const WAV_FALLBACK_MESSAGE =
  "录音解码失败：本机 PyAV 版本与 faster-whisper 不兼容，" +
  "且这段录音不是 wav（只有 wav 能绕开 PyAV 解码）。请把" +
  " PyAV 换到 18.1.x，或先把录音转成 wav 再发。";
const NOTE_READY =
  "离线本机识别，录音不送上云；模型已在本地。";
const NOTE_NOT_READY =
  "离线本机识别，录音不送上云；模型还没下载，首次使用需联网下载一次。";
const LOAD_HINT =
  "也可以先换更小的模型试试：设置环境变量 JARVIS_STT_MODEL=tiny" +
  "（约 75MB）后重启。";

function raiseSource(source: unknown): Verdict {
  return { action: "raise", source: String(source) };
}

function normalizeOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return params.stripped_truthy === true
    ? { action: "use_stripped" }
    : { action: "use_default" };
}

function checkAudioOp(params: Record<string, unknown>): Verdict {
  if (params.suffix_error) return raiseSource(params.suffix_error);
  if (params.suffix_present === true) {
    if (params.membership_error) {
      return raiseSource(params.membership_error);
    }
    if (params.suffix_allowed === false) {
      if (params.format_error) {
        return raiseSource(params.format_error);
      }
      return {
        action: "raise_suffix",
        prefix: "不支持的录音格式：",
        middle: "；支持 ",
      };
    }
  }
  if (params.len_error) return raiseSource(params.len_error);
  const lenA = Number(params.len_a ?? 0);
  if (lenA === 0) {
    return { action: "raise_empty", message: EMPTY_AUDIO_MESSAGE };
  }
  if (params.len_b_error) return raiseSource(params.len_b_error);
  if (params.compare_error) return raiseSource(params.compare_error);
  const over = typeof params.local_over === "boolean"
    ? params.local_over
    : Number(params.len_b ?? lenA) > Number(params.max ?? 0);
  if (over) {
    if (params.len_c_error) return raiseSource(params.len_c_error);
    const lenC = Number(params.len_c ?? params.len_b ?? lenA);
    return {
      action: "raise_too_big",
      prefix: "录音太大（",
      mb: Math.floor(lenC / (1024 * 1024)),
      suffix_text: "MB），单条上限 25MB，请分段发。",
    };
  }
  return params.suffix_present === true
    ? { action: "ok", suffix_source: "suffix" }
    : { action: "ok", suffix_source: "default", suffix: ".webm" };
}

function statusOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  let engine: string | null = null;
  if (params.faster === true) engine = "faster-whisper";
  else if (params.cpp_present === true) engine = "whisper.cpp";
  return {
    action: "status",
    available: engine !== null,
    engine,
    model_source: params.model_stripped_truthy === true
      ? "use_stripped"
      : "use_default",
    model_ready: params.model_ready === true,
    hint_source: engine ? "empty" : "faster_hint",
    note: params.model_ready === true ? NOTE_READY : NOTE_NOT_READY,
  };
}

function dispatchOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.faster === true) return { action: "faster" };
  if (params.cpp_present === true) return { action: "cpp" };
  return {
    action: "raise_unavailable",
    message: UNAVAILABLE_MESSAGE,
    hint_source: "cpp_hint",
  };
}

function segmentsGateOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.faster === true) return { action: "ok" };
  return {
    action: "raise_unavailable",
    message: SEGMENTS_UNAVAILABLE_MESSAGE,
    hint_source: "faster_hint",
  };
}

const RATE_KEYS = ["k429", "rate_limit", "too_many_requests"];
const OFFLINE_KEYS = [
  "localentrynotfound",
  "connection",
  "timeout",
  "timed_out",
  "network",
  "name_resolution",
  "offline",
];

function modelLoadErrorOp(
  params: Record<string, unknown>,
): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  const keys = asObj(params.keys);
  if (RATE_KEYS.some((key) => keys[key] === true)) {
    return {
      action: "load_error",
      category: "rate_limit",
      prefix: "语音识别模型（",
      suffix_text:
        "）还没下载好：下载服务正在限流，" +
        "请过几分钟再试一次；下好之后就完全离线可用了。",
      hint: LOAD_HINT,
    };
  }
  if (OFFLINE_KEYS.some((key) => keys[key] === true)) {
    return {
      action: "load_error",
      category: "offline",
      prefix: "语音识别模型（",
      suffix_text:
        "）还没下载好：首次使用需要联网" +
        "下载一次，现在连不上下载服务。请检查网络后重试；" +
        "下好之后就完全离线可用了。",
      hint: LOAD_HINT,
    };
  }
  return {
    action: "load_error",
    category: "generic",
    prefix: "语音识别模型（",
    suffix_text:
      "）加载失败，可能是模型文件不完整。" +
      "请重试一次；仍失败可删掉模型目录后重新下载，或换更小的模型。",
    hint: LOAD_HINT,
  };
}

function decodeNum(value: unknown): number {
  if (value === "inf") return Infinity;
  if (value === "-inf") return -Infinity;
  if (value === "nan") return NaN;
  return Number(value ?? 0);
}

function encodeNum(value: number): number | string {
  if (value === Infinity) return "inf";
  if (value === -Infinity) return "-inf";
  if (Number.isNaN(value)) return "nan";
  return value;
}

function collectOp(params: Record<string, unknown>): Verdict {
  const facts = Array.isArray(params.facts) ? params.facts : [];
  const errorAt = typeof params.error_at === "number"
    ? params.error_at
    : -1;
  const kept: Record<string, unknown>[] = [];
  for (let i = 0; i < facts.length; i += 1) {
    if (errorAt === i) return raiseSource(params.error_source);
    const fact = asObj(facts[i]);
    if (fact.keep !== true) continue;
    const rawStart = decodeNum(fact.start);
    // Python max(0.0, x): x only when x > 0.0 (NaN loses).
    const start = rawStart > 0 ? rawStart : 0;
    const rawEnd = fact.end === null || fact.end === undefined
      ? start
      : decodeNum(fact.end);
    // Python max(start, y): y only when y > start (NaN loses).
    const end = rawEnd > start ? rawEnd : start;
    kept.push({
      index: i,
      start: encodeNum(start),
      end: encodeNum(end),
    });
  }
  if (errorAt >= facts.length && params.error_source) {
    return raiseSource(params.error_source);
  }
  return { action: "collect", kept };
}

function wrapOp(params: Record<string, unknown>): Verdict {
  switch (params.phase) {
    case "type_error_fallback":
      if (params.error_source) {
        return raiseSource(params.error_source);
      }
      if (params.has_metadata_errors !== true) {
        return { action: "reraise" };
      }
      if (params.suffix_is_wav !== true) {
        return {
          action: "raise_runtime",
          message: WAV_FALLBACK_MESSAGE,
        };
      }
      return { action: "wav_fallback" };
    case "result_language":
      if (params.error_source) {
        return raiseSource(params.error_source);
      }
      return {
        action: "result",
        language_source: params.info_language_truthy === true
          ? "info"
          : "requested",
        engine: "faster-whisper",
      };
    case "whisper_gate":
      if (params.error_source) {
        return raiseSource(params.error_source);
      }
      if (
        params.path_present !== true ||
        params.is_file !== true
      ) {
        return {
          action: "raise_unavailable",
          message: CPP_MODEL_MESSAGE,
          hint: CPP_MODEL_HINT,
        };
      }
      return { action: "ok" };
    case "whisper_result":
      if (params.error_source) {
        return raiseSource(params.error_source);
      }
      if (Number(params.returncode ?? 0) !== 0) {
        return {
          action: "raise_runtime",
          prefix: "whisper.cpp 转写失败：",
        };
      }
      return {
        action: "result",
        text_source: params.txt_present === true ? "file" : "empty",
        engine: "whisper.cpp",
      };
    default:
      return fail(
        "bad_phase",
        `unknown stt phase: ${String(params.phase)}`,
      );
  }
}

export interface SttRequest {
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

export function dispatchStt(
  request: SttRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.stt_space_id);
  switch (request.method) {
    case "stt":
      switch (params.phase) {
        case "normalize":
          return normalizeOp(params);
        case "check_audio":
          return checkAudioOp(params);
        case "status":
          return statusOp(params);
        case "dispatch":
          return dispatchOp(params);
        case "segments_gate":
          return segmentsGateOp(params);
        case "model_load_error":
          return modelLoadErrorOp(params);
        case "collect":
          return collectOp(params);
        default:
          return wrapOp(params);
      }
    default:
      return fail(
        "unknown_method",
        `unknown stt method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SttRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchStt(request) }),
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
