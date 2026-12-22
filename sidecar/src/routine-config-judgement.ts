// Routine config validation core: the
// deterministic verdicts behind routine
// creation/editing config checks -- execution
// window shape and range, cost limit
// none/bool/numeric/bounds, cost period
// selection, email/calendar trigger config
// (keyword presence, mode, minutes-before
// bounds), plan step checks (count, per-step
// title/what/assignee/risk/targets in the
// deleted Python order), and E6 settings
// (condition selection). This core stores
// nothing and reads nothing -- Python keeps
// the keyword/title/step/chain text and
// passes typed facts only: segment counts,
// integer conversion outcomes, numeric values
// with conversion error kinds, enum equality
// probes, field presence booleans, and entry
// structure probes. Raw config text never
// crosses IPC.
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
// in src/tasks/routines.py validate_window /
// validate_cost_limit / validate_cost_period /
// validate_trigger_config / validate_plan_steps /
// validate_e6): the rules are JARVIS's own
// judgement, moved here verbatim so routine
// config validation has ONE authority; the Python
// copy is deleted. Quirks preserved: a NaN cost
// limit passes both bound checks; float overflow
// and other conversion errors replay as the
// original Python exception instead of a 422;
// plan steps are judged item by item with
// conversion errors replaying at their loop turn
// (title/what/assignee/risk convert before any
// per-step check, output-field conversions after
// the targets check); an email trigger field
// conversion error replays even when an earlier
// field is present. Sidecar unavailable fails
// closed in Python: no config verdict is
// fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: routine config validation is
// owner-global and travels under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class RoutineConfigCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "RoutineConfigCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new RoutineConfigCoreError(reason, message, params);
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
    : -1;
}

// Numeric fact: finite value, NaN, or signed
// infinity, so Python float semantics survive
// JSON transport exactly.
function asNumber(value: unknown): number {
  const fact = asObj(value);
  if (fact.kind === "nan") return Number.NaN;
  if (fact.kind === "inf") return fact.sign === -1 ? -Infinity : Infinity;
  return typeof fact.value === "number" ? fact.value : Number.NaN;
}

function errorVerdict(fact: string, index = -1): Obj {
  return { outcome: "error", fact, index };
}

function windowPlan(params: Obj): Obj {
  if (asBool(params.text_error)) return errorVerdict("text");
  if (asInt(params.part_count) !== 2) return { outcome: "bad_shape" };
  if (asBool(params.hour_error) || asBool(params.minute_error)) {
    return { outcome: "bad_shape" };
  }
  let hour: bigint;
  let minute: bigint;
  try {
    hour = BigInt(String(params.hour ?? ""));
    minute = BigInt(String(params.minute ?? ""));
  } catch {
    return { outcome: "bad_shape" };
  }
  if (hour < 0n || hour > 23n || minute < 0n || minute > 59n) {
    return { outcome: "bad_range" };
  }
  return { outcome: "ok", hour: Number(hour), minute: Number(minute) };
}

function costLimitPlan(params: Obj): Obj {
  if (asBool(params.eq_error)) return errorVerdict("eq");
  if (asBool(params.is_none) || asBool(params.eq_empty)) {
    return { outcome: "none" };
  }
  if (asBool(params.is_bool)) return { outcome: "bad_bool" };
  const kind = String(params.float_error_kind ?? "");
  if (kind === "type" || kind === "value") {
    return { outcome: "bad_numeric" };
  }
  if (kind !== "") return errorVerdict("float");
  const value = asNumber(params.value);
  if (value < 0) return { outcome: "negative" };
  if (value > 1e9) return { outcome: "too_big" };
  return { outcome: "ok", value: params.value };
}

const COST_PERIODS = ["day", "week", "month"];

function costPeriodPlan(params: Obj): Obj {
  if (asBool(params.text_error)) return errorVerdict("text");
  const probe = asInt(params.probe);
  if (probe < 0 || probe >= COST_PERIODS.length) {
    return { outcome: "bad_period" };
  }
  return { outcome: "ok", period: COST_PERIODS[probe] };
}

function triggerPlan(params: Obj): Obj {
  const kind = String(params.kind ?? "");
  if (kind === "email") {
    const fields = asList(params.fields).map(asObj);
    for (let index = 0; index < fields.length; index += 1) {
      if (asBool(fields[index].error)) {
        return errorVerdict("field", index);
      }
    }
    if (!fields.some((field) => asBool(field.present))) {
      return { outcome: "empty_trigger" };
    }
    return { outcome: "ok_email" };
  }
  if (kind === "calendar") {
    if (asBool(params.mode_error)) return errorVerdict("mode");
    const probe = asInt(params.mode_probe);
    if (probe === 1) return { outcome: "ok_calendar_on_create" };
    if (probe !== 0) return { outcome: "bad_mode" };
    if (String(params.minutes_kind ?? "") !== "int") {
      return { outcome: "bad_minutes" };
    }
    let minutes: bigint;
    try {
      minutes = BigInt(String(params.minutes_value ?? ""));
    } catch {
      return { outcome: "bad_minutes" };
    }
    if (minutes < 0n || minutes > 10080n) {
      return { outcome: "bad_minutes" };
    }
    return { outcome: "ok_calendar_before", minutes: Number(minutes) };
  }
  return { outcome: "ok_other" };
}

function planStepsPlan(params: Obj): Obj {
  const length = asInt(params.length);
  if (!asBool(params.is_list) || length === 0) {
    return { outcome: "empty_steps" };
  }
  if (length > 50) return { outcome: "too_many_steps" };
  const items = asList(params.items).map(asObj);
  for (let index = 0; index < items.length; index += 1) {
    const item = items[index];
    if (!asBool(item.is_dict)) {
      return { outcome: "bad_step", index, kind: "not_dict" };
    }
    const convError = String(item.conv_error_fact ?? "");
    // Title/what/assignee/risk conversions happen
    // before any per-step check in the deleted
    // Python order; output-field conversions
    // happen after the targets check.
    const early = ["title", "what", "assignee", "risk"];
    if (early.includes(convError)) {
      return errorVerdict(convError, index);
    }
    if (!asBool(item.title_present)) {
      return { outcome: "bad_step", index, kind: "no_title" };
    }
    if (!asBool(item.what_present)) {
      return { outcome: "bad_step", index, kind: "no_what" };
    }
    if (asInt(item.assignee_probe) < 0) {
      return { outcome: "bad_step", index, kind: "bad_assignee" };
    }
    if (asInt(item.risk_probe) < 0) {
      return { outcome: "bad_step", index, kind: "bad_risk" };
    }
    if (convError === "targets") return errorVerdict("targets", index);
    if (!asBool(item.targets_ok)) {
      return { outcome: "bad_step", index, kind: "bad_targets" };
    }
    if (convError !== "") return errorVerdict(convError, index);
  }
  return { outcome: "ok" };
}

const E6_KEYS = ["skip_next", "condition", "chain_to", "notify", "quiet"];

function e6Plan(params: Obj): Obj {
  if (asBool(params.is_none)) return { outcome: "ok" };
  if (!asBool(params.is_dict)) return { outcome: "bad_e6" };
  const keys = asObj(params.keys);
  for (const key of E6_KEYS) {
    const fact = asObj(keys[key]);
    if (!asBool(fact.present)) continue;
    if (asBool(fact.error)) return errorVerdict(key);
    if (key === "condition") {
      const probe = asInt(fact.probe);
      if (probe < 0 || probe > 2) return { outcome: "bad_condition" };
    }
  }
  return { outcome: "ok" };
}

export interface RoutineConfigRequest {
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

export function dispatchRoutineConfig(
  request: RoutineConfigRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.routine_config_space_id);
  switch (request.method) {
    case "window":
      return windowPlan(params);
    case "cost_limit":
      return costLimitPlan(params);
    case "cost_period":
      return costPeriodPlan(params);
    case "trigger":
      return triggerPlan(params);
    case "plan_steps":
      return planStepsPlan(params);
    case "e6":
      return e6Plan(params);
    default:
      return fail(
        "unknown_method",
        `unknown routine config method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as RoutineConfigRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchRoutineConfig(request),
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
