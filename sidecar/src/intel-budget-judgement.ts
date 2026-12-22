// Intel budget judgement core: the deterministic
// verdicts behind the weekly intel ScanBudget
// quota surface (src/intel/models.py) --
// reserve_repo / reserve_api_call exhaustion
// gates and increment plan, consume_tokens
// negative and over-quota gates, and the as_dict
// shape/key order. This core stores nothing and
// reads nothing -- Python keeps the dataclass
// state and the attribute/comparison/addition/
// assignment probes (data plane), passing typed
// facts only (probe error presence and comparison
// truthiness); budget values and the token count
// never cross IPC and are refilled locally, and a
// probe exception is re-raised locally from the
// source this core selects in the old evaluation
// order. Cold path (weekly intel scan quota
// checks); a core outage fails closed and no
// reservation or consumption is fabricated.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/intel/models.py): the rules are JARVIS's
// own judgement, moved here verbatim so intel
// budget judgement has ONE authority; the Python
// copy is deleted. Quirks preserved: exhaustion
// is used >= max (a zero or negative cap refuses
// the first reservation, and an already-over cap
// stays refused); the increment re-reads the used
// field locally after this gate (old augmented
// assignment order), so an evil descriptor's
// second value is what gets incremented;
// consume_tokens checks negative before touching
// the budget fields, and the over-quota probe
// evaluates used + tokens before reading
// max_tokens (old left-to-right order), with the
// locally kept total assigned only on this core's
// assign verdict; as_dict reads fields in the
// shape order below and stops at the first probe
// error.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the intel scan surface
// is owner-global at this seam; no Space data
// crosses); a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class IntelBudgetCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "IntelBudgetCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new IntelBudgetCoreError(reason, message, params);
}

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asBool(value: unknown): boolean {
  return value === true;
}

function hasError(params: Record<string, unknown>, key: string): boolean {
  return typeof params[key] === "string" && params[key] !== "";
}

function raiseSource(source: string): Record<string, unknown> {
  return { action: "raise", source };
}

const RESERVE_FIELDS: Record<string, string> = {
  repo: "repos_reserved",
  api: "api_calls_used",
};

const AS_DICT_KEYS = [
  "max_repos",
  "repos_reserved",
  "max_api_calls",
  "api_calls_used",
  "max_tokens",
  "tokens_used",
];

function reserveGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const kind = params.kind;
  if (typeof kind !== "string" || !(kind in RESERVE_FIELDS)) {
    return fail(
      "bad_kind",
      `unknown intel budget kind: ${String(kind)}`,
    );
  }
  if (hasError(params, "used_error")) return raiseSource("used");
  if (hasError(params, "max_error")) return raiseSource("max");
  if (hasError(params, "cmp_error")) return raiseSource("cmp");
  if (asBool(params.exhausted)) {
    return { action: "return", value: false };
  }
  return {
    action: "increment",
    field: RESERVE_FIELDS[kind],
    by: 1,
    value: true,
  };
}

function consumeNegativeGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "cmp_error")) return raiseSource("cmp");
  if (asBool(params.negative)) return { action: "raise_negative" };
  return { action: "proceed" };
}

function consumeOverGateOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "used_error")) return raiseSource("used");
  if (hasError(params, "add_error")) return raiseSource("add");
  if (hasError(params, "max_error")) return raiseSource("max");
  if (hasError(params, "cmp_error")) return raiseSource("cmp");
  if (asBool(params.over)) return { action: "raise_quota" };
  return { action: "apply_consumption" };
}

function asDictPlanOp(): Record<string, unknown> {
  return { action: "probe", keys: [...AS_DICT_KEYS] };
}

function asDictShapeOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const errorIndex = params.error_index;
  if (errorIndex === null || errorIndex === undefined) {
    return { action: "shape", keys: [...AS_DICT_KEYS] };
  }
  if (
    typeof errorIndex !== "number" ||
    !Number.isInteger(errorIndex) ||
    errorIndex < 0 ||
    errorIndex >= AS_DICT_KEYS.length
  ) {
    return fail(
      "bad_error_index",
      "error_index must be null or a field index",
    );
  }
  return raiseSource(AS_DICT_KEYS[errorIndex]);
}

export interface IntelBudgetRequest {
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

export function dispatchIntelBudget(
  request: IntelBudgetRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.intel_budget_space_id);
  switch (request.method) {
    case "reserve_gate":
      return reserveGateOp(params);
    case "consume_negative_gate":
      return consumeNegativeGateOp(params);
    case "consume_over_gate":
      return consumeOverGateOp(params);
    case "as_dict_plan":
      return asDictPlanOp();
    case "as_dict_shape":
      return asDictShapeOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown intel budget method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as IntelBudgetRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchIntelBudget(request),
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
