// Perception judgement core: the deterministic
// verdicts behind multimodal perception -- text
// entity (first hit keyword) and empty/understood
// state, OCR entity/state and mean line
// confidence, audio entity/state/confidence,
// video frame-text dedupe (first occurrence wins)
// with the first-seen timeline order and
// entity/state/confidence, multi-source combine
// part selection with understood/total counts and
// overall state, modality availability derivation
// with ready count, perceiver kind selection,
// stub verdict, and the video frame clamp. This
// core stores nothing and reads nothing -- Python
// keeps the engines (RapidOCR / faster-whisper /
// PyAV), the raw text, keywords, engine names and
// file names, and passes typed facts only: word
// counts, keyword hit counts, text presence, line
// confidence values, frame times with opaque
// text-group indices, state/modality equality
// probes and engine availability booleans. Raw
// content never crosses IPC.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths.
// See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/ai/perception.py): the rules are JARVIS's
// own judgement, moved here verbatim so perception
// judgement has ONE authority; the Python copy is
// deleted. Quirks preserved: a keyword hit count
// of zero never selects the entity even when the
// text is understood; OCR confidence is the plain
// mean of line confidences (0 with no lines) even
// when the text is empty; video dedupe keeps the
// FIRST frame time a text appeared at and the
// timeline sorts by that time with CPython's
// natural-run + binary-insertion order so NaN
// frame times land exactly where the deleted
// Python sort put them; combine counts understood
// observations even when their text is empty (they
// contribute no part); an engine-unavailable part
// is reported even though it is not understood;
// screen availability mirrors image (same OCR
// engine), video needs decoder AND OCR, text is
// always available; the video clamp error replays
// before any judgement. Sidecar unavailable fails
// closed in Python: no observation verdict is
// fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: perception judgement is owner-global and
// travels under the global_legacy envelope; a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PerceptionCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "PerceptionCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new PerceptionCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function asBool(value: unknown): boolean {
  return value === true;
}

function asInt(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value)
    ? Math.trunc(value)
    : 0;
}

// Numeric fact: finite value, NaN, or signed
// infinity, so Python float semantics survive
// JSON transport exactly.
function asNumber(value: unknown): number {
  const fact = asObj(value);
  if (fact.kind === "nan") return Number.NaN;
  if (fact.kind === "inf") return fact.sign === -1 ? -Infinity : Infinity;
  const num = typeof fact.value === "number" ? fact.value : 0;
  return num === 0 && fact.sign === -1 ? -0 : num;
}

function numberFact(value: number): Record<string, unknown> {
  if (Number.isNaN(value)) return { kind: "nan" };
  if (value === Infinity) return { kind: "inf", sign: 1 };
  if (value === -Infinity) return { kind: "inf", sign: -1 };
  if (Object.is(value, -0)) return { kind: "finite", value: 0, sign: -1 };
  return { kind: "finite", value };
}

function textPlan(params: Obj): Record<string, unknown> {
  const hits = asList(params.keyword_hits).map(asInt);
  let entityIndex = -1;
  for (let i = 0; i < hits.length; i++) {
    if (hits[i] > 0) {
      entityIndex = i;
      break;
    }
  }
  const empty = asInt(params.word_count) === 0;
  return {
    entity_index: entityIndex,
    state: empty ? "EMPTY" : "UNDERSTOOD",
    confidence: empty ? 0 : 1,
  };
}

function ocrPlan(params: Obj): Record<string, unknown> {
  const confidences = asList(params.confidences).map(asNumber);
  let confidence = 0;
  if (confidences.length > 0) {
    let total = 0;
    for (const value of confidences) total += value;
    confidence = total / confidences.length;
  }
  const hasText = asBool(params.has_text);
  return {
    entity_kind: hasText ? "text" : null,
    state: hasText ? "UNDERSTOOD" : "EMPTY",
    confidence: numberFact(confidence),
  };
}

function audioPlan(params: Obj): Record<string, unknown> {
  const hasText = asBool(params.has_text);
  return {
    entity_kind: hasText ? "speech" : null,
    state: hasText ? "UNDERSTOOD" : "EMPTY",
    confidence: hasText ? 1 : 0,
  };
}

interface TimelineRow {
  group: number;
  firstSeen: number;
}

// CPython sorted() order for a single float key,
// faithfully: natural-run detection plus binary
// insertion, so NaN frame times (neither less nor
// greater) land exactly where the deleted Python
// sort put them. Without NaN the order is total
// and native stable sort matches.
function sortTimeline(rows: TimelineRow[]): void {
  const hasNan = rows.some((row) => Number.isNaN(row.firstSeen));
  if (!hasNan) {
    rows.sort((a, b) =>
      a.firstSeen < b.firstSeen ? -1 : a.firstSeen > b.firstSeen ? 1 : 0,
    );
    return;
  }
  const n = rows.length;
  if (n < 2) return;
  const less = (a: TimelineRow, b: TimelineRow) => a.firstSeen < b.firstSeen;
  let run = 2;
  if (less(rows[1], rows[0])) {
    while (run < n && less(rows[run], rows[run - 1])) run++;
    rows.splice(0, run, ...rows.slice(0, run).reverse());
  } else {
    while (run < n && !less(rows[run], rows[run - 1])) run++;
  }
  for (let start = run; start < n; start++) {
    const pivot = rows[start];
    let lo = 0;
    let hi = start;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (less(pivot, rows[mid])) hi = mid;
      else lo = mid + 1;
    }
    rows.splice(start, 1);
    rows.splice(lo, 0, pivot);
  }
}

function videoPlan(params: Obj): Record<string, unknown> {
  const frames = asList(params.frames);
  const seen = new Map<number, number>();
  for (const rawFrame of frames) {
    const frame = asObj(rawFrame);
    const at = asNumber(frame.at);
    for (const rawGroup of asList(frame.groups)) {
      const group = asInt(rawGroup);
      if (!seen.has(group)) seen.set(group, at);
    }
  }
  const rows: TimelineRow[] = [...seen.entries()].map(
    ([group, firstSeen]) => ({ group, firstSeen }),
  );
  sortTimeline(rows);
  const hasTimeline = rows.length > 0;
  return {
    timeline: rows.map((row) => ({
      group: row.group,
      first_seen: numberFact(row.firstSeen),
    })),
    entity_kind: hasTimeline ? "video-text" : null,
    state: hasTimeline ? "UNDERSTOOD" : "EMPTY",
    confidence: hasTimeline ? 1 : 0,
    frame_count: frames.length,
  };
}

function combinePlan(params: Obj): Record<string, unknown> {
  const items = asList(params.items).map(asObj);
  const parts: string[] = [];
  let understood = 0;
  for (const item of items) {
    if (asBool(item.is_understood)) understood++;
    if (asBool(item.is_understood) && asBool(item.has_text)) {
      parts.push("text");
    } else if (asBool(item.is_engine_unavailable)) {
      parts.push("unavailable");
    } else {
      parts.push("skip");
    }
  }
  const state =
    understood === items.length && items.length > 0
      ? "UNDERSTOOD"
      : understood > 0
        ? "PARTIAL"
        : "EMPTY";
  return {
    parts,
    understood_count: understood,
    total_count: items.length,
    state,
  };
}

function statusPlan(params: Obj): Record<string, unknown> {
  const ocr = asBool(params.ocr_available);
  const stt = asBool(params.stt_available);
  const decoder = asBool(params.video_decoder_available);
  const modalities = {
    image: { available: ocr },
    screen: { available: ocr },
    audio: {
      available: stt,
      model_ready: asBool(params.stt_model_ready),
    },
    video: {
      available: decoder && ocr,
      engine_kind: decoder ? "pyav+rapidocr" : null,
    },
    text: { available: true },
  };
  const ready = Object.values(modalities).filter(
    (modality) => modality.available,
  ).length;
  return {
    ...modalities,
    ready_count: ready,
    total_count: Object.keys(modalities).length,
  };
}

function perceiverPlan(params: Obj): Record<string, unknown> {
  const kind = asBool(params.is_text)
    ? "text"
    : asBool(params.is_image)
      ? "image"
      : asBool(params.is_screen)
        ? "screen"
        : asBool(params.is_audio)
          ? "audio"
          : asBool(params.is_video)
            ? "video"
            : "stub";
  return {
    kind,
    audio_filename_override:
      kind === "audio" && asBool(params.has_filename),
  };
}

function stubPlan(): Record<string, unknown> {
  return { entity_kind: null, state: "NOT_IMPLEMENTED", confidence: 0 };
}

function videoClampPlan(params: Obj): Record<string, unknown> {
  if (params.error === true) return { source: "error" };
  const value = asInt(params.value);
  return { source: "judged", max_frames: Math.max(1, Math.min(value, 60)) };
}

export interface PerceptionRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchPerception(
  request: PerceptionRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.perception_space_id);
  switch (request.method) {
    case "text":
      return textPlan(params);
    case "ocr":
      return ocrPlan(params);
    case "audio":
      return audioPlan(params);
    case "video":
      return videoPlan(params);
    case "combine":
      return combinePlan(params);
    case "status":
      return statusPlan(params);
    case "perceiver":
      return perceiverPlan(params);
    case "stub":
      return stubPlan();
    case "video_clamp":
      return videoClampPlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown perception method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as PerceptionRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchPerception(request),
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
