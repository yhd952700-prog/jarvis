// Peer-review / debate judgement core (V4 multi-agent review brought
// into V2.0, Hughes ruling 2026-12-19): given reviewer votes on a
// deliverable, judge the aggregated verdict; given a critique
// (guardrail) result, judge pass/feedback; given debate candidates
// and votes, judge consensus. Deterministic judgement only: this
// core stores nothing, calls no model and writes no ledger --
// Python keeps task_ledger as the single truth (reviewing ->
// completed gate, review_verdict events) and applies the verdict.
// Reviewer/candidate ids and scores cross the IPC boundary, never
// deliverable content (the untrusted-content fence lives in the
// Python adapter where judge prompts are built).
//
// Upstream provenance (stripped pure judgement, no second Runtime):
// - Judge vote schema + aggregation after Agno (Apache-2.0)
//   agent_as_judge.py under libs/agno/agno/ (judge module; exact
//   upstream path registered in compliance/DUAL-ENGINE-SBOM.json):
//   NumericJudgeResponse
//   (score int 1-10 + reason), BinaryJudgeResponse (passed +
//   reason), AgentAsJudgeResult.compute_stats() (pass_rate percent,
//   avg/min/max/sample-std of scores, binary mode nulls). Agno's
//   Agent/DB/telemetry coupling is NOT ported.
// - Critique verdict contract after CrewAI (MIT)
//   lib/crewai/src/crewai/tasks/llm_guardrail.py
//   LLMGuardrailResult{valid, feedback} + __call__ semantics
//   (valid -> pass with original, invalid -> feedback, any error
//   fail-closed) and utilities/guardrail.py GuardrailResult
//   success/result/error mutual exclusion. CrewAI's internal
//   Agent/event bus is NOT ported.
// - Debate consensus protocol after MassGen's public voting
//   protocol (parallel candidates, new answer clears votes, all
//   participants voted -> plurality winner). Protocol only; no
//   MassGen code ported (young project, not licence-audited here).
// See sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// - Reviewer independence: the author may not review/vote for
//   their own deliverable/candidate (self-review rejected), one
//   vote per reviewer, duplicate reviewers rejected.
// - Verdict gate: pass requires pass_rate >= threshold (default
//   50) AND avg_score >= threshold (default 7) when numeric votes
//   exist; disagreement (std_dev > 3) escalates instead of
//   passing, so a split panel never silently completes a task.
// - Debate tie or incomplete voting is no-consensus (escalate /
//   keep debating), never a fabricated winner.
// - Space guard: signed envelope Space must match params Space
//   (server.ts) and any payload-claimed Space. Sidecar unavailable
//   fails closed in Python: no verdict is ever fabricated and the
//   task stays in reviewing.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ReviewDebateError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "ReviewDebateError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new ReviewDebateError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function asId(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}

// ------------------------------------------------------------------
// Judge votes: Agno Numeric/BinaryJudgeResponse + compute_stats()
// ------------------------------------------------------------------

interface JudgeVote {
  reviewer_id: string;
  score: number | null;
  passed: boolean;
  reason: string;
}

function parseVotes(params: Obj): JudgeVote[] {
  const authorId = asId(params.author_id);
  const raw = asList(params.votes);
  if (raw.length === 0) fail("no_votes", "at least one reviewer vote is required");
  const seen = new Set<string>();
  const votes: JudgeVote[] = [];
  for (const item of raw) {
    const vote = asObj(item);
    const reviewerId = asId(vote.reviewer_id);
    if (!reviewerId) fail("reviewer_missing", "every vote needs a reviewer_id");
    if (authorId && reviewerId === authorId) {
      fail("self_review", "the author may not review their own deliverable");
    }
    if (seen.has(reviewerId)) {
      fail("duplicate_reviewer", `reviewer ${reviewerId} voted twice`);
    }
    seen.add(reviewerId);
    const reason = typeof vote.reason === "string" ? vote.reason.trim() : "";
    if (!reason) fail("reason_missing", "every vote needs a reason");
    let score: number | null = null;
    if (vote.score !== undefined && vote.score !== null) {
      // Agno NumericJudgeResponse: int, ge=1, le=10.
      if (
        typeof vote.score !== "number" || !Number.isInteger(vote.score) ||
        vote.score < 1 || vote.score > 10
      ) {
        fail("score_out_of_range", "numeric score must be an integer 1-10");
      }
      score = vote.score;
    }
    if (typeof vote.passed !== "boolean") {
      fail("passed_missing", "every vote needs a boolean passed");
    }
    votes.push({ reviewer_id: reviewerId, score, passed: vote.passed, reason });
  }
  return votes;
}

function judgeStats(params: Obj): Record<string, unknown> {
  const votes = parseVotes(params);
  // Agno compute_stats(): pass_rate percent; numeric stats only
  // when scores exist; sample std_dev, 0.0 for a single score.
  const passRate = votes.filter((v) => v.passed).length / votes.length * 100;
  const scores = votes.map((v) => v.score).filter((s): s is number => s !== null);
  let avg: number | null = null;
  let min: number | null = null;
  let max: number | null = null;
  let stdDev: number | null = null;
  if (scores.length > 0) {
    avg = scores.reduce((a, b) => a + b, 0) / scores.length;
    min = Math.min(...scores);
    max = Math.max(...scores);
    if (scores.length > 1) {
      const variance = scores.reduce((a, s) => a + (s - (avg as number)) ** 2, 0) /
        (scores.length - 1);
      stdDev = Math.sqrt(variance);
    } else {
      stdDev = 0.0;
    }
  }
  const passRateThreshold = typeof params.pass_rate_threshold === "number"
    ? params.pass_rate_threshold
    : 50;
  const avgThreshold = typeof params.avg_score_threshold === "number"
    ? params.avg_score_threshold
    : 7;
  const splitStd = typeof params.split_std_threshold === "number"
    ? params.split_std_threshold
    : 3;
  // JARVIS verdict gate (registered adaptation): a split panel
  // escalates; otherwise pass needs both thresholds.
  let verdict: string;
  if (stdDev !== null && stdDev > splitStd) {
    verdict = "escalate";
  } else if (passRate >= passRateThreshold && (avg === null || avg >= avgThreshold)) {
    verdict = "pass";
  } else {
    verdict = "fail";
  }
  return {
    verdict,
    count: votes.length,
    pass_rate: passRate,
    avg_score: avg,
    min_score: min,
    max_score: max,
    std_dev_score: stdDev,
    reviewers: votes.map((v) => v.reviewer_id),
  };
}

// ------------------------------------------------------------------
// Critique verdict: CrewAI LLMGuardrailResult + GuardrailResult
// ------------------------------------------------------------------

function guardrailVerdict(params: Obj): Record<string, unknown> {
  // CrewAI __call__: valid -> (True, original); invalid ->
  // (False, feedback); malformed/error -> fail-closed (False, ...).
  // GuardrailResult: success/result/error mutually exclusive.
  const result = asObj(params.result);
  if (typeof result.valid !== "boolean") {
    return {
      success: false,
      result: null,
      error: "guardrail result is not a valid verdict",
    };
  }
  if (result.valid) {
    return { success: true, result: params.original_ref ?? null, error: null };
  }
  const feedback = typeof result.feedback === "string"
    ? result.feedback.trim()
    : "";
  return {
    success: false,
    result: null,
    error: feedback || "reviewer rejected without feedback",
  };
}

// ------------------------------------------------------------------
// Debate consensus: MassGen voting protocol (protocol only)
// ------------------------------------------------------------------

function debateConsensus(params: Obj): Record<string, unknown> {
  const participants = asList(params.participants).map(asId).filter(Boolean);
  if (participants.length < 2) {
    fail("participants_missing", "debate needs at least two participants");
  }
  if (new Set(participants).size !== participants.length) {
    fail("duplicate_participant", "participants must be unique");
  }
  const candidates = new Map<string, string>(); // id -> author_id
  for (const item of asList(params.candidates)) {
    const candidate = asObj(item);
    const id = asId(candidate.id);
    const authorId = asId(candidate.author_id);
    if (!id || !authorId) fail("candidate_invalid", "candidate needs id and author_id");
    if (candidates.has(id)) fail("duplicate_candidate", `candidate ${id} twice`);
    candidates.set(id, authorId);
  }
  if (candidates.size === 0) {
    return { consensus: false, winner_id: null, tally: {}, reason: "no_candidates" };
  }
  // MassGen: a new answer clears existing votes. Python owns the
  // ledger; when it reports votes_cleared the tally starts empty.
  const rawVotes = params.votes_cleared === true ? [] : asList(params.votes);
  const tally: Record<string, number> = {};
  for (const id of candidates.keys()) tally[id] = 0;
  const voters = new Set<string>();
  for (const item of rawVotes) {
    const vote = asObj(item);
    const voterId = asId(vote.voter_id);
    const candidateId = asId(vote.candidate_id);
    if (!participants.includes(voterId)) {
      fail("voter_not_participant", `voter ${voterId} is not a participant`);
    }
    if (!candidates.has(candidateId)) {
      fail("unknown_candidate", `vote for unknown candidate ${candidateId}`);
    }
    if (candidates.get(candidateId) === voterId) {
      fail("self_vote", "a participant may not vote for their own candidate");
    }
    if (voters.has(voterId)) fail("duplicate_voter", `voter ${voterId} voted twice`);
    voters.add(voterId);
    tally[candidateId] += 1;
  }
  if (voters.size < participants.length) {
    return {
      consensus: false,
      winner_id: null,
      tally,
      reason: "awaiting_votes",
      voted: voters.size,
      participants: participants.length,
    };
  }
  const ranked = Object.entries(tally).sort((a, b) => b[1] - a[1]);
  if (ranked.length > 1 && ranked[0][1] === ranked[1][1]) {
    return { consensus: false, winner_id: null, tally, reason: "tie" };
  }
  return { consensus: true, winner_id: ranked[0][0], tally, reason: "consensus" };
}

// ------------------------------------------------------------------
// Dispatch (Space guard layer, JARVIS seam)
// ------------------------------------------------------------------

export interface ReviewDebateRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Obj;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match the signed envelope space");
  }
}

export function dispatchReviewDebate(
  request: ReviewDebateRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  switch (request.method) {
    case "judge_stats":
      return judgeStats(params);
    case "guardrail_verdict":
      return guardrailVerdict(params);
    case "debate_consensus":
      return debateConsensus(params);
    default:
      return fail(
        "unknown_method",
        `unknown review debate method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ReviewDebateRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchReviewDebate(request) }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
