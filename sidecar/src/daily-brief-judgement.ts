// Daily brief judgement core: the deterministic
// verdict behind the four-source daily brief
// surface (src/tasks/morning_brief.py
// build_daily_brief, run daily by the
// jarvis.morning_brief.daily local-scheduler job
// and delivered to the owner chat) -- email
// not-connected gate (never fetch unread mail
// when the mailbox is not connected) with unread
// top-5 selection and overflow count, calendar
// empty-day verdict, hot-topics disabled gate
// (never search when web research is off) with
// no-sources degradation and top-5 selection,
// todos digest title-line stripping with
// digest/reminder dual-source error precedence
// and the empty-todos fallback, and the fixed
// four-section assembly order. This core stores
// nothing and reads nothing -- Python keeps owner
// / sender / subject / snippet / calendar title /
// hot title / digest and reminder text / error
// text and passes typed facts only (truthiness /
// error probe outcomes, counts, title-line probe,
// line indices); original text never crosses IPC
// and is refilled locally. Daily brief is a cold
// path (one daily or user-triggered brief, not
// the approval decision / RBAC / credential
// surface; mailbox connection state is judged by
// the email layer before this surface, owner
// scoping by the callers); a core outage fails
// closed and no brief verdict is fabricated.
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
// in src/tasks/morning_brief.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// daily brief judgement has ONE authority; the
// Python copy is deleted. Quirks preserved: a
// not-connected mailbox never triggers an unread
// fetch and a disabled research switch never
// triggers a search (gate verdicts precede the
// data-plane call); unread and hot lists show at
// most five with an overflow line only for mail;
// a hot report that is not ok OR has no sources
// degrades the same way; the todos digest title
// line is stripped only when it is the first
// non-empty line; when both todos sources fail
// the digest error wins the detail slot while
// both error lines render; an all-empty todos
// plan falls back to the empty line. Narrowing
// registered: source reads, timezone/day-bound
// conversion, text rendering, archive/run-record
// persistence and chat delivery stay Python data
// plane; only brief judgement moved.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: judgement travels under the global_legacy
// envelope (the daily brief surface is
// owner-global at this seam); a payload claiming
// a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DailyBriefCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DailyBriefCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DailyBriefCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function num(value: unknown): number {
  return typeof value === "number" ? value : 0;
}

function topFive(count: number): number[] {
  const shown = Math.min(Math.max(count, 0), 5);
  return Array.from({ length: shown }, (_, i) => i);
}

function emailGateOp(params: Obj): Record<string, unknown> {
  if (params.status_error === true) {
    return { error: null, code: null, action: "error",
      status: "error", detail: null };
  }
  if (params.connected !== true) {
    return { error: null, code: null, action: "not_connected",
      status: "degraded", detail: "mailbox_not_connected" };
  }
  return { error: null, code: null, action: "fetch",
    status: "ok", detail: null };
}

function emailMessagesOp(params: Obj): Record<string, unknown> {
  if (params.fetch_error === true) {
    return { error: null, code: null, action: "error",
      status: "error", selected: [], overflow: 0 };
  }
  const count = num(params.count);
  if (count <= 0) {
    return { error: null, code: null, action: "empty",
      status: "ok", selected: [], overflow: 0 };
  }
  return { error: null, code: null, action: "list", status: "ok",
    selected: topFive(count), overflow: Math.max(count - 5, 0) };
}

function calendarOp(params: Obj): Record<string, unknown> {
  if (params.error === true) {
    return { error: null, code: null, action: "error",
      status: "error", selected: [] };
  }
  const count = num(params.count);
  if (count <= 0) {
    return { error: null, code: null, action: "empty",
      status: "ok", selected: [] };
  }
  return { error: null, code: null, action: "list", status: "ok",
    selected: Array.from({ length: count }, (_, i) => i) };
}

function hotGateOp(params: Obj): Record<string, unknown> {
  if (params.enabled_error === true) {
    return { error: null, code: null, action: "error",
      status: "error", detail: null };
  }
  if (params.enabled !== true) {
    return { error: null, code: null, action: "disabled",
      status: "degraded", detail: "web_research_disabled" };
  }
  return { error: null, code: null, action: "search",
    status: "ok", detail: null };
}

function hotReportOp(params: Obj): Record<string, unknown> {
  if (params.search_error === true) {
    return { error: null, code: null, action: "error",
      status: "error", selected: [] };
  }
  const count = num(params.count);
  if (params.ok !== true || count <= 0) {
    return { error: null, code: null, action: "no_sources",
      status: "degraded", selected: [] };
  }
  return { error: null, code: null, action: "list", status: "ok",
    selected: topFive(count) };
}

function todosOp(params: Obj): Record<string, unknown> {
  const plan: Record<string, unknown>[] = [];
  let status = "ok";
  let detailSource: string | null = null;
  if (params.digest_error === true) {
    status = "error";
    detailSource = "digest";
    plan.push({ kind: "digest_error" });
  } else {
    const start = params.digest_title_first === true ? 1 : 0;
    for (let i = start; i < num(params.digest_count); i += 1) {
      plan.push({ kind: "digest", index: i });
    }
  }
  if (params.reminder_error === true) {
    for (let i = 0; i < num(params.reminder_count); i += 1) {
      plan.push({ kind: "reminder", index: i });
    }
    if (status === "ok") {
      status = "error";
      detailSource = "reminder";
    }
    plan.push({ kind: "reminder_error" });
  } else {
    for (let i = 0; i < num(params.reminder_count); i += 1) {
      plan.push({ kind: "reminder", index: i });
    }
  }
  if (plan.length === 0) plan.push({ kind: "empty" });
  return { error: null, code: null, status,
    detail_source: detailSource, plan };
}

function assembleOp(params: Obj): Record<string, unknown> {
  const weekday = num(params.weekday);
  return {
    error: null, code: null, weekday,
    weekday_ok: weekday >= 0 && weekday <= 6,
    section_order: ["email", "calendar", "hot", "todos"],
  };
}

// --- dispatch -------------------------------------------------------

export interface DailyBriefRequest {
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

export function dispatchDailyBrief(
  request: DailyBriefRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.daily_brief_space_id);
  switch (request.method) {
    case "email_gate":
      return emailGateOp(params);
    case "email_messages":
      return emailMessagesOp(params);
    case "calendar":
      return calendarOp(params);
    case "hot_gate":
      return hotGateOp(params);
    case "hot_report":
      return hotReportOp(params);
    case "todos":
      return todosOp(params);
    case "assemble":
      return assembleOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown daily brief method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DailyBriefRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDailyBrief(request),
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
