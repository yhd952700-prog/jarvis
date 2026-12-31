// Reminders CLI judgement core: the deterministic
// verdicts behind the read-only reminders CLI
// (src/tasks/reminders_cli.py, `python -m
// src.reminders list/failures/history`) -- list
// collection ordering (sort by created/id then
// reverse), status labels (cancelled / missed vs
// completed via delivery counts / normal), repeat
// labels (daily/weekly/once), active gate, counts
// aggregate, failures failed+unknown merge ordering
// by delivery id descending with limit slice and
// status/title-source labels, dead-letter job/user
// filtering, title fallback and ordering by
// dead-lettered time descending with limit slice,
// history ordering by id descending with limit
// slice and status/ack labels, and the --limit
// positive-int gate. This core stores nothing and
// reads nothing -- Python keeps reminder titles,
// user ids and error text and passes typed facts
// only (equality/truthiness/lookup probe outcomes,
// sort-key ranks and numeric facts, int conversion
// outcomes, limit index probes); original text
// never crosses IPC and is refilled locally.
// Reminders CLI is a cold path (one user-triggered
// read-only CLI run, not the RBAC/approval/
// credential surface); a core outage fails closed
// and no reminder verdict is fabricated.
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
// in src/tasks/reminders_cli.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// reminders CLI has ONE authority; the Python copy
// is deleted. Quirks preserved: list sort is
// ascending-then-reverse (equal keys end up in
// reverse collection order, unlike reverse=True),
// a completed reminder with missed-but-never-
// delivered counts reads as missed, unknown
// deliveries surface beside failures, the digest
// pseudo-reminder and missing records get fixed
// display titles, dead letters keep only reminder
// fire/digest jobs. Narrowing registered: argparse
// registration/dispatch, SQLite store queries,
// local timezone formatting (zoneinfo) and
// text/JSON rendering stay Python; only
// ordering/filter/label/count/slice judgement
// moved.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: reminders CLI judgement is owner-global at
// this seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class RemindersCliCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "RemindersCliCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new RemindersCliCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(asObj) : [];
}

function errOr(value: unknown): string | null {
  return typeof value === "string" && value ? value : null;
}

// --- sort keys -------------------------------------------------------
// Fact: {kind:"str", rank} | {kind:"num", num:<num fact>} |
// {kind:"none"|"other", error}. Python compares str with str
// and numbers with numbers; anything else raises TypeError
// when compared.
type Num =
  | { kind: "int"; v: bigint }
  | { kind: "float"; v: number }
  | { kind: "bad"; v: 0 };

const BAD: Num = { kind: "bad", v: 0 };

function parseNum(fact: Obj): Num {
  const value = typeof fact.value === "string" ? fact.value : "";
  if (fact.kind === "int" || fact.kind === "bool") {
    try {
      return { kind: "int", v: BigInt(value) };
    } catch {
      return BAD;
    }
  }
  if (fact.kind === "float") {
    if (value === "inf") return { kind: "float", v: Infinity };
    if (value === "-inf") return { kind: "float", v: -Infinity };
    if (value === "nan") return { kind: "float", v: NaN };
    const parsed = Number(value);
    return Number.isNaN(parsed) && value !== "nan"
      ? BAD
      : { kind: "float", v: parsed };
  }
  return BAD;
}

function compareKeys(a: Obj, b: Obj): number | null {
  const ka = a.kind;
  const kb = b.kind;
  if (ka === "str" && kb === "str") {
    const ra = typeof a.rank === "number" ? a.rank : 0;
    const rb = typeof b.rank === "number" ? b.rank : 0;
    return ra - rb;
  }
  if (ka === "num" && kb === "num") {
    const na = parseNum(asObj(a.num));
    const nb = parseNum(asObj(b.num));
    if (na.kind === "bad" || nb.kind === "bad") return null;
    if (na.kind === "int" && nb.kind === "int") {
      return na.v < nb.v ? -1 : na.v > nb.v ? 1 : 0;
    }
    const fa = na.kind === "float" ? na.v : Number(na.v);
    const fb = nb.kind === "float" ? nb.v : Number(nb.v);
    if (Number.isNaN(fa) || Number.isNaN(fb)) return 0;
    return fa < fb ? -1 : fa > fb ? 1 : 0;
  }
  return null;
}

function keyError(fact: Obj): string | null {
  return errOr(fact.error);
}

// Python f"{value:02d}" for an int decimal string.
function pad2(decimal: string): string {
  const negative = decimal.startsWith("-");
  const digits = negative ? decimal.slice(1) : decimal;
  const padded = digits.padStart(negative ? 1 : 2, "0");
  return negative ? `-${padded.padStart(1, "0")}` : padded;
}

function intFactError(fact: Obj): string | null {
  return errOr(fact.error);
}

function intFactValue(fact: Obj): string | null {
  return typeof fact.value === "string" ? fact.value : null;
}

// rows[:limit] with Python slice clamping.
function sliceLimit(
  indices: number[],
  params: Obj,
): { error: string | null; indices: number[] } {
  const limitError = errOr(params.limit_error);
  if (limitError) return { error: limitError, indices: [] };
  let limit: bigint;
  try {
    limit = BigInt(String(params.limit_index));
  } catch {
    return { error: "TypeError", indices: [] };
  }
  const length = BigInt(indices.length);
  const adjusted = limit < 0n ? limit + length : limit;
  const to = adjusted < 0n ? 0
    : adjusted > length ? indices.length : Number(adjusted);
  return { error: null, indices: indices.slice(0, to) };
}

// --- ops -------------------------------------------------------------

const WEEKDAY_NAMES = "一二三四五六日";

function listOp(params: Obj): Record<string, unknown> {
  const items = asList(params.items);
  // Sort keys are computed for every record in
  // collection order before any comparison.
  for (const item of items) {
    const createdError = keyError(asObj(item.created));
    if (createdError) return { error: createdError };
    const idError = keyError(asObj(item.idkey));
    if (idError) return { error: idError };
  }
  const sorted = items.map((_, i) => i);
  let compareError: string | null = null;
  sorted.sort((x, y) => {
    if (compareError) return 0;
    const created = compareKeys(
      asObj(items[x].created), asObj(items[y].created));
    if (created === null) {
      compareError = "TypeError";
      return 0;
    }
    if (created !== 0) return created;
    const id = compareKeys(asObj(items[x].idkey), asObj(items[y].idkey));
    if (id === null) {
      compareError = "TypeError";
      return 0;
    }
    return id;
  });
  if (compareError) return { error: compareError };
  sorted.reverse();
  const statusLabels: string[] = [];
  const repeatLabels: string[] = [];
  const actives: boolean[] = [];
  const missedCounts: string[] = [];
  const deliveredCounts: string[] = [];
  const counts = { total: sorted.length, normal: 0, missed: 0,
    completed: 0, cancelled: 0 };
  for (const i of sorted) {
    const item = items[i];
    const countsError = errOr(item.counts_error);
    if (countsError) return { error: countsError };
    let label: string;
    const cancelledError = errOr(item.status_cancelled_error);
    if (cancelledError) return { error: cancelledError };
    if (item.status_cancelled === true) {
      label = "已取消";
      counts.cancelled += 1;
    } else {
      const completedError = errOr(item.status_completed_error);
      if (completedError) return { error: completedError };
      if (item.status_completed === true) {
        const missedError = errOr(item.missed_truthy_error);
        if (missedError) return { error: missedError };
        if (item.missed_truthy === true) {
          const deliveredError = errOr(item.delivered_truthy_error);
          if (deliveredError) return { error: deliveredError };
          if (item.delivered_truthy !== true) {
            label = "已错过";
            counts.missed += 1;
          } else {
            label = "已完成";
            counts.completed += 1;
          }
        } else {
          label = "已完成";
          counts.completed += 1;
        }
      } else {
        label = "正常";
        counts.normal += 1;
      }
    }
    const activeError = errOr(item.status_active_error);
    if (activeError) return { error: activeError };
    const fieldError = errOr(item.field_error);
    if (fieldError) return { error: fieldError };
    // Repeat label: daily, then weekly, else once.
    let repeat: string;
    const dailyError = errOr(item.repeat_daily_error);
    if (dailyError) return { error: dailyError };
    if (item.repeat_daily === true) {
      const hourError = intFactError(asObj(item.hour_int));
      if (hourError) return { error: hourError };
      const minuteError = intFactError(asObj(item.minute_int));
      if (minuteError) return { error: minuteError };
      repeat = `每天 ${pad2(intFactValue(asObj(item.hour_int)) ?? "0")}:` +
        pad2(intFactValue(asObj(item.minute_int)) ?? "0");
    } else {
      const weeklyError = errOr(item.repeat_weekly_error);
      if (weeklyError) return { error: weeklyError };
      if (item.repeat_weekly === true) {
        const weekdayError = intFactError(asObj(item.weekday_int));
        if (weekdayError) return { error: weekdayError };
        const weekdayText = intFactValue(asObj(item.weekday_int));
        let weekday: bigint;
        try {
          weekday = BigInt(weekdayText ?? "");
        } catch {
          return { error: "ValueError" };
        }
        const index = weekday < 0n ? weekday + 7n : weekday;
        if (index < 0n || index > 6n) return { error: "IndexError" };
        const hourError = intFactError(asObj(item.hour_int));
        if (hourError) return { error: hourError };
        const minuteError = intFactError(asObj(item.minute_int));
        if (minuteError) return { error: minuteError };
        repeat = `每周${WEEKDAY_NAMES[Number(index)]} ` +
          `${pad2(intFactValue(asObj(item.hour_int)) ?? "0")}:` +
          pad2(intFactValue(asObj(item.minute_int)) ?? "0");
      } else {
        repeat = "一次";
      }
    }
    const missedIntError = intFactError(asObj(item.missed_int));
    if (missedIntError) return { error: missedIntError };
    const deliveredIntError = intFactError(asObj(item.delivered_int));
    if (deliveredIntError) return { error: deliveredIntError };
    statusLabels.push(label);
    repeatLabels.push(repeat);
    actives.push(item.status_active === true);
    missedCounts.push(intFactValue(asObj(item.missed_int)) ?? "0");
    deliveredCounts.push(intFactValue(asObj(item.delivered_int)) ?? "0");
  }
  return {
    error: null,
    indices: sorted,
    status_labels: statusLabels,
    repeat_labels: repeatLabels,
    actives,
    missed_counts: missedCounts,
    delivered_counts: deliveredCounts,
    counts,
  };
}

function sortByIdDesc(rows: Obj[]): { error: string | null; indices: number[] } {
  // int(row["id"]) keys computed for every row first.
  for (const row of rows) {
    const error = intFactError(asObj(row.id_int));
    if (error) return { error, indices: [] };
  }
  const indices = rows.map((_, i) => i);
  indices.sort((x, y) => {
    const a = BigInt(intFactValue(asObj(rows[x].id_int)) ?? "0");
    const b = BigInt(intFactValue(asObj(rows[y].id_int)) ?? "0");
    return a < b ? 1 : a > b ? -1 : 0;
  });
  return { error: null, indices };
}

function failuresOp(params: Obj): Record<string, unknown> {
  const rows = asList(params.rows);
  const sorted = sortByIdDesc(rows);
  if (sorted.error) return { error: sorted.error };
  const sliced = sliceLimit(sorted.indices, params);
  if (sliced.error) return { error: sliced.error };
  const statusLabels: string[] = [];
  const titleSources: string[] = [];
  for (const i of sliced.indices) {
    const titleError = errOr(rows[i].title_error);
    if (titleError) return { error: titleError };
    const unknownError = errOr(rows[i].status_unknown_error);
    if (unknownError) return { error: unknownError };
    statusLabels.push(
      rows[i].status_unknown === true ? "结果不明" : "投递失败");
    titleSources.push(String(rows[i].title_source ?? "missing"));
  }
  return { error: null, indices: sliced.indices,
    status_labels: statusLabels, title_sources: titleSources };
}

function historyOp(params: Obj): Record<string, unknown> {
  const rows = asList(params.rows);
  const sorted = sortByIdDesc(rows);
  if (sorted.error) return { error: sorted.error };
  const sliced = sliceLimit(sorted.indices, params);
  if (sliced.error) return { error: sliced.error };
  const statusLabels: string[] = [];
  const ackLabels: string[] = [];
  const titleSources: string[] = [];
  for (const i of sliced.indices) {
    const titleError = errOr(rows[i].title_error);
    if (titleError) return { error: titleError };
    const missedError = errOr(rows[i].status_missed_error);
    if (missedError) return { error: missedError };
    statusLabels.push(rows[i].status_missed === true ? "已错过" : "已触发");
    const doneError = errOr(rows[i].ack_done_error);
    if (doneError) return { error: doneError };
    if (rows[i].ack_done === true) {
      ackLabels.push("已完成");
    } else {
      const snoozedError = errOr(rows[i].ack_snoozed_error);
      if (snoozedError) return { error: snoozedError };
      ackLabels.push(rows[i].ack_snoozed === true ? "稍后提醒" : "未处理");
    }
    titleSources.push(String(rows[i].title_source ?? "missing"));
  }
  return { error: null, indices: sliced.indices,
    status_labels: statusLabels, ack_labels: ackLabels,
    title_sources: titleSources };
}

function deadOp(params: Obj): Record<string, unknown> {
  const jobs = asList(params.jobs);
  const kept: number[] = [];
  for (let i = 0; i < jobs.length; i++) {
    const jobError = errOr(jobs[i].keep_job_error);
    if (jobError) return { error: jobError };
    if (jobs[i].keep_job !== true) continue;
    const userError = errOr(jobs[i].user_error);
    if (userError) return { error: userError };
    if (jobs[i].user_ok !== true) continue;
    const titleError = errOr(jobs[i].title_error);
    if (titleError) return { error: titleError };
    kept.push(i);
  }
  for (const i of kept) {
    const keyErr = keyError(asObj(jobs[i].dead_key));
    if (keyErr) return { error: keyErr };
  }
  let compareError: string | null = null;
  kept.sort((x, y) => {
    if (compareError) return 0;
    const cmp = compareKeys(
      asObj(jobs[x].dead_key), asObj(jobs[y].dead_key));
    if (cmp === null) {
      compareError = "TypeError";
      return 0;
    }
    return -cmp;
  });
  if (compareError) return { error: compareError };
  const sliced = sliceLimit(kept, params);
  if (sliced.error) return { error: sliced.error };
  return {
    error: null,
    indices: sliced.indices,
    title_sources: sliced.indices.map(
      (i) => String(jobs[i].title_source ?? "digest_default")),
  };
}

function limitOp(params: Obj): Record<string, unknown> {
  const fact = asObj(params.value);
  const error = intFactError(fact);
  if (error) return { error, value: null };
  const text = intFactValue(fact);
  let value: bigint;
  try {
    value = BigInt(text ?? "");
  } catch {
    return { error: "ValueError", value: null };
  }
  if (value < 1n) return { error: "limit_not_positive", value: null };
  return { error: null, value: value.toString() };
}

// --- dispatch -------------------------------------------------------

export interface RemindersCliRequest {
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

export function dispatchRemindersCli(
  request: RemindersCliRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.reminders_cli_space_id);
  switch (request.method) {
    case "list":
      return listOp(params);
    case "failures":
      return failuresOp(params);
    case "dead":
      return deadOp(params);
    case "history":
      return historyOp(params);
    case "limit":
      return limitOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown reminders cli method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as RemindersCliRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchRemindersCli(request),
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
