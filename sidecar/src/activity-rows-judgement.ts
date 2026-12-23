// Activity rows judgement core: the deterministic
// verdicts behind
// src/integrations/openmausbot/activity.py --
// tool label derivation (builtin table first,
// humanised fallback), toolkit display names,
// ActivityRow outcome validation and conditional
// slot order, and employee activity rows (offline
// when no real event, task status -> outcome
// mapping, collaboration row, seq clamped at
// zero). The former Python judgement is deleted;
// this core is the ONE authority. It stores
// nothing and reads nothing -- Python keeps the
// probes staged in the old order (snapshot
// attribute probes, task dict extraction, status
// membership, request/summary extraction, then
// label/seq/last-event probes) and extracts typed
// facts only: truthiness/membership booleans,
// per-character classes for humanise, matched
// enum text for builtin/toolkit/status hits, and
// seq decimal text. Bot/thread/request ids,
// timestamps, labels, summaries and exception
// text never cross IPC and are refilled locally
// by slot. A core outage fails closed: no
// activity verdict is fabricated (the bots-list
// caller already degrades a failed read to an
// honest offline row).
//
// Upstream provenance: OpenMausBot (Apache-2.0,
// commit a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11)
// packages/phone-protocol/src/activity.ts
// (ActivityRow / ActivityOutcome) and
// server/activity.ts (BUILTIN_LABELS, humanize,
// toolkitName). The judgement returns to its
// upstream language; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. No
// enterprise/ee paths.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): rows are built only from real
// avatar-engine events -- no event, no row; an
// employee with no runtime event is offline with
// empty rows; Space filtering happens in the
// caller before this core is invoked. Quirks
// preserved: unknown task status reads running,
// humanize of an all-underscore/blank string
// returns the original text, toolkit fallback is
// probed even on a table hit, and seq is clamped
// at zero. Registered narrowing: seq decimal
// text extraction probes str(int), which legacy
// did not; an exotic int subclass __str__ side
// effect is not reproduced. Humanise character
// classes are probed locally (underscore /
// [a-z0-9] / [A-Z] / Python regex whitespace);
// the spacing plan is judged here and the
// Unicode lower/capitalise transforms are
// mechanical local refills of that plan.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: the activity surface is
// owner-global and travels under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ActivityRowsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ActivityRowsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ActivityRowsCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `activity rows fact ${key} is not boolean`);
  }
  return value;
}

function nullableBoolFact(
  fact: Record<string, unknown>, key: string,
): boolean | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `activity rows fact ${key} is not boolean`);
  }
  return value;
}

function intTextFact(
  fact: Record<string, unknown>, key: string,
): string {
  const value = fact[key];
  if (typeof value !== "string" || !/^-?\d+$/.test(value)) {
    return fail(
      "bad_facts", `activity rows fact ${key} is not int text`);
  }
  return value;
}

function textFact(
  fact: Record<string, unknown>, key: string,
): string | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "string") {
    return fail(
      "bad_facts", `activity rows fact ${key} is not text`);
  }
  return value;
}

const OUTCOMES = [
  "ran", "failed", "running", "allowed", "denied", "waiting",
];

const BUILTIN_LABELS: Record<string, [string, string]> = {
  Bash: ["activity.tool.ranCommand", "Ran a command"],
  Read: ["activity.tool.readFile", "Read a file"],
  Edit: ["activity.tool.editedFile", "Edited a file"],
  MultiEdit: ["activity.tool.editedFiles", "Edited files"],
  Write: ["activity.tool.wroteFile", "Wrote a file"],
  Glob: ["activity.tool.searchedFiles", "Searched files"],
  Grep: ["activity.tool.searchedFiles", "Searched files"],
  LS: ["activity.tool.listedFolder", "Listed a folder"],
  WebSearch: ["activity.tool.searchedWeb", "Searched the web"],
  WebFetch: ["activity.tool.fetchedPage", "Fetched a page"],
  Skill: ["activity.tool.usedSkill", "Used a skill"],
  Task: ["activity.tool.ranSubagent", "Ran a subagent"],
  Agent: ["activity.tool.ranSubagent", "Ran a subagent"],
  AskUserQuestion: [
    "activity.tool.askedQuestion", "Asked you a question"],
  TodoWrite: ["activity.tool.updatedTasks", "Updated its task list"],
  update_plan: ["activity.tool.updatedTasks", "Updated its task list"],
};

const TOOLKIT_NAMES: Record<string, string> = {
  GMAIL: "Gmail", GITHUB: "GitHub", GOOGLESHEETS: "Google Sheets",
  GOOGLECALENDAR: "Google Calendar", GOOGLEDRIVE: "Google Drive",
  GOOGLEDOCS: "Google Docs", HUBSPOT: "HubSpot",
  LINKEDIN: "LinkedIn", YOUTUBE: "YouTube", TWITTER: "X",
  WHATSAPP: "WhatsApp", ONEDRIVE: "OneDrive",
};

const TASK_OUTCOME: Record<string, string> = {
  running: "running", queued: "waiting", blocked: "waiting",
  completed: "ran", failed: "failed", cancelled: "denied",
};

// Character classes probed by the adapter:
// 0 other, 1 underscore, 2 [a-z0-9], 3 [A-Z],
// 4 Python regex whitespace.
function classesFact(
  fact: Record<string, unknown>, key: string,
): number[] {
  const value = fact[key];
  if (!Array.isArray(value)) {
    return fail("bad_facts", `activity rows fact ${key} is not a list`);
  }
  return value.map((entry, index) => {
    if (typeof entry !== "number" || !Number.isInteger(entry)
        || entry < 0 || entry > 4) {
      return fail(
        "bad_facts", `activity rows class ${index} is malformed`);
    }
    return entry;
  });
}

// Humanise spacing plan: legacy replaces _+ with
// a space, splits [a-z0-9][A-Z] boundaries,
// collapses whitespace runs, strips, lowers and
// capitalises the first character; an empty
// result returns the original text. The plan is
// a list of source indices and -1 space markers
// for the pre-lower spaced string.
function humanizePlan(classes: number[]): Verdict {
  const spaced: number[] = [];
  for (let i = 0; i < classes.length; i += 1) {
    const cls = classes[i];
    if (cls === 1) {
      spaced.push(-1);
      continue;
    }
    if (i > 0 && classes[i - 1] === 2 && cls === 3) {
      spaced.push(-1);
    }
    spaced.push(cls === 4 ? -1 : i);
  }
  const collapsed: number[] = [];
  for (const unit of spaced) {
    if (unit === -1
        && (collapsed.length === 0
            || collapsed[collapsed.length - 1] === -1)) {
      continue;
    }
    collapsed.push(unit);
  }
  while (collapsed.length > 0
      && collapsed[collapsed.length - 1] === -1) {
    collapsed.pop();
  }
  return {
    action: "humanize",
    units: collapsed,
    empty: collapsed.length === 0,
  };
}

function humanizePhase(params: Record<string, unknown>): Verdict {
  return humanizePlan(classesFact(params, "classes"));
}

function toolkitPhase(params: Record<string, unknown>): Verdict {
  const hit = boolFact(params, "hit");
  const slug = textFact(params, "slug");
  if (hit) {
    if (slug === null || !(slug in TOOLKIT_NAMES)) {
      return fail("bad_facts", "toolkit hit without a known slug");
    }
    return { action: "toolkit", kind: "mapped", name: TOOLKIT_NAMES[slug] };
  }
  if (slug !== null) {
    return fail("bad_facts", "toolkit slug sent on a miss");
  }
  return { action: "toolkit", kind: "fallback" };
}

function describePhase(params: Record<string, unknown>): Verdict {
  const hit = boolFact(params, "hit");
  const name = textFact(params, "name");
  if (hit) {
    if (name === null || !(name in BUILTIN_LABELS)) {
      return fail("bad_facts", "builtin hit without a known tool");
    }
    const [labelKey, label] = BUILTIN_LABELS[name];
    return {
      action: "describe", kind: "builtin", label, label_key: labelKey,
    };
  }
  if (name !== null) {
    return fail("bad_facts", "tool name sent on a builtin miss");
  }
  const plan = humanizePlan(classesFact(params, "classes"));
  return { ...plan, action: "describe", kind: "humanize" };
}

function outcomeVerdict(params: Record<string, unknown>): string {
  const raw = params.outcome_matches;
  if (!Array.isArray(raw) || raw.length < 1
      || raw.length > OUTCOMES.length) {
    return fail("bad_facts", "outcome matches malformed");
  }
  const matches = raw.map((value, index) => {
    if (typeof value !== "boolean") {
      return fail("bad_facts", `outcome match ${index} is not boolean`);
    }
    return value;
  });
  const hit = matches.indexOf(true);
  if (hit >= 0 && hit !== matches.length - 1) {
    return fail("bad_facts", "outcome probed past first match");
  }
  if (hit < 0 && matches.length !== OUTCOMES.length) {
    return fail("bad_facts", "outcome probing stopped early");
  }
  return hit >= 0 ? OUTCOMES[hit] : "unknown";
}

function rowPhase(params: Record<string, unknown>): Verdict {
  // Legacy to_dict did not re-probe the outcome;
  // validation lives in row_validate only.
  const slots = ["at", "threadId", "tool", "app", "label", "outcome"];
  const conditional: Array<[string, string]> = [
    ["label_key_truthy", "labelKey"],
    ["app_key_truthy", "appKey"],
    ["turn_id_truthy", "turnId"],
    ["request_id_truthy", "requestId"],
    ["summary_truthy", "summary"],
  ];
  for (const [fact, slot] of conditional) {
    if (boolFact(params, fact)) slots.push(slot);
  }
  return { action: "row", slots };
}

function employeePhase(params: Record<string, unknown>): Verdict {
  const noEvent = boolFact(params, "no_event");
  const seqText = intTextFact(params, "seq_text");
  const seq = seqText.startsWith("-") ? "0" : seqText;
  if (noEvent) {
    const tasks = params.tasks;
    const activity = nullableBoolFact(params, "activity_truthy");
    if ((Array.isArray(tasks) && tasks.length > 0)
        || activity !== null) {
      return fail("bad_facts", "rows probed for an offline employee");
    }
    return {
      action: "employee",
      state_kind: "offline",
      label_kind: "offline",
      seq,
      rows: [],
    };
  }
  const rawTasks = params.tasks;
  if (!Array.isArray(rawTasks)) {
    return fail("bad_facts", "employee tasks malformed");
  }
  const rows: Verdict[] = rawTasks.map((entry, index) => {
    const task = asObj(entry);
    const hit = boolFact(task, "status_hit");
    const status = textFact(task, "status");
    let outcome: string;
    if (hit) {
      if (status === null || !(status in TASK_OUTCOME)) {
        return fail(
          "bad_facts", `task ${index} hit without a known status`);
      }
      outcome = TASK_OUTCOME[status];
    } else {
      if (status !== null) {
        return fail("bad_facts", `task ${index} status sent on a miss`);
      }
      outcome = "running";
    }
    const slots = ["at", "threadId", "tool", "app", "label", "outcome",
      "labelKey"];
    if (boolFact(task, "request_id_truthy")) slots.push("requestId");
    const [labelKey, label] = BUILTIN_LABELS.Task;
    return {
      kind: "task", outcome, slots, label, label_key: labelKey,
    };
  });
  const activity = nullableBoolFact(params, "activity_truthy");
  if (activity === null) {
    return fail("bad_facts", "activity not probed for a live employee");
  }
  if (activity) {
    const slots = ["at", "threadId", "tool", "app", "label", "outcome"];
    if (boolFact(params, "summary_truthy")) slots.push("summary");
    const plan = humanizePlan([2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2]);
    rows.push({
      kind: "activity",
      outcome: "running",
      slots,
      label_units: plan.units,
      label_empty: plan.empty,
    });
  } else if (params.summary_truthy !== null
      && params.summary_truthy !== undefined) {
    return fail("bad_facts", "summary probed without activity");
  }
  return {
    action: "employee",
    state_kind: "snapshot",
    label_kind: "snapshot",
    seq,
    rows,
  };
}

function judge(
  method: string, params: Record<string, unknown>,
): Verdict {
  if (method !== "activity_rows") {
    return fail(
      "unknown_method",
      `unknown activity rows method: ${method}`);
  }
  switch (params.phase) {
    case "humanize":
      return humanizePhase(params);
    case "toolkit":
      return toolkitPhase(params);
    case "describe":
      return describePhase(params);
    case "row_validate":
      return {
        action: "row_validate",
        valid: outcomeVerdict(params) !== "unknown",
      };
    case "row":
      return rowPhase(params);
    case "employee":
      return employeePhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown activity rows phase: ${String(params.phase)}`,
      );
  }
}

export interface ActivityRowsRequest {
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

export function dispatchActivityRows(
  request: ActivityRowsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.activity_rows_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ActivityRowsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchActivityRows(request),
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
