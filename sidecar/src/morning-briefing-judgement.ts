// Morning briefing judgement core: the deterministic
// verdict behind the morning briefing surface
// (src/tasks/briefing.py build_morning_briefing /
// list_template_states / set_template_enabled,
// gateway briefing endpoint, routine morning
// briefing action, kernel-tool template toggles) --
// yesterday routine success/failed counts with
// failed top-5 selection, due-today routine
// selection and ordering, today reminder
// daily/weekly/once selection and ordering,
// calendar section presence, pending-approval
// count/title-suffix presence, per-source degraded
// section order with the empty-day fallback, and
// routine-template matching / state /
// enable-disable outcome. This core stores nothing
// and reads nothing -- Python keeps owner / routine
// name / reminder title / calendar title /
// approval title / error text and passes typed
// facts only (truthiness / equality probe outcomes,
// counts, day-window membership probe outcomes,
// sort-key ranks, source-error markers); original
// text never crosses IPC and is refilled locally.
// Morning briefing is a cold path (one daily or
// user-triggered briefing / template toggle, not
// the approval decision / RBAC / credential
// surface; owner scoping is judged by the callers
// before this surface); a core outage fails closed
// and no briefing verdict is fabricated.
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
// in src/tasks/briefing.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// morning briefing judgement has ONE authority; the
// Python copy is deleted. Quirks preserved: a
// weekly reminder with a valid time on the wrong
// weekday is excluded outright (never falls
// through to its run_at), while a weekly/daily
// reminder with a non-integer time does fall
// through to run_at; failed routines list at most
// five; due/reminder items sort by their rendered
// "HH:MM name" string (sort-key rank facts);
// template matching is action-kind first, then
// match-name only when the template declares one,
// first match wins; disabling a not-created
// template is a no-op outcome, enabling one
// creates then updates. Narrowing registered:
// store reads, timezone/day-bound conversion and
// date parsing, text rendering, and routine
// create/update persistence stay Python data
// plane; only briefing judgement moved.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: judgement travels under the global_legacy
// envelope (the briefing surface is owner-global
// at this seam); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MorningBriefingCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "MorningBriefingCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new MorningBriefingCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function rowsOf(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(asObj) : [];
}

function num(value: unknown): number {
  return typeof value === "number" ? value : 0;
}

function briefingOp(params: Obj): Record<string, unknown> {
  const weekday = num(params.weekday);
  const routinesDegraded = params.routines_error === true;
  let ranOk = 0;
  const failed: Record<string, unknown>[] = [];
  const due: { index: number; rank: number }[] = [];
  if (!routinesDegraded) {
    for (const routine of rowsOf(params.routines)) {
      if (routine.runs_error !== true) {
        for (const run of rowsOf(routine.runs)) {
          if (run.started_is_number !== true) continue;
          if (run.in_yesterday !== true) continue;
          if (run.status_success === true) {
            ranOk += 1;
          } else if (run.status_failed === true) {
            failed.push({
              routine: num(routine.index),
              run: num(run.index),
              name_source: num(run.name_source),
              reason_source: num(run.reason_source),
            });
          }
        }
      }
      if (routine.enabled === true
          && routine.next_is_number === true
          && routine.in_today === true) {
        due.push({
          index: num(routine.index),
          rank: num(routine.due_rank),
        });
      }
    }
  }
  due.sort((a, b) => a.rank - b.rank);

  const remindersDegraded = params.reminders_error === true;
  const reminderSelected: { index: number; rank: number }[] = [];
  if (!remindersDegraded) {
    for (const row of rowsOf(params.reminders)) {
      const timeOk = row.hour_is_int === true
        && row.minute_is_int === true;
      let selected = false;
      if (row.kind_daily === true && timeOk) {
        selected = true;
      } else if (row.kind_weekly === true && timeOk) {
        selected = row.weekday_is_int === true
          && row.weekday_value === weekday;
      } else {
        selected = row.run_parse_ok === true
          && row.run_date_today === true;
      }
      if (selected) {
        reminderSelected.push({
          index: num(row.index),
          rank: num(row.rank),
        });
      }
    }
  }
  reminderSelected.sort((a, b) => a.rank - b.rank);

  const calendarDegraded = params.calendar_error === true;
  const calendarShow = !calendarDegraded
    && num(params.calendar_count) > 0;
  const approvalsDegraded = params.approvals_error === true;
  const approvalsShow = !approvalsDegraded
    && params.approvals_count_truthy === true;
  const approvalsSuffix = approvalsShow
    && params.approvals_titles_truthy === true;

  const showYesterday = !routinesDegraded
    && (ranOk > 0 || failed.length > 0);
  const sectionOrder: string[] = [];
  if (routinesDegraded || showYesterday || due.length > 0) {
    sectionOrder.push("routines");
  }
  if (remindersDegraded || reminderSelected.length > 0) {
    sectionOrder.push("reminders");
  }
  if (calendarDegraded || calendarShow) {
    sectionOrder.push("calendar");
  }
  if (approvalsDegraded || approvalsShow) {
    sectionOrder.push("approvals");
  }
  return {
    error: null,
    code: null,
    weekday_ok: weekday >= 0 && weekday <= 6,
    routine_degraded: routinesDegraded,
    ran_ok: ranOk,
    failed_count: failed.length,
    failed_selected: failed.slice(0, 5),
    show_yesterday: showYesterday,
    due: due.map((item) => item.index),
    reminder_degraded: remindersDegraded,
    reminder_selected: reminderSelected.map((item) => item.index),
    calendar_degraded: calendarDegraded,
    calendar_show: calendarShow,
    approvals_degraded: approvalsDegraded,
    approvals_show: approvalsShow,
    approvals_suffix: approvalsSuffix,
    section_order: sectionOrder,
    empty_day: sectionOrder.length === 0,
  };
}

function matchTemplate(
  matchNamePresent: boolean,
  routines: Obj[],
): number {
  for (const row of routines) {
    if (row.action_eq !== true) continue;
    if (matchNamePresent) {
      if (row.name_eq === true) return num(row.index);
    } else {
      return num(row.index);
    }
  }
  return -1;
}

function templatesOp(params: Obj): Record<string, unknown> {
  const states: Record<string, unknown>[] = [];
  for (const template of rowsOf(params.templates)) {
    const matched = matchTemplate(
      template.match_name_present === true,
      rowsOf(template.routines));
    states.push({
      template_index: num(template.template_index),
      matched,
    });
  }
  return { error: null, code: null, states };
}

function templateStatesOp(params: Obj): Record<string, unknown> {
  const states: Record<string, unknown>[] = [];
  for (const row of rowsOf(params.rows)) {
    const matched = num(row.matched);
    states.push({
      template_index: num(row.template_index),
      matched,
      state: matched < 0
        ? "not_created"
        : row.enabled === true ? "enabled" : "disabled",
    });
  }
  return { error: null, code: null, states };
}

function templateSetOp(params: Obj): Record<string, unknown> {
  const eq = Array.isArray(params.template_eq)
    ? params.template_eq : [];
  const templateIndex = eq.findIndex((item) => item === true);
  if (templateIndex < 0) {
    return {
      error: null, code: null, action: "unknown_template",
      template_index: -1, matched: -1, state: null,
      update_enabled: null,
    };
  }
  const matched = matchTemplate(
    params.match_name_present === true,
    rowsOf(params.routines));
  const enabled = params.enabled_truthy === true;
  if (matched < 0 && !enabled) {
    return {
      error: null, code: null, action: "not_created",
      template_index: templateIndex, matched,
      state: "not_created", update_enabled: null,
    };
  }
  return {
    error: null, code: null,
    action: matched < 0 ? "create_then_update" : "update_only",
    template_index: templateIndex,
    matched,
    state: enabled ? "enabled" : "disabled",
    update_enabled: enabled ? 1 : 0,
  };
}

// --- dispatch -------------------------------------------------------

export interface MorningBriefingRequest {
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

export function dispatchMorningBriefing(
  request: MorningBriefingRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.morning_briefing_space_id);
  switch (request.method) {
    case "briefing":
      return briefingOp(params);
    case "templates":
      return templatesOp(params);
    case "template_states":
      return templateStatesOp(params);
    case "template_set":
      return templateSetOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown morning briefing method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MorningBriefingRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchMorningBriefing(request),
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
