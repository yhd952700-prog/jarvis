// Difficulty judgement core: whether a question
// is hard (explicit deep-thinking request, or at
// least two distinct reasoning keywords, or at
// least 400 chars with at least one reasoning
// keyword) or daily, with the verbatim reasons, as
// a deterministic plan. This core stores nothing
// and reads nothing -- Python keeps the word
// catalogues and the question text and passes
// typed facts only: the matched catalogue words,
// the text length, and a text-conversion error
// outcome. The question text never crosses IPC.
// A text-conversion error replays before any
// judgement, exactly like the deleted Python chain
// converted the text first.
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
// in src/ai/reasoned_reply.py classify_difficulty):
// the rules are JARVIS's own judgement, moved here
// verbatim so difficulty judgement has ONE
// authority; the Python copy is deleted. Thresholds
// (two keywords, 400 chars) and reason strings are
// judgement, not data layout. Sidecar unavailable
// fails closed in Python: no difficulty level is
// fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: difficulty judgement is owner-global and
// travels under the global_legacy envelope; a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DifficultyCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DifficultyCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DifficultyCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asWords(value: unknown): string[] {
  return Array.isArray(value)
    ? value.filter((word): word is string => typeof word === "string")
    : [];
}

// Judgement thresholds, verbatim from the deleted
// Python judgement: long means at least 400 chars.
const HARD_MIN_CHARS = 400;

function classifyPlan(params: Obj): Record<string, unknown> {
  if (params.text_error === true) {
    return { source: "error", fact: "text" };
  }
  const matchedExplicit = asWords(params.matched_explicit);
  const matchedKeywords = asWords(params.matched_keywords);
  const length =
    typeof params.length === "number" && Number.isFinite(params.length)
      ? params.length
      : 0;
  const reasons: string[] = [];
  if (matchedExplicit.length > 0) {
    reasons.push(`明确要求深度思考：${matchedExplicit.join(",")}`);
  }
  if (matchedKeywords.length >= 2) {
    reasons.push(`含多个推理关键词：${matchedKeywords.join(",")}`);
  }
  if (length >= HARD_MIN_CHARS && matchedKeywords.length > 0) {
    reasons.push(
      `问题较长（${length} 字）且含推理关键词：${matchedKeywords.join(",")}`,
    );
  }
  const level = reasons.length > 0 ? "hard" : "daily";
  if (level === "daily") {
    reasons.push("没命中难度规则，走日常模型");
  }
  return {
    source: "judged",
    level,
    reasons,
    matched_explicit: matchedExplicit,
    matched_keywords: matchedKeywords,
    length,
  };
}

export interface DifficultyRequest {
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

export function dispatchDifficulty(
  request: DifficultyRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.difficulty_space_id);
  switch (request.method) {
    case "classify":
      return classifyPlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown difficulty method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DifficultyRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDifficulty(request),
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
