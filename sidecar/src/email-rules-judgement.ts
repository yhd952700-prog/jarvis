// Email rules judgement core: the deterministic
// verdicts behind src/ai/email_rules.py -- the
// auto-processing enable switch, mailbox status
// variant, rule from_dict defaults, rule-file load
// selection, add-rule id/action/regex gates,
// match_rule AND-condition verdict, first-match
// summary status and plan-step variant, seen-id
// load selection and cap, and the Gmail poll
// double gate with per-message skip verdict and
// final counts, all in the old check order. The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python probes staged in the
// old order, extracting typed facts only:
// candidate-equality booleans, presence/truthiness
// flags, containment and regex-search booleans,
// shape codes and counts. Sender/subject/body/
// snippet text, rule names and patterns, message
// ids and summaries never cross IPC and are
// refilled locally; substring/regex search, JSON
// parsing, file IO, the Gmail client, the plan
// store, the summarizer call and uuid stay Python
// probe work. Matched mail only ever creates a
// draft plan awaiting approval; nothing here
// executes or replies. A core outage fails
// closed: no verdict is fabricated.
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
// Python str/strip/lower/substring/regex probes
// stay Python; only their typed facts enter IPC.
// Narrowing registered: bounded plain records
// (rule/seen lists capped at 100000 rows),
// otherwise the core refuses (bad_facts) instead
// of guessing. Quirks preserved: a rule with no
// conditions never matches, a broken subject
// regex reads as no-match (not an error) at match
// time but is rejected at add time, the first
// matching rule wins, a missing summarizer is
// reported unavailable_no_model rather than a
// fabricated summary, a corrupt rules/seen file
// reads as empty, and seen ids keep only the
// last 500.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: calls travel under the
// global_legacy envelope (email rules are an
// owner-level legacy surface with no Space
// binding); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class EmailRulesCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "EmailRulesCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new EmailRulesCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Fact = Record<string, unknown>;

const MAX_ROWS = 100000;
const SEEN_CAP = 500;

function asObj(value: unknown): Fact {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Fact)
    : {};
}

function boolFact(fact: Fact, key: string): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `email rules fact ${key} is not a boolean`);
  }
  return value;
}

function intFact(fact: Fact, key: string): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `email rules fact ${key} is not an integer`);
  }
  return value;
}

function boolArrayFact(
  value: unknown, key: string, max: number,
): boolean[] {
  if (!Array.isArray(value) || value.length > max
      || value.some((item) => typeof item !== "boolean")) {
    return fail(
      "bad_facts", `email rules fact ${key} is not booleans`);
  }
  return value as boolean[];
}

function replayVerdict(params: Fact): Verdict | null {
  if (params.ref === undefined) return null;
  const ref = intFact(params, "ref");
  if (ref < 0) {
    return fail("bad_facts", "email rules ref is negative");
  }
  return { action: "replay", ref };
}

function enabledFrom(matches: boolean[]): boolean {
  if (matches.length !== 4) {
    return fail("bad_facts", "email rules enabled matches shape");
  }
  return matches.some((match) => match);
}

function judgeEnabled(params: Fact): Verdict {
  const replay = replayVerdict(params);
  if (replay) return replay;
  return {
    action: "ok",
    enabled: enabledFrom(
      boolArrayFact(params.matches, "matches", 4)),
  };
}

function judgeMailbox(params: Fact): Verdict {
  const replay = replayVerdict(params);
  if (replay) return replay;
  const connected = boolFact(params, "connected");
  const first = enabledFrom(
    boolArrayFact(params.matches, "matches", 4));
  if (!connected) {
    return {
      action: "ok", variant: "not_connected",
      rules_enabled: first,
    };
  }
  const second = enabledFrom(
    boolArrayFact(params.matches2, "matches2", 4));
  return {
    action: "ok",
    variant: first ? "connected_on" : "connected_off",
    rules_enabled: second,
  };
}

// Rows arrive in old field order: id, name,
// sender_contains, subject_contains,
// subject_regex, body_contains, action, enabled.
// A row with a ref replays that probe error; the
// earliest ref wins, exactly as the sequential
// Python conversions raised.
function judgeFromDict(params: Fact): Verdict {
  const rows = params.rows;
  if (!Array.isArray(rows) || rows.length !== 8) {
    return fail("bad_facts", "email rules from_dict rows shape");
  }
  const sources: string[] = [];
  for (let index = 0; index < rows.length; index += 1) {
    const row = asObj(rows[index]);
    const replay = replayVerdict(row);
    if (replay) return replay;
    if (index === 7) {
      sources.push("value");
    } else if (boolFact(row, "truthy")) {
      sources.push("value");
    } else {
      sources.push(index === 6 ? "default" : "empty");
    }
  }
  return { action: "ok", sources };
}

// Shape codes probed in Python, in old order:
// 0 read/JSON failure, 1 payload not a list,
// 2 payload list with per-row dict flags.
function judgeLoadRules(params: Fact): Verdict {
  const shape = intFact(params, "shape");
  if (shape === 0 || shape === 1) {
    return { action: "ok", include: [] };
  }
  if (shape !== 2) {
    return fail("bad_facts", "email rules load shape mismatch");
  }
  const flags = boolArrayFact(params.is_dict, "is_dict", MAX_ROWS);
  const include: number[] = [];
  flags.forEach((flag, index) => {
    if (flag) include.push(index);
  });
  return { action: "ok", include };
}

function judgeAddId(params: Fact): Verdict {
  const replay = replayVerdict(params);
  if (replay) return replay;
  return {
    action: "ok",
    generate: !boolFact(params, "id_present"),
  };
}

function judgeAddAction(params: Fact): Verdict {
  const replay = replayVerdict(params);
  if (replay) return replay;
  const matches = boolArrayFact(params.matches, "matches", 2);
  if (matches.length !== 2) {
    return fail("bad_facts", "email rules action matches shape");
  }
  return matches.some((match) => match)
    ? { action: "ok" } : { action: "raise_action" };
}

function judgeAddRegex(params: Fact): Verdict {
  const replay = replayVerdict(params);
  if (replay) return replay;
  return { action: "ok", compile: boolFact(params, "present") };
}

// Conditions arrive in old probe order (sender,
// subject, subject regex, body); probing stops
// at the first failure or error exactly as the
// Python short-circuit did, so the array may be
// shorter than four.
function judgeMatch(params: Fact): Verdict {
  const replay = replayVerdict(params);
  if (replay) return replay;
  if (!boolFact(params, "enabled")) {
    return { action: "ok", matched: false };
  }
  const rows = params.conditions;
  if (!Array.isArray(rows) || rows.length > 4) {
    return fail("bad_facts", "email rules conditions shape");
  }
  let conditions = 0;
  for (const item of rows) {
    const row = asObj(item);
    if (!boolFact(row, "present")) continue;
    conditions += 1;
    if (!boolFact(row, "contained")) {
      return { action: "ok", matched: false };
    }
  }
  return { action: "ok", matched: conditions > 0 };
}

function judgeProcessNone(): Verdict {
  return {
    action: "ok", matched: false,
    summary_status: "not_applicable",
  };
}

// Summary states probed in Python: 0 summarizer
// absent, 1 non-empty stripped text, 2 empty
// stripped text, 3 summarizer raised.
function judgeProcessSummary(params: Fact): Verdict {
  const replay = replayVerdict(params);
  if (replay) return replay;
  if (!boolFact(params, "needs_summary")) {
    return {
      action: "ok", summary_status: "not_requested",
      step_variant: "follow_up", goal_suffix: "none",
    };
  }
  switch (intFact(params, "summary_state")) {
    case 0:
      return {
        action: "ok", summary_status: "unavailable_no_model",
        step_variant: "wait_model", goal_suffix: "pending",
      };
    case 1:
      return {
        action: "ok", summary_status: "ready",
        step_variant: "follow_up", goal_suffix: "summary",
      };
    case 2:
      return {
        action: "ok", summary_status: "failed_empty",
        step_variant: "follow_up", goal_suffix: "none",
      };
    case 3:
      return {
        action: "ok", summary_status: "failed",
        step_variant: "follow_up", goal_suffix: "none",
      };
    default:
      return fail(
        "bad_facts", "email rules summary state mismatch");
  }
}

// Shape codes: 0 read/JSON failure, 1 payload
// not a list, 2 payload list of count ids.
function judgeSeenLoad(params: Fact): Verdict {
  const shape = intFact(params, "shape");
  if (shape === 0 || shape === 1) {
    return { action: "ok", count: 0 };
  }
  if (shape !== 2) {
    return fail("bad_facts", "email rules seen shape mismatch");
  }
  const count = intFact(params, "count");
  if (count < 0 || count > MAX_ROWS) {
    return fail("bad_facts", "email rules seen count mismatch");
  }
  return { action: "ok", count };
}

function judgeSeenSave(params: Fact): Verdict {
  const count = intFact(params, "count");
  if (count < 0) {
    return fail("bad_facts", "email rules seen count negative");
  }
  return { action: "ok", start: Math.max(0, count - SEEN_CAP) };
}

function judgePollGate(params: Fact): Verdict {
  const replay = replayVerdict(params);
  if (replay) return replay;
  if (!boolFact(params, "enabled")) {
    return { action: "ok", ran: false, reason: "disabled" };
  }
  if (!boolFact(params, "configured")) {
    return { action: "ok", ran: false, reason: "not_configured" };
  }
  return { action: "ok", ran: true, reason: "run" };
}

function judgePollMessage(params: Fact): Verdict {
  const replay = replayVerdict(params);
  if (replay) return replay;
  const skip = !boolFact(params, "id_present")
    || boolFact(params, "in_seen");
  return { action: "ok", skip };
}

function judgePollDone(params: Fact): Verdict {
  const fetched = intFact(params, "fetched");
  const processed = intFact(params, "processed");
  const matched = intFact(params, "matched");
  if (fetched < 0 || processed < 0 || matched < 0
      || processed > fetched || matched > processed) {
    return fail("bad_facts", "email rules poll counts mismatch");
  }
  return {
    action: "ok", fetched, processed, matched,
    save_seen: processed > 0,
  };
}

function judge(method: string, params: Fact): Verdict {
  if (method !== "email_rules") {
    return fail(
      "unknown_method",
      `unknown email rules method: ${method}`);
  }
  switch (params.phase) {
    case "enabled": return judgeEnabled(params);
    case "mailbox": return judgeMailbox(params);
    case "from_dict": return judgeFromDict(params);
    case "load_rules": return judgeLoadRules(params);
    case "add_id": return judgeAddId(params);
    case "add_action": return judgeAddAction(params);
    case "add_regex": return judgeAddRegex(params);
    case "match": return judgeMatch(params);
    case "process_none": return judgeProcessNone();
    case "process_summary": return judgeProcessSummary(params);
    case "seen_load": return judgeSeenLoad(params);
    case "seen_save": return judgeSeenSave(params);
    case "poll_gate": return judgePollGate(params);
    case "poll_message": return judgePollMessage(params);
    case "poll_done": return judgePollDone(params);
    default:
      return fail(
        "unknown_phase",
        `unknown email rules phase: ${String(params.phase)}`);
  }
}

export interface EmailRulesRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail(
      "space_mismatch",
      "payload space does not match envelope space");
  }
}

export function dispatchEmailRules(
  request: EmailRulesRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.email_rules_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as EmailRulesRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchEmailRules(request),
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
