// Bot probation / graduated-authority judgement core: a new Bot
// starts on probation (level 0, every action needs approval and
// high-risk actions are unavailable), moves to supervised (level 1,
// only high-risk actions need approval) after a streak of approved
// actions, then promoted (level 2, no probation gate); any rejection
// zeroes the streak, a manual demotion zeroes it too, and a legacy
// record (missing/corrupt) reads as promoted so upgrades never
// change an existing Bot's authority. Deterministic judgement only:
// this core stores nothing -- Python keeps the Bot record (the
// probation field on the employee/workbench record), the approval
// workflow submit/decide, pending bookkeeping, history events,
// audit and persistence as single truth and applies the verdict.
// Only judgement facts cross IPC (state, counters, action kind/risk
// enums, pending entry statuses); the bot key, action summary,
// approver and decision reason never cross.
//
// Upstream provenance: approval decision/validator form after
// Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/approval.ts and
// packages/db/src/schema/approvals.ts. Directory-level licence:
// packages/shared and packages/db package.json declare
// "license": "MIT", covered by the repository root LICENSE (MIT);
// no upstream root NOTICE, and no enterprise/ee/AGPL/BSL/SSPL code
// in these paths. See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/ai/probation.py):
// - The three states, levels, required streak, high-risk kinds,
//   decision/reason texts and counter transitions are JARVIS's own
//   judgement, moved here verbatim so probation judgement has ONE
//   authority; the Python copy is deleted.
// - Python value semantics are kept for JSON-crossing values:
//   truthiness, str() conversion, int(x or 0) counter parsing
//   (including string counters and the exact int() error texts),
//   and Python equality for status membership. Integer-valued
//   floats are indistinguishable from ints after JSON parsing.
// - The decide/set-state/authorize verdicts are computed BEFORE
//   Python mutates the approval workflow or the record, so an
//   unavailable core fails closed with nothing half-decided; the
//   former Python order (workflow first, counters after) reached
//   the same outcomes on every success/refusal path.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space. Probation
//   records carry no Space of their own (Space isolation lives in
//   the approval workflow layer), so calls travel under the
//   global_legacy bucket, which grants nothing. Sidecar
//   unavailable fails closed in Python: no action is allowed, no
//   approval is submitted or counted, and no Bot is created
//   without its probation record.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class ProbationGateError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "ProbationGateError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new ProbationGateError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

// Python truthiness for JSON values.
function pyTruthy(value: unknown): boolean {
  if (value === null || value === undefined) return false;
  if (typeof value === "boolean") return value;
  if (typeof value === "number") return value !== 0 && !Number.isNaN(value);
  if (typeof value === "string") return value.length > 0;
  if (Array.isArray(value)) return value.length > 0;
  if (typeof value === "object") return Object.keys(value).length > 0;
  return true;
}

// Python == for JSON values (True == 1, 1.0 == 1, deep list/dict).
function pyEqual(a: unknown, b: unknown): boolean {
  const aNum =
    typeof a === "number" ? a : typeof a === "boolean" ? (a ? 1 : 0) : null;
  const bNum =
    typeof b === "number" ? b : typeof b === "boolean" ? (b ? 1 : 0) : null;
  if (aNum !== null || bNum !== null) return aNum !== null && aNum === bNum;
  if (Array.isArray(a) || Array.isArray(b)) {
    return (
      Array.isArray(a) &&
      Array.isArray(b) &&
      a.length === b.length &&
      a.every((item, index) => pyEqual(item, b[index]))
    );
  }
  if (typeof a === "object" && a !== null &&
      typeof b === "object" && b !== null) {
    const aKeys = Object.keys(a as Obj);
    const bKeys = Object.keys(b as Obj);
    return (
      aKeys.length === bKeys.length &&
      aKeys.every(
        (key) =>
          Object.prototype.hasOwnProperty.call(b, key) &&
          pyEqual((a as Obj)[key], (b as Obj)[key]),
      )
    );
  }
  return a === b;
}

function pyFloatStr(value: number): string {
  if (Number.isNaN(value)) return "nan";
  if (!Number.isFinite(value)) return value > 0 ? "inf" : "-inf";
  if (value === 0) return Object.is(value, -0) ? "-0.0" : "0.0";
  const sign = value < 0 ? "-" : "";
  const expForm = Math.abs(value).toExponential();
  const [mantissaRaw, expRaw] = expForm.split("e");
  const exponent = Number.parseInt(expRaw, 10);
  const digits = mantissaRaw.replace(".", "").replace(/0+$/, "") || "0";
  if (exponent < -4 || exponent >= 16) {
    const mantissa =
      digits.length > 1 ? `${digits[0]}.${digits.slice(1)}` : digits;
    const expSign = exponent < 0 ? "-" : "+";
    const expText = String(Math.abs(exponent)).padStart(2, "0");
    return `${sign}${mantissa}e${expSign}${expText}`;
  }
  if (exponent >= 0) {
    const intPart = digits.padEnd(exponent + 1, "0").slice(0, exponent + 1);
    const fracPart = digits.slice(exponent + 1);
    return `${sign}${intPart}.${fracPart || "0"}`;
  }
  return `${sign}0.${"0".repeat(-exponent - 1)}${digits}`;
}

function pyReprString(value: string): string {
  const quote = value.includes("'") && !value.includes('"') ? '"' : "'";
  let out = quote;
  for (const ch of value) {
    const code = ch.codePointAt(0) ?? 0;
    if (ch === "\\") out += "\\\\";
    else if (ch === quote) out += `\\${quote}`;
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else if (code < 0x20 || code === 0x7f)
      out += `\\x${code.toString(16).padStart(2, "0")}`;
    else out += ch;
  }
  return out + quote;
}

function pyRepr(value: unknown): string {
  if (typeof value === "string") return pyReprString(value);
  return pyStr(value);
}

// Python str() for JSON values.
function pyStr(value: unknown): string {
  if (value === null || value === undefined) return "None";
  if (typeof value === "boolean") return value ? "True" : "False";
  if (typeof value === "string") return value;
  if (typeof value === "number") {
    return Number.isInteger(value) ? String(value) : pyFloatStr(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map((item) => pyRepr(item)).join(", ")}]`;
  }
  if (typeof value === "object") {
    const entries = Object.entries(value as Obj).map(
      ([key, item]) => `${pyReprString(key)}: ${pyRepr(item)}`,
    );
    return `{${entries.join(", ")}}`;
  }
  return String(value);
}

// Python str.strip() whitespace set (str.isspace), not JS trim's.
const PY_SPACE =
  "[\\t\\n\\v\\f\\r \\u001c-\\u001f\\u0085\\u00a0\\u1680\\u2000-\\u200a" +
  "\\u2028\\u2029\\u202f\\u205f\\u3000]";
const PY_STRIP_RE = new RegExp(`^${PY_SPACE}+|${PY_SPACE}+$`, "g");

function pyStrip(value: string): string {
  return value.replace(PY_STRIP_RE, "");
}

// str(value or "") then .strip().lower(), the classify normal form.
function normToken(value: unknown): string {
  const text = pyTruthy(value) ? pyStr(value) : "";
  return pyStrip(text).toLowerCase();
}

const DECIMAL_DIGIT_BASES = [
  0x0030, 0x0660, 0x06f0, 0x07c0, 0x0966, 0x09e6, 0x0a66, 0x0ae6,
  0x0b66, 0x0be6, 0x0c66, 0x0ce6, 0x0d66, 0x0de6, 0x0e50, 0x0ed0,
  0x0f20, 0x1040, 0x1090, 0x17e0, 0x1810, 0x1946, 0x19d0, 0x1a80,
  0x1a90, 0x1b50, 0x1bb0, 0x1c40, 0x1c50, 0xa620, 0xa8d0, 0xa900,
  0xa9d0, 0xa9f0, 0xaa50, 0xabf0, 0xff10,
];

function decimalDigit(ch: string): number | null {
  const code = ch.codePointAt(0) ?? -1;
  for (const base of DECIMAL_DIGIT_BASES) {
    if (code >= base && code <= base + 9) return code - base;
  }
  return null;
}

// Python int(value or 0) for JSON values, exact error texts.
function pyIntOrZero(value: unknown): number {
  if (!pyTruthy(value)) return 0;
  if (typeof value === "boolean") return 1;
  if (typeof value === "number") return Math.trunc(value);
  if (typeof value === "string") {
    const text = pyStrip(value);
    let rest = text;
    let sign = 1;
    if (rest.startsWith("+") || rest.startsWith("-")) {
      sign = rest.startsWith("-") ? -1 : 1;
      rest = rest.slice(1);
    }
    const chars = [...rest];
    let digits = "";
    let ok = chars.length > 0;
    for (let i = 0; i < chars.length && ok; i += 1) {
      const ch = chars[i];
      if (ch === "_") {
        // Single underscores between digits only.
        if (i === 0 || i === chars.length - 1 || chars[i - 1] === "_") {
          ok = false;
        }
        continue;
      }
      const digit = decimalDigit(ch);
      if (digit === null) ok = false;
      else digits += String(digit);
    }
    if (!ok || digits.length === 0) {
      fail(
        "counter_value",
        `invalid literal for int() with base 10: ${pyReprString(value)}`,
      );
    }
    return sign * Number(BigInt(digits));
  }
  const typeName = Array.isArray(value) ? "list" : "dict";
  return fail(
    "counter_type",
    "int() argument must be a string, a bytes-like object or a " +
      `real number, not '${typeName}'`,
  );
}

// Python float(value) for the new-record timestamp.
function pyFloat(value: unknown): number {
  if (typeof value === "boolean") return value ? 1 : 0;
  if (typeof value === "number") return value;
  if (typeof value === "string") {
    const text = pyStrip(value).replace(/_/g, "");
    if (/^[+-]?(inf(inity)?|nan)$/i.test(text)) {
      return /nan/i.test(text)
        ? Number.NaN
        : text.startsWith("-")
          ? Number.NEGATIVE_INFINITY
          : Number.POSITIVE_INFINITY;
    }
    const parsed = Number(text);
    if (text === "" || Number.isNaN(parsed)) {
      fail(
        "timestamp_value",
        `could not convert string to float: ${pyReprString(value)}`,
      );
    }
    return parsed;
  }
  const typeName =
    value === null || value === undefined
      ? "NoneType"
      : Array.isArray(value)
        ? "list"
        : "dict";
  return fail(
    "timestamp_type",
    `float() argument must be a string or a real number, not '${typeName}'`,
  );
}

const STATE_PROBATION = "probation";
const STATE_SUPERVISED = "supervised";
const STATE_PROMOTED = "promoted";
const LEVELS: Record<string, number> = {
  [STATE_PROBATION]: 0,
  [STATE_SUPERVISED]: 1,
  [STATE_PROMOTED]: 2,
};
const REQUIRED_STREAK = 5;
const HIGH_RISK_KINDS = new Set([
  "send",
  "send_external",
  "external_send",
  "publish",
  "delete",
  "delete_file",
  "payment",
  "pay",
  "host_command",
  "computer_control",
  "credential",
]);
const HIGH_RISK_LEVELS = new Set(["high", "critical"]);
const HISTORY_LIMIT = 100;

function legacyRecord(): Obj {
  return {
    state: STATE_PROMOTED,
    origin: "legacy",
    approved_streak: 0,
    total_approved: 0,
    total_rejected: 0,
    pending_keep: false,
    history_keep: false,
    legacy: true,
    created_at: null,
    updated_at: null,
  };
}

// Normalise judgement over the scalar facts Python extracts from a
// raw probation field. pending/history bodies stay in Python; the
// keep flags say whether the raw bodies survive normalisation.
function judgeNormalize(params: Obj): Obj {
  if (!pyTruthy(params.present)) return legacyRecord();
  const state = pyTruthy(params.state) ? pyStr(params.state) : "";
  if (!(state in LEVELS)) return legacyRecord();
  // Counter evaluation order matches the deleted Python dict literal:
  // approved_streak, total_rejected, total_approved.
  const approvedStreak = pyIntOrZero(params.approved_streak);
  const totalRejected = pyIntOrZero(params.total_rejected);
  const totalApproved = pyIntOrZero(params.total_approved);
  return {
    state,
    origin: pyTruthy(params.origin) ? pyStr(params.origin) : "created",
    approved_streak: approvedStreak,
    total_approved: totalApproved,
    total_rejected: totalRejected,
    pending_keep: pyTruthy(params.pending_is_dict),
    history_keep: pyTruthy(params.history_is_list),
    legacy: false,
    created_at: params.created_at ?? null,
    updated_at: params.updated_at ?? null,
  };
}

function judgeNewRecord(params: Obj): Obj {
  const ts = pyFloat(params.now);
  const origin = pyTruthy(params.origin) ? pyStr(params.origin) : "created";
  return {
    record: {
      state: STATE_PROBATION,
      origin,
      approved_streak: 0,
      total_approved: 0,
      total_rejected: 0,
      pending: {},
      history: [{ event: "entered_probation", at: ts, origin }],
      created_at: ts,
      updated_at: ts,
    },
  };
}

function judgeLegacyRecord(): Obj {
  return {
    record: {
      state: STATE_PROMOTED,
      origin: "legacy",
      approved_streak: 0,
      total_approved: 0,
      total_rejected: 0,
      pending: {},
      history: [],
      created_at: null,
      updated_at: null,
    },
  };
}

function classifyRisk(params: Obj): string {
  if (!pyTruthy(params.action_is_dict)) return "normal";
  if (HIGH_RISK_LEVELS.has(normToken(params.risk))) return "high";
  if (HIGH_RISK_KINDS.has(normToken(params.kind))) return "high";
  return "normal";
}

// History trim judgement: how many oldest events an append drops.
// history_length < 0 means the stored history is not a list, which
// the deleted Python crashed on at append time; refuse up front.
function historyDrop(params: Obj, appends: number): number[] {
  const length = params.history_length;
  if (typeof length !== "number" || length < 0) {
    fail(
      "history_type",
      `'${pyStr(params.history_type ?? "NoneType")}' object has no ` +
        "attribute 'append'",
    );
  }
  const drops: number[] = [];
  let current = length;
  for (let i = 0; i < appends; i += 1) {
    const drop = Math.max(0, current + 1 - HISTORY_LIMIT);
    drops.push(drop);
    current = current + 1 - drop;
  }
  return drops;
}

function judgeAuthorize(params: Obj): Obj {
  const state = pyTruthy(params.state) ? pyStr(params.state) : STATE_PROMOTED;
  const level = LEVELS[state] ?? 2;
  const risk = classifyRisk(params);
  if (level >= 2) {
    return { decision: "allow", reason: "promoted", risk };
  }
  if (risk === "high" && level === 0) {
    return {
      decision: "deny",
      reason: "high_risk_unavailable_on_probation",
      risk,
      history_drop: historyDrop(params, 1)[0],
    };
  }
  if (risk === "high" || level === 0) {
    return {
      decision: "needs_approval",
      reason:
        level === 0
          ? "probation_requires_approval"
          : "high_risk_requires_approval",
      risk,
      risk_level: risk === "high" ? "HIGH" : "MEDIUM",
      history_drop: historyDrop(params, 1)[0],
    };
  }
  return { decision: "allow", reason: "supervised_normal_action", risk };
}

function judgeDecide(params: Obj): Obj {
  const approved = pyTruthy(params.approved);
  let state = pyTruthy(params.state) ? pyStr(params.state) : STATE_PROMOTED;
  let approvedStreak: number;
  let totalApproved = params.total_approved ?? null;
  let totalRejected = params.total_rejected ?? null;
  let promotedTo: string | null = null;
  const fromState = state;
  if (approved) {
    totalApproved = pyIntOrZero(params.total_approved) + 1;
    approvedStreak = pyIntOrZero(params.approved_streak) + 1;
    if (
      (state === STATE_PROBATION || state === STATE_SUPERVISED) &&
      approvedStreak >= REQUIRED_STREAK
    ) {
      promotedTo = state === STATE_PROBATION ? STATE_SUPERVISED : STATE_PROMOTED;
      state = promotedTo;
      approvedStreak = 0;
    }
  } else {
    totalRejected = pyIntOrZero(params.total_rejected) + 1;
    approvedStreak = 0;
  }
  const appends = promotedTo !== null ? 2 : 1;
  return {
    state,
    from_state: fromState,
    approved_streak: approvedStreak,
    total_approved: totalApproved,
    total_rejected: totalRejected,
    promoted_to: promotedTo,
    history_drops: historyDrop(params, appends),
  };
}

function judgeSetState(params: Obj): Obj {
  const target = params.target;
  if (typeof target !== "string" || !(target in LEVELS)) {
    fail("unknown_state", `unknown probation state: ${pyStr(target ?? null)}`);
  }
  const old = pyTruthy(params.state) ? pyStr(params.state) : STATE_PROMOTED;
  const downgrade = LEVELS[target] < (LEVELS[old] ?? 2);
  return {
    state: target,
    old_state: old,
    approved_streak: downgrade ? 0 : (params.approved_streak ?? null),
    streak_reset: downgrade,
    audit_outcome: target === STATE_PROMOTED ? "allow" : "deny",
    history_drop: historyDrop(params, 1)[0],
  };
}

function judgeStateView(params: Obj): Obj {
  const record = judgeNormalize(params);
  const statuses = Array.isArray(params.pending_statuses)
    ? params.pending_statuses
    : [];
  const openPending = record.pending_keep
    ? statuses.filter((status) => pyEqual(status, "pending")).length
    : 0;
  return {
    ...record,
    level: LEVELS[record.state as string],
    required_streak: REQUIRED_STREAK,
    pending_approvals: openPending,
  };
}

function judgeDispatch(params: Obj): Obj {
  const record = judgeNormalize(params);
  const state = record.state as string;
  if (state === STATE_PROMOTED) {
    return { ...record, allowed: true, reason: "promoted", action: "none" };
  }
  if (state === STATE_SUPERVISED) {
    return {
      ...record,
      allowed: true,
      reason: "supervised_normal_action",
      action: "none",
    };
  }
  if (pyTruthy(params.has_approval_id)) {
    const valid =
      pyTruthy(params.entry_is_dict) &&
      pyEqual(params.entry_status ?? null, "approved") &&
      !pyTruthy(params.entry_consumed) &&
      pyEqual(params.workflow_status ?? null, "approved");
    if (valid) {
      return {
        ...record,
        allowed: true,
        reason: "approved_dispatch",
        action: "consume",
      };
    }
    return {
      ...record,
      allowed: false,
      reason: "approval_not_valid",
      action: "invalid",
    };
  }
  // Task execution is a normal action; on probation it needs
  // approval (the authorize judgement for that fixed action).
  const verdict = judgeAuthorize({
    state,
    action_is_dict: true,
    kind: "task_execute",
    risk: "medium",
    history_length: params.history_length,
    history_type: params.history_type,
  });
  return {
    ...record,
    allowed: false,
    reason: verdict.reason,
    action: "submit",
    risk: verdict.risk,
    risk_level: verdict.risk_level,
    history_drop: verdict.history_drop,
  };
}

function judgeExecute(params: Obj): Obj {
  if (!pyTruthy(params.entry_is_dict)) {
    return { allowed: false, reason: "unknown_approval" };
  }
  if (!pyEqual(params.entry_status ?? null, "approved")) {
    return {
      allowed: false,
      reason: `approval_${pyStr(params.entry_status ?? null)}`,
    };
  }
  if (pyTruthy(params.entry_consumed)) {
    return { allowed: false, reason: "approval_already_consumed" };
  }
  if (!pyEqual(params.workflow_status ?? null, "approved")) {
    return { allowed: false, reason: "approval_not_approved" };
  }
  return { allowed: true, reason: "approved" };
}

export interface ProbationGateRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Obj;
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

export function dispatchProbationGate(
  request: ProbationGateRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.probation_space_id);
  switch (request.method) {
    case "new_record":
      return judgeNewRecord(params);
    case "legacy_record":
      return judgeLegacyRecord();
    case "normalize":
      return judgeNormalize(params);
    case "classify":
      return { risk: classifyRisk(params) };
    case "authorize":
      return judgeAuthorize(params);
    case "decide":
      return judgeDecide(params);
    case "set_state":
      return judgeSetState(params);
    case "state_view":
      return judgeStateView(params);
    case "dispatch":
      return judgeDispatch(params);
    case "execute":
      return judgeExecute(params);
    case "required_streak":
      return { required_streak: REQUIRED_STREAK };
    default:
      return fail(
        "unknown_method",
        `unknown probation gate method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ProbationGateRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchProbationGate(request) }),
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
