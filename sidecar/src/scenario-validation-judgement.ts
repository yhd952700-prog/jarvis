// Scenario validation judgement core: the
// deterministic verdicts behind scenario
// simulation input validation -- trials/seed/
// deadline header checks, options shape, each
// option's name and numeric fields (defect rate
// bounds, positive quantity, non-negative finite
// numbers), empty options and duplicate names.
// This core stores nothing and reads nothing --
// Python keeps the option names and numeric
// values and passes typed step facts only, in
// the deleted Python evaluation order; names and
// values never cross IPC, and the cleaned
// options plus error messages are refilled
// locally. The numpy Monte-Carlo sampling stays
// in Python; only the validation judgement
// lives here.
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
// in src/common/scenario_sim.py simulate_scenarios
// header checks, _validate and _num): the rules
// are JARVIS's own judgement, moved here verbatim
// so scenario validation has ONE authority; the
// Python copy is deleted. Quirks preserved:
// trials must be a non-bool int in 1..200000,
// seed a non-bool non-negative int, deadline a
// non-negative finite number when given, options
// must not be None/str/bytes/dict, each option
// must be a ScenarioOption with a non-empty
// stripped name, defect_rate is checked (and its
// >1 bound) before quantity (and its >0 bound),
// then unit_cost/fixed_cost/lead_days/
// lead_std_days/volatility in constructor order;
// bool is never a number, float overflow and
// non-finite values refuse, negatives refuse;
// empty options and duplicate stripped names
// refuse after every option validates; the first
// invalid step in evaluation order decides, and
// conversion/probe errors replay as the original
// Python exception. Sidecar unavailable fails
// closed in Python: no scenario verdict is
// fabricated and no simulation runs.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: scenario validation is owner-global at
// this seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ScenarioValidationCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ScenarioValidationCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ScenarioValidationCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const INVALID_CODES = new Set([
  "trials_invalid",
  "seed_invalid",
  "options_not_sequence",
  "option_not_scenario",
  "name_empty",
  "num_not_number",
  "num_overflow",
  "num_nonfinite",
  "num_below_min",
  "defect_gt_one",
  "quantity_not_positive",
  "options_empty",
  "names_duplicate",
  "captured_error",
]);

function validatePlan(params: Obj): Obj {
  const steps = Array.isArray(params.steps) ? params.steps : null;
  if (steps === null) {
    fail("steps_missing", "unknown scenario validation steps");
  }
  for (let index = 0; index < steps.length; index += 1) {
    const step = asObj(steps[index]);
    const code = typeof step.code === "string" ? step.code : "";
    if (code === "ok") continue;
    if (!INVALID_CODES.has(code)) {
      fail("unknown_code", `unknown scenario validation code: ${code}`);
    }
    const verdict: Obj = { outcome: "invalid", step: index, code };
    if (typeof step.field === "string" && step.field) {
      verdict.field = step.field;
    }
    return verdict;
  }
  return { outcome: "ok" };
}

export interface ScenarioValidationRequest {
  space_id: string;
  method: string;
  params?: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchScenarioValidation(
  request: ScenarioValidationRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.scenario_validation_space_id);
  switch (request.method) {
    case "validate":
      return validatePlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown scenario validation method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ScenarioValidationRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchScenarioValidation(request),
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
