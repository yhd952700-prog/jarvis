// Evaluation report judgement core: window filter, outcome and
// feedback-type distributions, success / average-score / replan /
// escalation / human-checkpoint rates, top failure feedback,
// per-goal rollup and the healthy flag. Deterministic judgement
// only: this core reads no files and stores nothing -- Python
// keeps the evaluation history as single truth and renders the
// report. Feedback text and goal ids never cross IPC: Python
// identity-encodes them to integer codes first (first-appearance
// order; the top-failures tie contract -- earliest failing
// feedback in the filtered window wins -- is judged here by
// first filtered occurrence, not by code), timestamps cross as
// epoch facts, so only codes,
// epochs, scores and flags cross IPC; no feedback text, no goal
// id, no user content and no credential crosses IPC.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in src/ai/eval_report.py):
// - The aggregation and zero contracts are JARVIS's own
//   judgement, moved here verbatim so the evaluation report has
//   ONE authority; the Python copies are deleted. Branch order
//   is preserved exactly, including the quirks: a row without a
//   timestamp passes any window, failure feedback counts every
//   non-success outcome, top-failures ties keep first-failure
//   order, a negative top_n slices from the end, and an empty
//   window is healthy with zero rates.
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: non-finite
//   scores / epochs and non-integer codes / top_n are refused
//   (the deleted Python propagated NaN rates and raised on a
//   float slice).
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space
//   must match the params Space (enforced in server.ts), and a
//   payload claiming a Space must claim the envelope Space.
//   Report callers are global judgements with no Space of their
//   own, so calls travel under the global_legacy bucket, which
//   grants nothing. Sidecar unavailable fails closed in Python:
//   the report call raises -- no report is fabricated locally
//   and no Python fallback decision path runs when the core is
//   down.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class EvalReportCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "EvalReportCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new EvalReportCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function code(value: unknown, name: string): number {
  if (typeof value !== "number" || !Number.isInteger(value) || value < 0) {
    return fail("eval_report_invalid", `${name} must be a code`);
  }
  return value;
}

function finite(value: unknown, name: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return fail("eval_report_invalid", `${name} must be a finite number`);
  }
  return value;
}

function epochOrNull(value: unknown, name: string): number | null {
  if (value === null || value === undefined) return null;
  return finite(value, name);
}

function flag(value: unknown, name: string): boolean {
  if (typeof value !== "boolean") {
    return fail("eval_report_invalid", `${name} must be a boolean`);
  }
  return value;
}

interface Row {
  outcome: number;
  score: number;
  feedback: number;
  feedbackType: number;
  goal: number;
  ts: number | null;
  replan: boolean;
  escalation: boolean;
  human: boolean;
}

function rows(params: Obj): Row[] {
  const value = params.rows;
  if (!Array.isArray(value)) {
    return fail("eval_report_invalid", "rows must be a list");
  }
  return value.map((item) => {
    const row = asObj(item);
    return {
      outcome: code(row.outcome, "outcome"),
      score: finite(row.score, "score"),
      feedback: code(row.feedback, "feedback"),
      feedbackType: code(row.feedback_type, "feedback_type"),
      goal: code(row.goal, "goal"),
      ts: epochOrNull(row.ts, "ts"),
      replan: flag(row.replan, "replan"),
      escalation: flag(row.escalation, "escalation"),
      human: flag(row.human, "human"),
    };
  });
}

function distribution(
  counts: Map<number, number>,
): { code: number; count: number }[] {
  // Codes are first-appearance order, so ascending code order
  // reproduces the deleted Python dict insertion order.
  return [...counts.keys()]
    .sort((x, y) => x - y)
    .map((c) => ({ code: c, count: counts.get(c) ?? 0 }));
}

function report(params: Obj): Record<string, unknown> {
  const since = epochOrNull(params.since, "since");
  const until = epochOrNull(params.until, "until");
  const successOutcome =
    params.success_outcome === -1
      ? -1
      : code(params.success_outcome, "success_outcome");
  const topN =
    params.top_n === undefined ? 5 : finite(params.top_n, "top_n");
  if (!Number.isInteger(topN)) {
    return fail("eval_report_invalid", "top_n must be an integer");
  }
  const filtered = rows(params).filter((row) => {
    if (since !== null && row.ts !== null && row.ts < since) return false;
    if (until !== null && row.ts !== null && row.ts > until) return false;
    return true;
  });
  const total = filtered.length;
  if (total === 0) {
    return {
      total: 0,
      outcomes: [],
      feedback_types: [],
      success_rate: 0,
      avg_score: 0,
      replan_rate: 0,
      escalation_rate: 0,
      human_checkpoint_rate: 0,
      top_failures: [],
      by_goal: [],
      healthy: true,
    };
  }
  const outcomes = new Map<number, number>();
  const feedbackTypes = new Map<number, number>();
  const failureFeedback = new Map<number, number>();
  const failureFirstIndex = new Map<number, number>();
  const byGoal = new Map<
    number,
    { total: number; success: number; scoreSum: number }
  >();
  let scoreSum = 0;
  let success = 0;
  let replan = 0;
  let escalation = 0;
  let human = 0;
  for (const [index, row] of filtered.entries()) {
    outcomes.set(row.outcome, (outcomes.get(row.outcome) ?? 0) + 1);
    scoreSum += row.score;
    if (row.outcome === successOutcome) {
      success += 1;
    } else {
      failureFeedback.set(
        row.feedback,
        (failureFeedback.get(row.feedback) ?? 0) + 1,
      );
      if (!failureFirstIndex.has(row.feedback)) {
        failureFirstIndex.set(row.feedback, index);
      }
    }
    feedbackTypes.set(
      row.feedbackType,
      (feedbackTypes.get(row.feedbackType) ?? 0) + 1,
    );
    replan += row.replan ? 1 : 0;
    escalation += row.escalation ? 1 : 0;
    human += row.human ? 1 : 0;
    const goal = byGoal.get(row.goal) ?? {
      total: 0,
      success: 0,
      scoreSum: 0,
    };
    goal.total += 1;
    goal.success += row.outcome === successOutcome ? 1 : 0;
    goal.scoreSum += row.score;
    byGoal.set(row.goal, goal);
  }
  const successRate = success / total;
  const escalationRate = escalation / total;
  // Ties keep first-failure order inside the filtered window,
  // reproducing the deleted Python dict-insertion + stable
  // sorted() contract even when the window drops earlier rows.
  const topFailures = distribution(failureFeedback)
    .sort(
      (a, b) =>
        b.count - a.count ||
        (failureFirstIndex.get(a.code) ?? 0) -
          (failureFirstIndex.get(b.code) ?? 0),
    )
    .slice(0, topN);
  return {
    total,
    outcomes: distribution(outcomes),
    feedback_types: distribution(feedbackTypes),
    success_rate: successRate,
    avg_score: scoreSum / total,
    replan_rate: replan / total,
    escalation_rate: escalationRate,
    human_checkpoint_rate: human / total,
    top_failures: topFailures,
    by_goal: [...byGoal.keys()]
      .sort((x, y) => x - y)
      .map((c) => {
        const goal = byGoal.get(c) as {
          total: number;
          success: number;
          scoreSum: number;
        };
        return {
          code: c,
          total: goal.total,
          success: goal.success,
          avg_score: goal.scoreSum / goal.total,
        };
      }),
    healthy: successRate >= 0.8 && escalationRate <= 0.2,
  };
}

export interface EvalReportRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchEvalReport(
  request: EvalReportRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.eval_report_space_id);
  switch (request.method) {
    case "report":
      return report(params);
    default:
      return fail(
        "unknown_method",
        `unknown evaluation report method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as EvalReportRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchEvalReport(request),
      }),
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
