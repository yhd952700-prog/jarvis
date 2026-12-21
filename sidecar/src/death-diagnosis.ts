// Death diagnosis core: the death-cause judgement
// (spawn failure, planned replacement, clean exit,
// signal branches -- SIGKILL known killer / probable
// OOM at RSS >= 90% of limit / unknown sender, SIGBUS
// quota-mmap signature, SIGTERM, other signals with or
// without a log error line, nonzero exit with or
// without log evidence, vanished process probable OOM
// or unlocated; located/confidence and evidence /
// follow-up selection; death-kind derivation priority)
// as a deterministic unit plan. This core stores
// nothing and reads nothing -- Python keeps the report
// fields and writes as single truth and passes typed
// facts only: death-kind category, presence booleans
// for reason / killed_by / spawn_error, exit-code and
// signal numeric facts with platform signal values,
// RSS numeric facts, base-evidence codes, and the log
// error-line presence state. Reason, killer, spawn
// error and log text never cross IPC; Python refills
// them locally by verdict code. The error line is
// extracted lazily: when a branch needs it and its
// state is unknown this core asks for it instead of
// guessing, preserving the deleted evaluation order.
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
// src/observability/death_report.py diagnose /
// _derive_death_kind): the rules are JARVIS's own
// judgement, moved here verbatim so death diagnosis
// has ONE authority; the Python copy is deleted. Log
// error-line text extraction stays in Python; only
// the branch decision moved. Quirks preserved: spawn
// outranks planned outranks clean exit, exit_code
// False counts as clean exit, a missing SIGBUS
// attribute surfaces only at its deleted branch
// position, RSS comparison type errors surface only
// where the deleted comparison ran, and killer
// identity unknown still counts as located. Sidecar
// unavailable fails closed in Python: no diagnosis is
// fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// diagnosis judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DeathDiagnosisCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DeathDiagnosisCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DeathDiagnosisCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

interface NumFact {
  kind: string;
  text: string;
  typeName: string;
}

function numFact(value: unknown): NumFact {
  const obj = asObj(value);
  return {
    kind: typeof obj.kind === "string" ? obj.kind : "other",
    text: typeof obj.text === "string" ? obj.text : "",
    typeName: typeof obj.type_name === "string" ? obj.type_name : "object",
  };
}

function isNumeric(fact: NumFact): boolean {
  return fact.kind === "int" || fact.kind === "float" || fact.kind === "bool";
}

function numValue(fact: NumFact): number {
  if (fact.kind === "bool") return fact.text === "True" ? 1 : 0;
  if (fact.text === "inf") return Infinity;
  if (fact.text === "-inf") return -Infinity;
  if (fact.text === "nan") return NaN;
  return Number(fact.text);
}

function present(fact: NumFact): boolean {
  return fact.kind !== "none";
}

function equalsNumber(fact: NumFact, target: number): boolean {
  return isNumeric(fact) && numValue(fact) === target;
}

type RssCheck =
  | { state: "below" }
  | { state: "near" }
  | { state: "absent" }
  | { state: "error"; error: string; leftType: string; rightType: string };

// Deleted Python: rss_peak >= 0.9 * rss_limit, only
// when both are not None. The multiplication runs
// first, so a non-numeric limit errors before a
// non-numeric peak comparison does.
function rssNearLimit(peak: NumFact, limit: NumFact): RssCheck {
  if (!present(peak) || !present(limit)) return { state: "absent" };
  if (!isNumeric(limit)) {
    return {
      state: "error",
      error: "rss_mul_type",
      leftType: "float",
      rightType: limit.typeName,
    };
  }
  if (!isNumeric(peak)) {
    return {
      state: "error",
      error: "rss_cmp_type",
      leftType: peak.typeName,
      rightType: "float",
    };
  }
  return numValue(peak) >= 0.9 * numValue(limit)
    ? { state: "near" }
    : { state: "below" };
}

function verdict(
  located: boolean,
  confidence: string,
  causeCode: string,
  evidenceCodes: string[],
  followUpCodes: string[],
): Record<string, unknown> {
  return {
    located,
    confidence,
    cause_code: causeCode,
    evidence_codes: evidenceCodes,
    follow_up_codes: followUpCodes,
  };
}

function diagnoseVerdict(p: Obj): Record<string, unknown> {
  const base = Array.isArray(p.base_evidence)
    ? p.base_evidence.filter((v): v is string => typeof v === "string")
    : [];
  const exitCode = numFact(p.exit_code);
  const signalNumber = numFact(p.signal_number);
  const errorLineState =
    typeof p.error_line_state === "string" ? p.error_line_state : "unknown";

  if (p.spawn_error_present === true) {
    return verdict(true, "certain", "spawn_failed",
      [...base, "spawn_error"], ["spawn_check"]);
  }
  if (p.planned === true) {
    return verdict(true, "certain", "planned",
      [...base, "planned"], []);
  }
  if (p.death_kind === "clean_exit" || equalsNumber(exitCode, 0)) {
    return verdict(true, "certain", "clean_exit", base, []);
  }
  if (present(signalNumber)) {
    const sigkill = typeof p.sigkill_value === "number" ? p.sigkill_value : 9;
    const sigterm = typeof p.sigterm_value === "number" ? p.sigterm_value : 15;
    if (equalsNumber(signalNumber, sigkill)) {
      if (p.killed_by_present === true) {
        return verdict(true, "certain", "sigkill_known",
          [...base, "killed_by"], []);
      }
      const rss = rssNearLimit(numFact(p.rss_peak_kb), numFact(p.rss_limit_kb));
      if (rss.state === "error") return { ...rss };
      if (rss.state === "near") {
        return verdict(true, "probable", "sigkill_oom",
          [...base, "oom_no_killer"], ["oom_dmesg"]);
      }
      return verdict(true, "certain", "sigkill_unknown",
        [...base, "killer_unknown"], ["sigkill_sender", "sigkill_dmesg"]);
    }
    if (typeof p.sigbus_value !== "number") {
      // Deleted Python evaluated signal.SIGBUS here;
      // on platforms without it that raised
      // AttributeError at exactly this position.
      return { state: "error", error: "sigbus_attr_missing" };
    }
    if (equalsNumber(signalNumber, p.sigbus_value)) {
      return verdict(true, "probable", "sigbus",
        [...base, "sigbus_signature"], ["quota_check", "log_check"]);
    }
    if (equalsNumber(signalNumber, sigterm)) {
      const known = p.killed_by_present === true;
      return verdict(true, "certain",
        known ? "sigterm_known" : "sigterm_unknown",
        [...base, "killed_by_or_unknown"],
        known ? [] : ["sigterm_sender"]);
    }
    if (errorLineState === "unknown") return { need_error_line: true };
    if (errorLineState === "present") {
      return verdict(true, "probable", "signal_error",
        [...base, "last_log_error"], []);
    }
    return verdict(true, "certain", "signal_plain", base, []);
  }
  if (present(exitCode)) {
    if (errorLineState === "unknown") return { need_error_line: true };
    if (errorLineState === "present") {
      return verdict(true, "probable", "exit_error",
        [...base, "exit_code", "last_log_error"], []);
    }
    return verdict(false, "unknown", "exit_no_evidence",
      [...base, "exit_code", "log_no_error"],
      ["inspect_log", "reproduce"]);
  }
  const rss = rssNearLimit(numFact(p.rss_peak_kb), numFact(p.rss_limit_kb));
  if (rss.state === "error") return { ...rss };
  if (rss.state === "near") {
    return verdict(true, "probable", "vanished_oom",
      [...base, "no_exit_status"], ["oom_dmesg"]);
  }
  return verdict(false, "unknown", "vanished_unknown", base,
    ["vanished_dmesg", "vanished_heartbeat", "vanished_reboot"]);
}

function deriveKindVerdict(p: Obj): Record<string, unknown> {
  if (p.spawn_error_present === true) return { kind: "spawn_failed" };
  if (p.planned === true) return { kind: "planned_restart" };
  if (equalsNumber(numFact(p.exit_code), 0)) return { kind: "clean_exit" };
  if (p.signal_present === true) return { kind: "signal" };
  if (present(numFact(p.exit_code))) return { kind: "exit_nonzero" };
  return { kind: "vanished" };
}

export interface DeathDiagnosisRequest {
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

export function dispatchDeathDiagnosis(
  request: DeathDiagnosisRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.death_diagnosis_space_id);
  switch (request.method) {
    case "diagnose":
      return diagnoseVerdict(params);
    case "derive_kind":
      return deriveKindVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown death diagnosis method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DeathDiagnosisRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDeathDiagnosis(request),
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
