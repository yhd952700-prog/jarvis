// TTS judgement core: the deterministic verdicts
// behind src/voice/tts.py -- sentence-boundary
// splitting (terminator set, double-ellipsis as
// one terminator, whitespace-only pieces dropped,
// tail piece), ONNX model-set first-complete
// selection, tts_status engine selection with
// voice-list fallback and install-hint selection,
// text check gates (empty, length cap, voice
// allow-list with first-12 message), speed range
// gate, engine dispatch, Kokoro version selection
// and misaki/engine failure wrapping, torch
// empty-chunks gate. The former Python judgement
// is deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python keeps
// Kokoro/misaki/numpy synthesis and all data,
// passing typed facts only (per-character class
// codes, probe booleans, counts, lengths); the
// spoken text, voice names from the model file
// and wav bytes never cross, they are refilled
// locally. A probe exception is re-raised locally
// from the source this core selects in the old
// evaluation order. Cold path (user-triggered
// speech synthesis); a core outage fails closed
// and no status, voice or audio is fabricated.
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
// preserved: "……" counts as one terminator and
// the second ellipsis is never a boundary; a
// trailing terminator still yields a tail
// candidate that is dropped when whitespace-only;
// the speed gate runs before status lookup; the
// length-cap message prints the live cap fact
// even when monkeypatched; the voice message
// lists only the first 12 allowed voices plus
// "……" when there are more; torch synthesis
// reports sample_rate 24000. Narrowing
// registered: non-standard operands (evil
// len/getitem/strip/comparison/membership/is_file
// probes) keep their Python probes locally in the
// old order and this core selects the error
// source / verdict for the extracted facts;
// probe side-effect interleaving for such
// operands may differ because facts are probed
// before the verdict call; standard numeric
// speed/cap facts cross as typed values and the
// comparisons here are exact; module-global
// monkeypatch surfaces (cap, hint, defaults,
// model sets) cross or refill as facts. A core
// outage inside an error handler masks the
// in-flight synthesis error and fails closed,
// never a fabricated verdict.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (synthesis gates are
// owner-global; no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class TtsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "TtsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new TtsCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const EMPTY_TEXT_MESSAGE = "要读的文字是空的。";
const UNAVAILABLE_MESSAGE = "语音合成还没装好，无法把文字读出来。";
const MISAKI_MESSAGE =
  "中文语音合成需要 misaki[zh]（中文发音组件）还没装好。";
const MISAKI_HINT_PREFIX =
  "先装 misaki[zh]（pip install \"misaki[zh]\"），再重试。原始错误：";
const ENGINE_FAIL_MESSAGE =
  "语音合成启动失败（可能是中文发音组件 espeak-ng 缺失）。";
const NO_AUDIO_MESSAGE = "Kokoro 没有合成出任何音频。";
const STATUS_NOTE =
  "离线本机合成，不送上云；中文发音需系统 espeak-ng" +
  "（GPL-3.0，用户自行安装，不随包分发）。";

// Sentence terminators: 。？！；….?!; and newline.
const SENTENCE_END = new Set([
  0x3002, 0xff1f, 0xff01, 0xff1b, 0x2026,
  0x2e, 0x3f, 0x21, 0x3b, 0x0a,
]);
const ELLIPSIS = 0x2026;

function raiseSource(source: unknown): Verdict {
  return { action: "raise", source: String(source) };
}

function splitOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  const codes = Array.isArray(params.codes) ? params.codes : [];
  const spaces = Array.isArray(params.spaces) ? params.spaces : [];
  const n = codes.length;
  const candidates: [number, number, boolean][] = [];
  const push = (start: number, end: number) => {
    let keep = false;
    for (let i = start; i < end; i += 1) {
      if (spaces[i] !== true) {
        keep = true;
        break;
      }
    }
    candidates.push([start, end, keep]);
  };
  let start = 0;
  let index = 0;
  while (index < n) {
    if (codes[index] === ELLIPSIS && codes[index + 1] === ELLIPSIS) {
      const end = index + 2;
      push(start, end);
      start = end;
      index = end;
      continue;
    }
    if (SENTENCE_END.has(Number(codes[index]))) {
      push(start, index + 1);
      start = index + 1;
    }
    index += 1;
  }
  push(start, n);
  return { action: "split", candidates };
}

function detectOp(params: Record<string, unknown>): Verdict {
  const facts = Array.isArray(params.facts) ? params.facts : [];
  const errorAt = typeof params.error_at === "number"
    ? params.error_at
    : -1;
  for (let i = 0; i < facts.length; i += 1) {
    if (errorAt === i) return raiseSource(params.error_source);
    const fact = asObj(facts[i]);
    if (fact.model === true && fact.voices === true) {
      return { action: "select", index: i };
    }
  }
  if (errorAt >= facts.length && params.error_source) {
    return raiseSource(params.error_source);
  }
  if (errorAt === 0 && facts.length === 0 && params.error_source) {
    return raiseSource(params.error_source);
  }
  return { action: "none" };
}

function statusOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  const detected = params.detected === true;
  if (params.onnx_installed === true && detected) {
    return {
      action: "status",
      engine: "kokoro-onnx",
      available: true,
      voice_source: "detected",
      voices_source: params.voices_present === true
        ? "file"
        : "detected_default",
      model_files_present: true,
      hint_source: "empty",
      note: STATUS_NOTE,
    };
  }
  if (params.torch_installed === true) {
    return {
      action: "status",
      engine: "kokoro",
      available: true,
      voice_source: "v10",
      voices_source: "v10",
      model_files_present: detected,
      hint_source: "empty",
      note: STATUS_NOTE,
    };
  }
  return {
    action: "status",
    engine: null,
    available: false,
    voice_source: "default",
    voices_source: "empty",
    model_files_present: detected,
    hint_source: "hint",
    note: STATUS_NOTE,
  };
}

function checkTextOp(params: Record<string, unknown>): Verdict {
  if (params.clean_error) return raiseSource(params.clean_error);
  if (params.clean_empty === true) {
    return { action: "raise_empty", message: EMPTY_TEXT_MESSAGE };
  }
  if (params.max_error) return raiseSource(params.max_error);
  const over = typeof params.local_over === "boolean"
    ? params.local_over
    : Number(params.clean_len ?? 0) > Number(params.max ?? 0);
  if (over) {
    if (params.max_format_error) {
      return raiseSource(params.max_format_error);
    }
    if (params.len_format_error) {
      return raiseSource(params.len_format_error);
    }
    return {
      action: "raise_too_long",
      prefix: "一次最多读 ",
      middle: " 字（当前 ",
      suffix: " 字），请分段。",
      max_text: String(params.max_text ?? ""),
      len_text: String(params.len_text ?? params.clean_len ?? ""),
    };
  }
  if (params.allowed_error) return raiseSource(params.allowed_error);
  if (params.allowed_truthy === true) {
    if (params.voice_in_error) {
      return raiseSource(params.voice_in_error);
    }
    if (params.voice_in === false) {
      if (params.voice_format_error) {
        return raiseSource(params.voice_format_error);
      }
      if (params.join_error) return raiseSource(params.join_error);
      if (params.count_error) return raiseSource(params.count_error);
      return {
        action: "raise_voice",
        prefix: "没有这个中文声音：",
        middle: "；可选 ",
        suffix: Number(params.allowed_count ?? 0) > 12 ? "……" : "",
      };
    }
  }
  return { action: "ok" };
}

function speedOp(params: Record<string, unknown>): Verdict {
  if (params.compare_error) return raiseSource(params.compare_error);
  let inRange: boolean;
  if (typeof params.local_in_range === "boolean") {
    inRange = params.local_in_range;
  } else {
    const value = Number(params.speed_value);
    inRange = 0.5 <= value && value <= 2.0;
  }
  if (!inRange) {
    if (params.format_error) return raiseSource(params.format_error);
    return {
      action: "raise_speed",
      prefix: "语速只能是 0.5–2.0 倍，收到 ",
      suffix: "。",
    };
  }
  return { action: "ok" };
}

function dispatchOp(params: Record<string, unknown>): Verdict {
  if (params.engine_error) return raiseSource(params.engine_error);
  if (params.is_onnx === true) {
    if (params.voices_error) return raiseSource(params.voices_error);
    return { action: "onnx" };
  }
  if (params.is_torch === true) return { action: "torch" };
  return { action: "raise_unavailable", message: UNAVAILABLE_MESSAGE };
}

function wrapOp(params: Record<string, unknown>): Verdict {
  switch (params.phase) {
    case "voices_file":
      return params.error === true
        ? { action: "empty" }
        : { action: "voices" };
    case "onnx_detect":
      return params.detected === true
        ? { action: "ok" }
        : { action: "raise_unavailable", message: UNAVAILABLE_MESSAGE };
    case "onnx_version": {
      if (params.error_source) return raiseSource(params.error_source);
      const is11 = typeof params.local_contains === "boolean"
        ? params.local_contains
        : String(params.model_name ?? "").includes("v1.1-zh");
      return { action: "version", version: is11 ? "1.1" : "1.0" };
    }
    case "misaki_error":
      if (params.format_error) return raiseSource(params.format_error);
      return {
        action: "raise_misaki",
        message: MISAKI_MESSAGE,
        hint_prefix: MISAKI_HINT_PREFIX,
      };
    case "engine_error":
      if (params.hint_format_error) {
        return raiseSource(params.hint_format_error);
      }
      if (params.format_error) return raiseSource(params.format_error);
      return {
        action: "raise_engine_fail",
        message: ENGINE_FAIL_MESSAGE,
        hint_middle: " 原始错误：",
      };
    case "torch_finish":
      if (params.error_source) return raiseSource(params.error_source);
      return params.chunks_empty === true
        ? { action: "raise_no_audio", message: NO_AUDIO_MESSAGE }
        : { action: "ok", sample_rate: 24000, engine: "kokoro" };
    default:
      return fail(
        "bad_phase",
        `unknown tts phase: ${String(params.phase)}`,
      );
  }
}

export interface TtsRequest {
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

export function dispatchTts(
  request: TtsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.tts_space_id);
  switch (request.method) {
    case "tts":
      switch (params.phase) {
        case "split":
          return splitOp(params);
        case "detect":
          return detectOp(params);
        case "status":
          return statusOp(params);
        case "check_text":
          return checkTextOp(params);
        case "speed":
          return speedOp(params);
        case "dispatch":
          return dispatchOp(params);
        default:
          return wrapOp(params);
      }
    default:
      return fail(
        "unknown_method",
        `unknown tts method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as TtsRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchTts(request) }),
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
