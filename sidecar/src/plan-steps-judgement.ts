// Plan steps validation judgement core: the
// deterministic verdict behind gateway plan step
// validation (src/gateway/plans.py
// _validate_steps, plan create/amend) -- empty /
// over-50 steps gate, per-step dict shape,
// title/what non-empty, assignee five-role set,
// risk three-tier set, targets string-list gate,
// and output reversible/approval_required truth
// judgement. This core stores nothing and reads
// nothing -- Python keeps step title/what/targets/
// bot_id text and passes typed facts only
// (shape/truthiness/equality probe outcomes,
// conversion error kinds); original text never
// crosses IPC and is refilled locally. Plan step
// validation is a cold path (one user-triggered
// plan create/amend, not the approval decision /
// RBAC / credential surface); a core outage fails
// closed and no plan verdict is fabricated.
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
// in src/gateway/plans.py): the rules are JARVIS's
// own judgement, moved here verbatim so plan step
// validation has ONE authority; the Python copy is
// deleted. Quirks preserved: all four head
// conversions (title/what/assignee/risk) run
// before any per-step check, so a conversion error
// beats an empty title; a falsy risk reads as
// "low"; falsy targets read as an empty list;
// reversible defaults true and approval_required
// defaults false only when the key is absent.
// Narrowing registered: FastAPI request models,
// plan storage and approval state machine,
// bot identity resolution against the store, and
// event/audit emission stay Python; only step
// shape validation judgement moved.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: plan steps judgement is owner-global at
// this seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PlanStepsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "PlanStepsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new PlanStepsCoreError(reason, message, params);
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

function errOr(value: unknown): string | null {
  return typeof value === "string" && value ? value : null;
}

function verdict(
  error: string | null,
  code: string | null,
  index: number | null,
  steps: unknown = null,
  which: string | null = null,
): Record<string, unknown> {
  return { error, code, index, steps, which };
}

// --- validate -------------------------------------------------------
// Fact order mirrors the deleted Python exactly:
// list/truthy gate, length gate, then per step:
// dict shape, head conversion errors (title, what,
// assignee, risk), title/what non-empty, assignee
// role match, risk tier match, targets probe and
// shape, output conversion errors (bot_id, tool,
// expected_impact, targets str, reversible,
// rollback_note, approval_required).

function validateOp(params: Obj): Record<string, unknown> {
  if (params.is_list !== true) {
    return verdict(null, "empty_steps", null);
  }
  const truthyError = errOr(params.truthy_error);
  if (truthyError) return verdict(truthyError, null, null);
  if (params.truthy !== true) {
    return verdict(null, "empty_steps", null);
  }
  const lenError = errOr(params.len_error);
  if (lenError) return verdict(lenError, null, null);
  const length = typeof params.length === "number" ? params.length : 0;
  if (length > 50) return verdict(null, "too_many_steps", null);

  const steps = asList(params.steps);
  const out: Record<string, unknown>[] = [];
  for (let i = 0; i < steps.length; i++) {
    const step = steps[i];
    if (step.is_dict !== true) {
      return verdict(null, "bad_step", i, null, "not_dict");
    }
    for (const key of [
      "title_error", "what_error", "assignee_error", "risk_error",
    ]) {
      const error = errOr(step[key]);
      if (error) return verdict(error, null, i);
    }
    if (step.title_nonempty !== true) {
      return verdict(null, "bad_step", i, null, "title");
    }
    if (step.what_nonempty !== true) {
      return verdict(null, "bad_step", i, null, "what");
    }
    const assignee = step.assignee_match;
    if (typeof assignee !== "number" || assignee < 0 || assignee > 4) {
      return verdict(null, "bad_assignee", i);
    }
    const risk = step.risk_match;
    if (typeof risk !== "number" || risk < 0 || risk > 2) {
      return verdict(null, "bad_risk", i);
    }
    const targetsError = errOr(step.targets_error);
    if (targetsError) return verdict(targetsError, null, i);
    if (step.targets_is_list !== true ||
        step.targets_all_str !== true) {
      return verdict(null, "bad_targets", i);
    }
    for (const key of [
      "bot_id_error", "tool_error", "expected_error",
      "targets_str_error", "reversible_error", "rollback_error",
      "approval_error",
    ]) {
      const error = errOr(step[key]);
      if (error) return verdict(error, null, i);
    }
    out.push({
      reversible: step.reversible_value === true,
      approval_required: step.approval_value === true,
    });
  }
  const iterError = errOr(params.iter_error);
  if (iterError) return verdict(iterError, null, steps.length);
  return verdict(null, null, null, out);
}

// --- dispatch -------------------------------------------------------

export interface PlanStepsRequest {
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

export function dispatchPlanSteps(
  request: PlanStepsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.plan_steps_space_id);
  switch (request.method) {
    case "validate":
      return validateOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown plan steps method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as PlanStepsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchPlanSteps(request),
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
