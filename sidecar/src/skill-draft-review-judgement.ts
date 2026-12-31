// Skill draft review judgement core: the deterministic
// verdicts behind turning a terminal goal / workflow
// run / team-task failure into a retrospective record
// -- reviewable terminal gates, done/failed partition,
// outcome derivation (failed stays failed, partial
// evaluation or any failed part downgrades a completed
// goal, any bad step downgrades a completed run),
// evidence selection in the deleted Python order
// (summary, done results, failed errors, verification
// notes; done-step evidence, de-duplicated bad-step
// errors, run error), the 400-char evidence clip cap,
// task/step/goal id de-duplication with the first-20
// slice, employee attribution key priority and step
// evidence key priority, incl. conversion error replay
// in the old evaluation order. This core stores
// nothing and reads nothing -- Python keeps titles,
// evidence, errors, names and ids and passes typed
// facts only (equality facts, presence booleans,
// lengths, equality tokens); original text never
// crosses IPC, and records are refilled locally.
// Retrospectives run only on terminal cold paths.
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
// in src/gateway/skill_draft_review.py
// build_goal_retrospective /
// build_workflow_retrospective /
// on_team_task_failure_retrospective): the rules
// are JARVIS's own judgement, moved here verbatim
// so retrospective shaping has ONE authority; the
// Python copy is deleted. Quirks preserved: a
// non-done task status (including unknown) counts
// as failed for goals while workflow bad steps are
// only failed/rejected/cancelled, verification
// evidence never enters evidence_texts, workflow
// error de-duplication covers bad-step errors plus
// the run error only, id lists are built in full
// before the first-20 slice, and conversion errors
// captured by the Python adapter replay only when
// the old evaluation order reaches them. Sidecar
// unavailable fails closed in Python: no
// retrospective verdict is fabricated and no draft
// is produced (the on_* wrappers report failed and
// never drag down the terminal state).
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: review judgement is owner-global at this
// seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SkillDraftReviewCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SkillDraftReviewCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SkillDraftReviewCoreError(reason, message, params);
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

const MAX_EVIDENCE_CHARS = 400;
const ID_LIMIT = 20;

function replay(fact: Obj, key = "conv_ref"): Obj | null {
  const ref = fact[key];
  return typeof ref === "number" && Number.isInteger(ref) && ref >= 0
    ? { outcome: "replay", ref }
    : null;
}

function eqAny(fact: Obj): boolean {
  return Array.isArray(fact.eq) && fact.eq.some((v) => v === true);
}

function eqAt(fact: Obj, index: number): boolean {
  return Array.isArray(fact.eq) && fact.eq[index] === true;
}

function lengthOf(fact: Obj): number {
  const value = fact.length;
  return typeof value === "number" && Number.isFinite(value) && value > 0
    ? Math.floor(value)
    : 0;
}

function takeOf(fact: Obj): number {
  return Math.min(MAX_EVIDENCE_CHARS, lengthOf(fact));
}

function present(fact: Obj): boolean {
  return fact.present === true;
}

function tokenOf(fact: Obj): number {
  const value = fact.token;
  return typeof value === "number" && Number.isInteger(value) ? value : -1;
}

function idIndices(rows: Obj[]): Obj | number[] {
  const indices: number[] = [];
  for (let i = 0; i < rows.length; i += 1) {
    const cond = asObj(rows[i].id);
    const bad = replay(cond);
    if (bad) return bad;
    if (present(cond)) {
      const value = asObj(rows[i].id_value);
      const badValue = replay(value);
      if (badValue) return badValue;
      indices.push(i);
    }
  }
  return indices.slice(0, ID_LIMIT);
}

function goal(params: Obj): Obj {
  if (params.is_dict !== true) return { outcome: "none" };
  const state = asObj(params.state);
  let bad = replay(state);
  if (bad) return bad;
  if (!eqAny(state)) return { outcome: "none" };

  const evaluation = asObj(params.evaluation);
  bad = replay(evaluation);
  if (bad) return bad;
  const evalOutcome = asObj(evaluation.outcome);
  bad = replay(evalOutcome);
  if (bad) return bad;

  const tasks = asObj(params.tasks);
  bad = replay(tasks);
  if (bad) return bad;
  const rows = asList(tasks.rows);

  const done: number[] = [];
  for (let i = 0; i < rows.length; i += 1) {
    bad = replay(rows[i], "done_ref");
    if (bad) return bad;
    if (eqAny(asObj(rows[i].done_eq_fact))) done.push(i);
  }
  const failed: number[] = [];
  for (let i = 0; i < rows.length; i += 1) {
    bad = replay(rows[i], "failed_ref");
    if (bad) return bad;
    if (!eqAny(asObj(rows[i].failed_eq_fact))) failed.push(i);
  }

  const reviewOutcome = eqAt(state, 1)
    ? "failed"
    : eqAny(evalOutcome) || failed.length > 0
      ? "partial"
      : "succeeded";

  const evidence: Obj[] = [];
  const evidenceTexts: Obj[] = [];
  const summary = asObj(evaluation.summary);
  bad = replay(summary);
  if (bad) return bad;
  if (lengthOf(summary) > 0) {
    const entry = { kind: "summary", index: -1, take: takeOf(summary) };
    evidence.push(entry);
    evidenceTexts.push(entry);
  }
  for (const i of done) {
    const result = asObj(rows[i].result);
    bad = replay(result);
    if (bad) return bad;
    if (lengthOf(result) > 0) {
      bad = replay(asObj(rows[i].name_done));
      if (bad) return bad;
      const entry = { kind: "done_result", index: i, take: takeOf(result) };
      evidence.push(entry);
      evidenceTexts.push(entry);
    }
  }
  for (const i of failed) {
    const error = asObj(rows[i].error);
    bad = replay(error);
    if (bad) return bad;
    if (lengthOf(error) > 0) {
      bad = replay(asObj(rows[i].name_failed));
      if (bad) return bad;
      const entry = { kind: "failed_error", index: i, take: takeOf(error) };
      evidence.push(entry);
      evidenceTexts.push(entry);
    }
  }
  for (let i = 0; i < rows.length; i += 1) {
    const verification = asObj(rows[i].verification);
    bad = replay(verification);
    if (bad) return bad;
    if (present(verification)) {
      bad = replay(asObj(rows[i].score));
      if (bad) return bad;
      bad = replay(asObj(rows[i].name_verification));
      if (bad) return bad;
      evidence.push({
        kind: "verification",
        index: i,
        take: 0,
        numeric_score: asObj(rows[i].score).numeric === true,
      });
    }
  }
  if (evidence.length === 0) return { outcome: "none" };

  bad = replay(asObj(params.natural));
  if (bad) return bad;
  const replan = asObj(evaluation.replan);
  bad = replay(replan);
  if (bad) return bad;
  bad = replay(asObj(params.natural_value));
  if (bad) return bad;
  bad = replay(asObj(params.goal_id));
  if (bad) return bad;
  bad = replay(asObj(params.employee));
  if (bad) return bad;
  bad = replay(asObj(params.occurred));
  if (bad) return bad;
  const ids = idIndices(rows);
  if (!Array.isArray(ids)) return ids;

  return {
    outcome: "review",
    review_outcome: reviewOutcome,
    evidence,
    evidence_texts: evidenceTexts,
    completed_count: done.length,
    failed_count: failed.length,
    total_count: rows.length,
    id_indices: ids,
    replan: replan.truthy === true,
    eval_outcome_present: present(evalOutcome),
  };
}

function workflow(params: Obj): Obj {
  if (params.is_dict !== true) return { outcome: "none" };
  const status = asObj(params.status);
  let bad = replay(status);
  if (bad) return bad;
  if (!eqAny(status)) return { outcome: "none" };

  const steps = asObj(params.steps);
  bad = replay(steps);
  if (bad) return bad;
  const rows = asList(steps.rows);

  const done: number[] = [];
  for (let i = 0; i < rows.length; i += 1) {
    bad = replay(rows[i], "done_ref");
    if (bad) return bad;
    if (eqAny(asObj(rows[i].done_eq_fact))) done.push(i);
  }
  const badSteps: number[] = [];
  for (let i = 0; i < rows.length; i += 1) {
    bad = replay(rows[i], "bad_ref");
    if (bad) return bad;
    if (eqAny(asObj(rows[i].bad_eq_fact))) badSteps.push(i);
  }

  const reviewOutcome = eqAt(status, 1)
    ? "failed"
    : badSteps.length > 0
      ? "partial"
      : "succeeded";

  const goalIdIndices: number[] = [];
  const seenGoalIds = new Set<number>();
  for (let i = 0; i < rows.length; i += 1) {
    bad = replay(rows[i], "outputs_ref");
    if (bad) return bad;
    const goalId = asObj(rows[i].goal_id);
    bad = replay(goalId);
    if (bad) return bad;
    if (present(goalId) && !seenGoalIds.has(tokenOf(goalId))) {
      seenGoalIds.add(tokenOf(goalId));
      goalIdIndices.push(i);
    }
  }

  const evidence: Obj[] = [];
  const evidenceTexts: Obj[] = [];
  for (const i of done) {
    bad = replay(rows[i], "evidence_outputs_ref");
    if (bad) return bad;
    const keys = asList(rows[i].evidence_keys);
    let picked = -1;
    let take = 0;
    for (let k = 0; k < keys.length; k += 1) {
      bad = replay(keys[k]);
      if (bad) return bad;
      if (lengthOf(keys[k]) > 0) {
        picked = k;
        take = takeOf(keys[k]);
        break;
      }
    }
    if (picked >= 0) {
      bad = replay(asObj(rows[i].name_done));
      if (bad) return bad;
      if (!present(asObj(rows[i].name_done))) {
        bad = replay(asObj(rows[i].node_done));
        if (bad) return bad;
      }
      const entry = {
        kind: "done_step", index: i, key_index: picked, take,
      };
      evidence.push(entry);
      evidenceTexts.push(entry);
    }
  }

  const seenErrors = new Set<number>();
  for (const i of badSteps) {
    const error = asObj(rows[i].error);
    bad = replay(error);
    if (bad) return bad;
    if (lengthOf(error) > 0 && !seenErrors.has(tokenOf(error))) {
      seenErrors.add(tokenOf(error));
      bad = replay(asObj(rows[i].name_bad));
      if (bad) return bad;
      if (!present(asObj(rows[i].name_bad))) {
        bad = replay(asObj(rows[i].node_bad));
        if (bad) return bad;
      }
      const entry = { kind: "bad_error", index: i, take: takeOf(error) };
      evidence.push(entry);
      evidenceTexts.push(entry);
    }
  }

  const runError = asObj(params.run_error);
  bad = replay(runError);
  if (bad) return bad;
  if (lengthOf(runError) > 0 && !seenErrors.has(tokenOf(runError))) {
    const entry = { kind: "run_error", index: -1, take: takeOf(runError) };
    evidence.push(entry);
    evidenceTexts.push(entry);
  }
  if (evidence.length === 0) return { outcome: "none" };

  bad = replay(asObj(params.name));
  if (bad) return bad;
  bad = replay(asObj(params.run_id));
  if (bad) return bad;
  bad = replay(asObj(params.definition_id));
  if (bad) return bad;
  const employee = asObj(params.employee);
  bad = replay(employee);
  if (bad) return bad;
  let employeeKeyIndex = -1;
  const employeeKeys = asList(employee.keys);
  for (let k = 0; k < employeeKeys.length; k += 1) {
    bad = replay(employeeKeys[k]);
    if (bad) return bad;
    if (employeeKeys[k].is_str === true && present(employeeKeys[k])) {
      employeeKeyIndex = k;
      break;
    }
  }
  bad = replay(asObj(params.occurred));
  if (bad) return bad;
  const ids = idIndices(rows);
  if (!Array.isArray(ids)) return ids;

  return {
    outcome: "review",
    review_outcome: reviewOutcome,
    evidence,
    evidence_texts: evidenceTexts,
    completed_count: done.length,
    failed_count: badSteps.length,
    total_count: rows.length,
    id_indices: ids,
    goal_id_indices: goalIdIndices.slice(0, ID_LIMIT),
    employee_key_index: employeeKeyIndex,
  };
}

function teamFailure(params: Obj): Obj {
  const error = asObj(params.error);
  let bad = replay(error);
  if (bad) return bad;
  if (lengthOf(error) === 0) return { outcome: "skip" };
  bad = replay(asObj(params.title));
  if (bad) return bad;
  return { outcome: "review", take: takeOf(error) };
}

export interface SkillDraftReviewRequest {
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

export function dispatchSkillDraftReview(
  request: SkillDraftReviewRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.skill_draft_review_space_id);
  switch (request.method) {
    case "goal":
      return goal(params);
    case "workflow":
      return workflow(params);
    case "team_failure":
      return teamFailure(params);
    default:
      return fail(
        "unknown_method",
        `unknown skill draft review method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SkillDraftReviewRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSkillDraftReview(request),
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
