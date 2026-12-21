// Inbox triage core: the external-message triage
// judgement (rule category weights with title/sender
// hits outweighing text hits, tie order
// spam/system/supplier/inquiry, other fallback,
// reason needle selection, priority from
// instruction-like / inquiry / high hints / spam,
// points plan, draft/todo variant and subject
// length plan) as a deterministic unit plan.
// This core stores nothing and reads nothing --
// Python keeps sender/title/text/channel as single
// truth and passes typed facts only: per-needle hit
// location codes (0 none, 1 text, 2 title/sender),
// high-hint hit booleans, the instruction-like
// outcome, sentence count and title presence. The
// needle vocabulary stays in Python as extraction
// probes; message text and needle text never cross
// IPC, and Python refills reasons, points, draft and
// todo text locally by index/variant. Credential
// scrubbing, injection inspection and sentence
// splitting stay Python extraction/presentation.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/ai/inbox_triage.py): the rules are JARVIS's
// own judgement, moved here verbatim so inbox
// triage has ONE authority; the Python copy is
// deleted. Quirks preserved: a needle hit in the
// title/sender haystack scores weight+1 and is not
// double-counted for a text hit; ties resolve by
// rule order; inquiry is always high priority, a
// high hint lifts any category (including spam) to
// high, instruction-like text forces high plus
// owner attention; points take the first five
// sentences capped at 160, falling back to the
// title only when there are no sentences; spam and
// system get no draft, spam gets no todo. Sidecar
// unavailable fails closed in Python: no triage
// verdict is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: classification has no Space of its own and
// travels under the global_legacy envelope (the
// gateway owns Space/owner isolation); a payload
// claiming a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class InboxTriageCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "InboxTriageCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new InboxTriageCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

// Rule order is the tie-break order: spam/system/
// supplier before inquiry, so promotional or
// supplier mail containing "price" is not judged an
// inquiry. Weights and needle counts mirror the
// extraction probe table in Python; the needle text
// itself never crosses IPC.
const RULES: ReadonlyArray<{
  category: string;
  weight: number;
  needles: number;
}> = [
  { category: "spam", weight: 3, needles: 13 },
  { category: "system", weight: 3, needles: 13 },
  { category: "supplier", weight: 3, needles: 13 },
  { category: "inquiry", weight: 3, needles: 14 },
];
const HIGH_HINTS = 9;
const POINT_MAX = 5;
const POINT_LEN = 160;
const SUBJECT_MAX = 80;

function hitCodes(value: unknown, count: number): number[] {
  const list = Array.isArray(value) ? value : [];
  const codes: number[] = [];
  for (let i = 0; i < count; i += 1) {
    const code = list[i];
    codes.push(code === 1 || code === 2 ? code : 0);
  }
  return codes;
}

function classifyVerdict(params: Obj): Record<string, unknown> {
  const rawHits = Array.isArray(params.needle_hits)
    ? params.needle_hits
    : [];
  let category = "other";
  let bestScore = 0;
  let bestNeedles: number[] = [];
  RULES.forEach((rule, ruleIndex) => {
    const codes = hitCodes(rawHits[ruleIndex], rule.needles);
    let total = 0;
    const hits: number[] = [];
    codes.forEach((code, needleIndex) => {
      if (code === 2) {
        total += rule.weight + 1;
        hits.push(needleIndex);
      } else if (code === 1) {
        total += rule.weight;
        hits.push(needleIndex);
      }
    });
    // Strictly greater keeps the earliest rule on ties.
    if (total > bestScore) {
      bestScore = total;
      category = rule.category;
      bestNeedles = hits;
    }
  });
  const instructionLike = params.instruction_like === true;
  const highHits = Array.isArray(params.high_hits)
    ? params.high_hits
    : [];
  let anyHigh = false;
  for (let i = 0; i < HIGH_HINTS; i += 1) {
    if (highHits[i] === true) anyHigh = true;
  }
  let priority: string;
  if (instructionLike) {
    priority = "high";
  } else if (category === "inquiry" || anyHigh) {
    priority = category === "inquiry" ? "high" : "normal";
    if (anyHigh) priority = "high";
  } else if (category === "spam") {
    priority = "low";
  } else {
    priority = "normal";
  }
  const sentenceCount =
    typeof params.sentence_count === "number" &&
    Number.isFinite(params.sentence_count) &&
    params.sentence_count > 0
      ? Math.floor(params.sentence_count)
      : 0;
  const pointCount = Math.min(sentenceCount, POINT_MAX);
  return {
    category,
    priority,
    reason_kind: bestScore > 0 ? "hits" : "other",
    reason_needle_indices: bestScore > 0 ? bestNeedles.slice(0, 4) : [],
    instruction_reason: instructionLike,
    needs_owner_attention: instructionLike,
    point_sentence_count: pointCount,
    point_fallback_title:
      pointCount === 0 && params.title_present === true,
    point_max_len: POINT_LEN,
    draft_variant:
      category === "inquiry" ||
      category === "supplier" ||
      category === "other"
        ? category
        : "",
    todo_variant: category === "spam" ? "" : category,
    subject_max: SUBJECT_MAX,
  };
}

export interface InboxTriageRequest {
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

export function dispatchInboxTriage(
  request: InboxTriageRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.inbox_triage_space_id);
  switch (request.method) {
    case "classify":
      return classifyVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown inbox triage method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as InboxTriageRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchInboxTriage(request),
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
