// Voice translate judgement core: the deterministic
// verdicts behind src/voice/translate.py --
// cleaned-text empty gate and 5000-char cap, target
// empty gate, source "auto" fallback, provider
// resolution order (only when no provider argument),
// provider absent / mock-class gate, empty chat
// reply gate, model fallback, tier constant, and
// the segments resolve-provider-before-iterating
// gate. The former Python judgement is deleted;
// this core is the ONE authority. It stores nothing
// and reads nothing -- Python keeps the provider
// resolution (Model Hub credential reference), the
// provider.chat network probe, message assembly and
// TranscriptSegment data, passing typed facts only
// (cleaned length / emptiness booleans, provider
// presence and lowered class name, probe outcomes);
// the user text, translation, language words,
// agent id and model text never cross, they are
// refilled locally. A probe exception is re-raised
// locally from the source this core selects in the
// old evaluation order (the adapter executes the
// phase steps this core returns, one verdict per
// step, so later probes never run after an earlier
// rejection). Cold path (POST /voice/translate,
// user-triggered); a core outage fails closed and
// no translation verdict is fabricated.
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
// (carried over from the deleted Python judgement):
// the rules are JARVIS's own judgement, moved here
// verbatim. Quirks preserved: gates run in the old
// order (text, cap, target, source, provider,
// chat, model); a mock provider is any class whose
// lowered name contains "mock"; segments resolve
// the provider before iterating, even for an empty
// segment list, and a provider resolving to None
// is re-resolved per segment by translate_text;
// falsy source falls back to "auto" twice over
// (default then strip-empty). Narrowing registered:
// non-standard operands (evil __bool__/__str__/
// strip/chat/model probes) keep their Python probes
// locally and this core selects the error source /
// verdict for the extracted facts; the lowered
// provider class name crosses as a typed fact (a
// class name, never user text or a credential).
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (translation gates are
// owner-global; no Space data crosses); a payload
// claiming a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class VoiceTranslateCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "VoiceTranslateCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new VoiceTranslateCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const MAX_TRANSLATE_CHARS = 5000;

function translateOp(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  if (phase === "text") {
    if (params.error) return { action: "raise", source: "text" };
    if (params.cleaned_empty === true) {
      return { action: "raise_empty_text" };
    }
    if (Number(params.cleaned_len ?? 0) > MAX_TRANSLATE_CHARS) {
      return { action: "raise_too_long", max_chars: MAX_TRANSLATE_CHARS };
    }
    return { action: "probe_target" };
  }
  if (phase === "target") {
    if (params.error) return { action: "raise", source: "target" };
    if (params.target_empty === true) {
      return { action: "raise_empty_target" };
    }
    return { action: "probe_source" };
  }
  if (phase === "source") {
    if (params.error) return { action: "raise", source: "source" };
    const sourceFallback = params.source_empty === true;
    if (params.provider_arg_present !== true) {
      return { action: "resolve_provider", source_fallback: sourceFallback };
    }
    return { action: "probe_provider", source_fallback: sourceFallback };
  }
  if (phase === "provider") {
    if (params.resolve_error) return { action: "raise", source: "resolve" };
    if (params.provider_present !== true) {
      return { action: "raise_unavailable" };
    }
    if (params.class_error) return { action: "raise", source: "class_name" };
    if (String(params.class_name_lower ?? "").includes("mock")) {
      return { action: "raise_unavailable" };
    }
    return { action: "probe_chat" };
  }
  if (phase === "chat") {
    if (params.error) return { action: "raise", source: "chat" };
    if (params.translated_empty === true) {
      return { action: "raise_empty_translation" };
    }
    return { action: "probe_model" };
  }
  if (phase === "model") {
    if (params.error) return { action: "raise", source: "model" };
    return {
      action: "done",
      tier: "model-gateway",
      model_fallback: params.model_empty === true,
    };
  }
  return fail("bad_phase", `unknown translate phase: ${String(phase)}`);
}

function segmentsOp(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  if (phase === "start") {
    if (params.provider_arg_present !== true) {
      return { action: "resolve_provider" };
    }
    return { action: "iterate" };
  }
  if (phase === "resolved") {
    if (params.error) return { action: "raise", source: "resolve" };
    return { action: "iterate" };
  }
  return fail("bad_phase", `unknown segments phase: ${String(phase)}`);
}

export interface VoiceTranslateRequest {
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

export function dispatchVoiceTranslate(
  request: VoiceTranslateRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.voice_translate_space_id);
  switch (request.method) {
    case "translate":
      return translateOp(params);
    case "segments":
      return segmentsOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown voice translate method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as VoiceTranslateRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchVoiceTranslate(request),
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
