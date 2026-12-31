// Deep research judgement core: the deterministic
// verdicts behind the DeepSearch orchestration
// (src/ai/deep_research.py) -- sub-question selection
// (question first, dedupe in order, cap 4, explicit
// extras need non-empty text, split parts need at
// least 2 chars), round/result clamps with the old
// conversion-failure fallbacks, follow-up term
// ranking (stopword/digit exclusion, frequency then
// lexicographic rank, Python slice semantics) and
// first-not-contained selection behind the round-2
// gate, source collect dedupe/count, deep-read limit
// clamp, and finalize aggregation (findings counts,
// unconfirmed, ok, error kind, round totals). This
// core stores nothing and reads nothing -- Python
// keeps the question, titles, terms and URLs and
// passes typed facts only (equality codes, lengths,
// lexicographic ranks, stopword/digit/contained
// probes, conversion outcomes, counts); original
// text never crosses IPC and is refilled locally.
// Deep research is a cold path (one user-triggered
// tool run, default off); a core outage fails closed
// and no research verdict is fabricated.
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
// compliance/DUAL-ENGINE-SBOM.json. Upstream source
// was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/ai/deep_research.py decompose /
// _follow_up_terms / run): the rules are JARVIS's
// own judgement, moved here verbatim so deep
// research has ONE authority; the Python copy is
// deleted. Quirks preserved: collect count counts
// duplicate items too, round totals sum collect
// counts (not distinct new sources), a negative
// follow-up limit slices from the end like Python,
// conversion TypeError/ValueError fall back while
// OverflowError propagates, deep-read limit clamps
// at zero only after round 2 is gated in.
// Narrowing registered: regex splitting and word
// extraction, search/read IO legs, source dict
// normalisation, URL identity coding and Markdown
// report assembly stay Python data plane; only
// selection / ranking / clamp / dedupe / finalize
// judgement moved.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: deep research judgement is owner-global at
// this seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DeepResearchCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DeepResearchCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DeepResearchCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(asObj) : [];
}

function asIntList(value: unknown): number[] {
  return Array.isArray(value)
    ? value.filter(
        (v): v is number =>
          typeof v === "number" && Number.isInteger(v),
      )
    : [];
}

function intOr(value: unknown, fallback = -1): number {
  return typeof value === "number" && Number.isInteger(value)
    ? value
    : fallback;
}

// Conversion outcome fact: {kind:"ok", value:"<int>"}
// (string so huge Python ints clamp exactly),
// {kind:"type_value_error"} or {kind:"overflow"}.
function clampConverted(
  fact: Obj,
  fallback: number,
  lo: number,
  hi: number,
): { value: number; overflow: boolean } {
  if (fact.kind === "overflow") return { value: fallback, overflow: true };
  if (fact.kind !== "ok" || typeof fact.value !== "string") {
    return { value: fallback, overflow: false };
  }
  let parsed: bigint;
  try {
    parsed = BigInt(fact.value);
  } catch {
    return { value: fallback, overflow: false };
  }
  if (parsed < BigInt(lo)) return { value: lo, overflow: false };
  if (parsed > BigInt(hi)) return { value: hi, overflow: false };
  return { value: Number(parsed), overflow: false };
}

function planResearchOp(params: Obj): Record<string, unknown> {
  const explicit = params.explicit === true;
  const questionPresent = params.question_present === true;
  const candidates = asList(params.candidates);
  const selected: number[] = [];
  const seen = new Set<number>();
  candidates.forEach((candidate, index) => {
    if (selected.length >= 4) return;
    const key = intOr(candidate.key);
    const length = intOr(candidate.length, 0);
    if (index === 0) {
      if (!questionPresent) return;
    } else if (explicit ? length <= 0 : length < 2) {
      return;
    }
    if (seen.has(key)) return;
    seen.add(key);
    selected.push(index);
  });
  const rounds = clampConverted(asObj(params.rounds), 2, 1, 3);
  const limit = clampConverted(asObj(params.limit), 6, 1, 12);
  return {
    selected,
    rounds_wanted: rounds.value,
    limit: limit.value,
    error_kind:
      rounds.overflow || limit.overflow ? "overflow" : null,
  };
}

function pickFollowupsOp(params: Obj): Record<string, unknown> {
  const roundsWanted = intOr(params.rounds_wanted, 0);
  const sourceCount = intOr(params.source_count, 0);
  const limit = intOr(params.limit, 3);
  const runRound2 = params.gate_applies !== true
    || (roundsWanted >= 2 && sourceCount > 0);
  const groups = asList(params.groups).map((group) => {
    if (!runRound2) return { ranked: [] as number[], selected: -1 };
    const counts = new Map<number, number>();
    const ranks = new Map<number, number>();
    const contained = new Map<number, boolean>();
    for (const word of asList(group.words)) {
      if (word.is_digit === true || word.is_stopword === true) {
        continue;
      }
      const code = intOr(word.code);
      counts.set(code, (counts.get(code) ?? 0) + 1);
      if (!ranks.has(code)) ranks.set(code, intOr(word.rank));
      if (word.contained === true) contained.set(code, true);
      else if (!contained.has(code)) contained.set(code, false);
    }
    const rankedAll = [...counts.keys()].sort((a, b) => {
      const byCount = (counts.get(b) ?? 0) - (counts.get(a) ?? 0);
      if (byCount !== 0) return byCount;
      return (ranks.get(a) ?? 0) - (ranks.get(b) ?? 0);
    });
    const ranked = limit >= 0
      ? rankedAll.slice(0, limit)
      : rankedAll.slice(0, Math.max(0, rankedAll.length + limit));
    let selected = -1;
    for (const code of ranked) {
      if (!contained.get(code)) {
        selected = code;
        break;
      }
    }
    return { ranked, selected };
  });
  return { run_round2: runRound2, groups };
}

function collectSourcesOp(params: Obj): Record<string, unknown> {
  const existing = new Set(asIntList(params.existing));
  const found = new Set(asIntList(params.found));
  const items = asIntList(params.items);
  const insertIndices: number[] = [];
  const foundAppend: number[] = [];
  items.forEach((code, index) => {
    if (!existing.has(code)) {
      existing.add(code);
      insertIndices.push(index);
    }
    if (!found.has(code)) {
      found.add(code);
      foundAppend.push(code);
    }
  });
  return {
    insert_indices: insertIndices,
    found_append: foundAppend,
    count: items.length,
  };
}

function deepReadLimitOp(params: Obj): Record<string, unknown> {
  const fact = asObj(params.value);
  if (fact.kind === "error") {
    return {
      limit: 0,
      error_kind:
        typeof fact.error_kind === "string" ? fact.error_kind : "value",
    };
  }
  const clamped = clampConverted(fact, 0, 0, Number.MAX_SAFE_INTEGER);
  return { limit: clamped.value, error_kind: null };
}

function judgeFinalizeOp(params: Obj): Record<string, unknown> {
  const foundCounts = asIntList(params.found_counts);
  const sourceCount = intOr(params.source_count, 0);
  const errorCount = intOr(params.error_count, 0);
  const roundCounts = Array.isArray(params.round_counts)
    ? params.round_counts.map(asIntList)
    : [];
  const ok = sourceCount > 0;
  return {
    ok,
    error_kind: ok ? "none" : errorCount > 0 ? "joined" : "default",
    unconfirmed: foundCounts
      .map((count, index) => (count === 0 ? index : -1))
      .filter((index) => index >= 0),
    round_totals: roundCounts.map(
      (counts) => counts.reduce((sum, n) => sum + n, 0),
    ),
  };
}

// --- dispatch -------------------------------------------------------

export interface DeepResearchRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchDeepResearch(
  request: DeepResearchRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.deep_research_space_id);
  switch (request.method) {
    case "plan_research":
      return planResearchOp(params);
    case "pick_followups":
      return pickFollowupsOp(params);
    case "collect_sources":
      return collectSourcesOp(params);
    case "deep_read_limit":
      return deepReadLimitOp(params);
    case "judge_finalize":
      return judgeFinalizeOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown deep research method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DeepResearchRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDeepResearch(request),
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
