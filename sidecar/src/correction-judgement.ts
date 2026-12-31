// Correction judgement core: the deterministic
// verdicts behind src/intelligence/correction.py --
// retry-gate verdict priority (sensitive action
// never auto-retries, then attempt cap, then
// same failure class twice switches route, else
// retry with one changed variable), postmortem
// completeness (root cause / evidence / preventive
// action present, exactly one changed variable),
// and experience-ledger conflict detection (same
// Space+scope+key, different text, kept side by
// side, never auto-applied) with Space filtering,
// in old short-circuit order. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing
// -- Python probes staged in the old order
// (space/cap/action/attempt items/failure classes,
// record/fields/changed variable, ledger fields
// and per-row equality), extracting typed facts
// only: truthiness/equality booleans, counts and
// class indices, probe error sources. Space /
// action / failure-class / experience text,
// exception text/reprs and display strings never
// cross IPC and are refilled locally; ledger
// storage and the id counter stay Python probe
// work. A core outage fails closed: no verdict is
// fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python probes stay Python; only their typed
// facts enter IPC. Quirks preserved: sensitive
// verdict wins over cap and repetition, cap is
// reached at len >= cap, a changed_variable list
// of length > 1 is incomplete even when every
// field is present, conflicting experiences are
// kept side by side. Narrowing registered:
// failure-class identity and sensitive-action
// membership are exact stored-string equality
// probes indexed locally; str subclass hash/eq
// overrides are not honoured, and the lexical
// order of repeated classes is refilled locally
// from the TS-decided repeated set.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: correction calls carry the caller's real
// Space as envelope; an invalid Space claim
// travels under global_legacy and this core
// decides the legacy refusal. A payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CorrectionCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CorrectionCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CorrectionCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(
  params: Record<string, unknown>,
): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts", "correction error_source is not a name");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function boolFact(
  params: Record<string, unknown>, name: string,
): boolean {
  const value = params[name];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `correction ${name} is not boolean`);
  }
  return value;
}

function boolOrNullFact(
  params: Record<string, unknown>, name: string,
): boolean | null {
  const value = params[name];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `correction ${name} is not boolean`);
  }
  return value;
}

function countFact(
  params: Record<string, unknown>, name: string,
): number {
  const value = params[name];
  if (typeof value !== "number"
      || !Number.isInteger(value) || value < 0) {
    return fail(
      "bad_facts", `correction ${name} is not a count`);
  }
  return value;
}

function boolArrayFact(
  params: Record<string, unknown>, name: string,
): boolean[] {
  const value = params[name];
  if (!Array.isArray(value)
      || !value.every((item) => typeof item === "boolean")) {
    return fail(
      "bad_facts", `correction ${name} is not boolean list`);
  }
  return value as boolean[];
}

function judgeSpace(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy require_space: non-str or blank refuses.
  return params.space_kind === "ok"
    ? { action: "continue" }
    : { action: "refuse_space" };
}

function judgeCap(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy nonneg_int first; the cap == 0 probe
  // is staged after this gate (cap_zero phase).
  if (params.cap_kind !== "int"
      || boolFact(params, "cap_negative")) {
    return { action: "refuse_cap_kind" };
  }
  return { action: "continue" };
}

function judgeCapZero(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return boolFact(params, "cap_zero")
    ? { action: "refuse_cap_positive" }
    : { action: "continue" };
}

function judgeTextGate(
  params: Record<string, unknown>, refuse: string,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return boolFact(params, "is_str")
    && boolFact(params, "strip_truthy")
    ? { action: "continue" }
    : { action: refuse };
}

function judgeAttemptsGate(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return boolFact(params, "is_list")
    ? { action: "continue" }
    : { action: "refuse_attempts_list" };
}

function judgeAttemptItem(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  if (!boolFact(params, "is_dict")) {
    return { action: "refuse_attempt_entry" };
  }
  // Legacy same_space_items: untagged stays,
  // explicitly other-Space drops.
  if (boolFact(params, "tag_is_none")) {
    return { action: "keep" };
  }
  return boolFact(params, "tag_neq_truthy")
    ? { action: "drop" }
    : { action: "keep" };
}

function judgeRetryVerdict(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const sensitiveEq = boolArrayFact(params, "sensitive_eq");
  if (sensitiveEq.length !== 5) {
    return fail(
      "bad_facts", "correction sensitive_eq is not five facts");
  }
  const sensitive = sensitiveEq.some(Boolean);
  const capText = params.cap;
  if (typeof capText !== "string" || !/^\d+$/.test(capText)) {
    return fail("bad_facts", "correction cap is not a count");
  }
  const cap = BigInt(capText);
  const indices = params.class_indices;
  if (!Array.isArray(indices)
      || !indices.every((item) => typeof item === "number"
        && Number.isInteger(item) && item >= 0)) {
    return fail(
      "bad_facts", "correction class_indices is not counts");
  }
  const counts = new Map<number, number>();
  for (const index of indices as number[]) {
    counts.set(index, (counts.get(index) ?? 0) + 1);
  }
  const repeated = [...counts.entries()]
    .filter(([, count]) => count >= 2)
    .map(([index]) => index);
  // Legacy priority: sensitive, then cap, then
  // repeated failure class, else retry.
  const verdict = sensitive
    ? "approval_required_no_auto_retry"
    : BigInt(indices.length) >= cap
      ? "stop_max_attempts"
      : repeated.length > 0
        ? "switch_route_same_failure_twice"
        : "retry_allowed_change_one_variable";
  return {
    action: "verdict",
    verdict,
    attempts: indices.length,
    repeated_indices: repeated,
    auto_retry: verdict === "retry_allowed_change_one_variable",
    approval_required: sensitive,
    dropped_cross_space: countFact(params, "dropped"),
  };
}

function judgeRecordGate(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return boolFact(params, "is_dict")
    ? { action: "continue" }
    : { action: "refuse_record" };
}

function judgeRecordSpace(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy record.get("space_id") not in (None, space).
  if (boolFact(params, "tag_is_none")) {
    return { action: "continue" };
  }
  if (boolOrNullFact(params, "eq_none_truthy")) {
    return { action: "continue" };
  }
  return boolOrNullFact(params, "eq_space_truthy")
    ? { action: "continue" }
    : { action: "refuse_record_space" };
}

function judgeFieldPresence(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return boolFact(params, "is_str")
    && boolFact(params, "strip_truthy")
    ? { action: "present" }
    : { action: "missing" };
}

function judgeChanged(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const isList = boolFact(params, "is_list");
  const length = params.list_len;
  if (length !== null && length !== undefined
      && (typeof length !== "number"
        || !Number.isInteger(length) || length < 0)) {
    return fail(
      "bad_facts", "correction list_len is not a count");
  }
  const multi = isList && typeof length === "number" && length > 1;
  const first = boolFact(params, "truthy_first");
  const second = boolOrNullFact(params, "truthy_second");
  // Legacy: not changed, or (list and not changed
  // on the second probe).
  const missingChanged = !first
    || (isList && second === false);
  return {
    action: "changed",
    multiple_variables_changed: multi,
    missing_changed: missingChanged,
  };
}

function judgePostmortemVerdict(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const fieldMissing = boolArrayFact(params, "field_missing");
  if (fieldMissing.length !== 3) {
    return fail(
      "bad_facts", "correction field_missing is not three facts");
  }
  const multi = boolFact(params, "multiple_variables_changed");
  const missingIndices = fieldMissing
    .map((missing, index) => (missing ? index : -1))
    .filter((index) => index >= 0);
  if (boolFact(params, "missing_changed")) {
    missingIndices.push(3);
  }
  return {
    action: "verdict",
    complete: missingIndices.length === 0 && !multi,
    missing_indices: missingIndices,
    multiple_variables_changed: multi,
  };
}

function judgeConflictRow(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  // Legacy any(): same Space, scope and key with
  // different text; unprobed facts arrive null
  // after a short-circuit falsy probe.
  const conflict = boolOrNullFact(params, "space_eq") === true
    && boolOrNullFact(params, "scope_eq") === true
    && boolOrNullFact(params, "key_eq") === true
    && boolOrNullFact(params, "text_neq") === true;
  return { action: conflict ? "conflict" : "continue" };
}

function judgeListRow(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return boolFact(params, "space_eq")
    ? { action: "include" }
    : { action: "exclude" };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  switch (method) {
    case "retry_gate":
      switch (params.phase) {
        case "space": return judgeSpace(params);
        case "cap": return judgeCap(params);
        case "cap_zero": return judgeCapZero(params);
        case "action":
          return judgeTextGate(params, "refuse_action");
        case "attempts_gate": return judgeAttemptsGate(params);
        case "attempt_item": return judgeAttemptItem(params);
        case "class_item":
          return judgeTextGate(params, "refuse_class");
        case "verdict": return judgeRetryVerdict(params);
        default: break;
      }
      break;
    case "postmortem_check":
      switch (params.phase) {
        case "space": return judgeSpace(params);
        case "record_gate": return judgeRecordGate(params);
        case "record_space": return judgeRecordSpace(params);
        case "field": return judgeFieldPresence(params);
        case "changed": return judgeChanged(params);
        case "verdict": return judgePostmortemVerdict(params);
        default: break;
      }
      break;
    case "experience_add":
      switch (params.phase) {
        case "space": return judgeSpace(params);
        case "field":
          return judgeTextGate(params, "refuse_field");
        case "conflict_row": return judgeConflictRow(params);
        default: break;
      }
      break;
    case "experience_list":
      switch (params.phase) {
        case "space": return judgeSpace(params);
        case "row": return judgeListRow(params);
        default: break;
      }
      break;
    default:
      return fail(
        "unknown_method",
        `unknown correction method: ${method}`);
  }
  return fail(
    "unknown_phase",
    `unknown correction phase: ${String(params.phase)}`);
}

export interface CorrectionRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchCorrection(
  request: CorrectionRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.correction_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CorrectionRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCorrection(request),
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
