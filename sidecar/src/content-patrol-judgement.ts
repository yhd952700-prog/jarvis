// Content patrol judgement core: the deterministic
// verdicts behind the daily read-only ledger patrol
// (src/tasks/content_patrol.py) -- entry completion
// (done-status marker hit, or done >= planned with a
// positive plan), anomaly judgement in the written
// order (duplicate item ids sorted by id, then per
// entry done-over-planned / overdue / stalled, then
// declared-vs-summed planned and done totals), and
// progress aggregation (totals, one-decimal percent,
// per-group planned/done/entry counts sorted by
// group). This core stores nothing and reads
// nothing -- Python keeps the ledger text and passes
// typed facts only (planned/done/declared/threshold
// numbers, a done-marker hit boolean, opaque item
// and group indices with sort ranks, due/activity
// day offsets from today); item ids, titles, group
// names and status text never cross IPC and are
// refilled locally. The patrol is a cold path (one
// scheduled daily job); its runner already records
// failure honestly, so a core outage fails closed
// and no progress or anomaly verdict is fabricated.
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
// in src/tasks/content_patrol.py LedgerEntry.
// is_complete / inspect_snapshot /
// build_patrol_report aggregation): the rules are
// JARVIS's own judgement, moved here verbatim so
// content patrol has ONE authority; the Python copy
// is deleted. Quirks preserved: a done-over-planned
// entry is complete yet still reported, complete
// entries skip overdue/stalled, overdue is strictly
// before today, stalled is strictly past the
// threshold, missing planned/done count as zero in
// sums, percent is null without a positive planned
// total and otherwise one-decimal round-half-even
// like Python round(x, 1) on the exact binary value,
// groups keep the
// ungrouped bucket. Narrowing registered: ledger
// parsing, done-marker substring extraction, date
// offset arithmetic, subject/message/evidence text
// assembly stay Python data plane; only completion
// / anomaly / aggregation judgement moved.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: content patrol judgement is owner-global at
// this seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ContentPatrolCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ContentPatrolCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ContentPatrolCoreError(reason, message, params);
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

function numOrNull(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value)
    ? value
    : null;
}

function intOr(value: unknown, fallback = -1): number {
  return typeof value === "number" && Number.isInteger(value)
    ? value
    : fallback;
}

interface Entry {
  itemKey: number;
  itemRank: number;
  groupKey: number;
  groupRank: number;
  planned: number | null;
  done: number | null;
  statusDone: boolean;
  dueOffset: number | null;
  activityOffset: number | null;
}

function entryOf(raw: Obj): Entry {
  return {
    itemKey: intOr(raw.item_key),
    itemRank: intOr(raw.item_rank),
    groupKey: intOr(raw.group_key),
    groupRank: intOr(raw.group_rank),
    planned: numOrNull(raw.planned),
    done: numOrNull(raw.done),
    statusDone: raw.status_done === true,
    dueOffset: numOrNull(raw.due_offset),
    activityOffset: numOrNull(raw.activity_offset),
  };
}

function isComplete(entry: Entry): boolean {
  if (entry.statusDone) return true;
  if (entry.planned !== null && entry.planned > 0 && entry.done !== null) {
    return entry.done >= entry.planned;
  }
  return false;
}

function roundOneDecimal(value: number): number {
  // Python round(value, 1): round-half-even on the
  // exact binary value (31.25 -> 31.2, where toFixed
  // would give 31.3). Decompose the double and round
  // value*10 to an integer exactly with BigInt.
  if (!Number.isFinite(value) || value === 0) return value;
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  const bits = view.getBigUint64(0);
  const sign = (bits >> 63n) === 1n ? -1n : 1n;
  const expBits = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  const mantissa = expBits === 0 ? frac : frac | (1n << 52n);
  const exponent = expBits === 0 ? -1074 : expBits - 1075;
  // scaled = |value| * 10 = mantissa * 10 * 2^exponent
  const numerator = mantissa * 10n;
  let rounded: bigint;
  if (exponent >= 0) {
    rounded = numerator << BigInt(exponent);
  } else {
    const shift = BigInt(-exponent);
    const quotient = numerator >> shift;
    const remainder = numerator - (quotient << shift);
    const half = 1n << (shift - 1n);
    rounded = remainder > half ||
        (remainder === half && quotient % 2n === 1n)
      ? quotient + 1n
      : quotient;
  }
  return Number(sign * rounded) / 10;
}

function judgePatrolOp(params: Obj): Record<string, unknown> {
  const entries = asList(params.entries).map(entryOf);
  const threshold = numOrNull(params.threshold) ?? 2;
  const declaredPlanned = numOrNull(params.declared_planned);
  const declaredDone = numOrNull(params.declared_done);
  const complete = entries.map(isComplete);
  const anomalies: Obj[] = [];

  const seen = new Map<number, { rank: number; count: number }>();
  for (const entry of entries) {
    if (entry.itemKey < 0) continue;
    const slot = seen.get(entry.itemKey);
    if (slot) slot.count += 1;
    else seen.set(entry.itemKey, { rank: entry.itemRank, count: 1 });
  }
  const duplicates = [...seen.entries()]
    .filter(([, slot]) => slot.count > 1)
    .sort((a, b) => a[1].rank - b[1].rank);
  for (const [itemKey, slot] of duplicates) {
    anomalies.push({
      kind: "duplicate", item_key: itemKey,
      occurrences: slot.count,
    });
  }

  entries.forEach((entry, index) => {
    if (
      entry.planned !== null && entry.done !== null &&
      entry.done > entry.planned
    ) {
      anomalies.push({
        kind: "over", entry_index: index,
        planned: entry.planned, done: entry.done,
      });
    }
    if (complete[index]) return;
    if (entry.dueOffset !== null && entry.dueOffset > 0) {
      anomalies.push({
        kind: "overdue", entry_index: index,
        overdue_days: entry.dueOffset,
        planned: entry.planned, done: entry.done,
      });
    }
    if (entry.activityOffset !== null && entry.activityOffset > threshold) {
      anomalies.push({
        kind: "stalled", entry_index: index,
        idle_days: entry.activityOffset,
        planned: entry.planned, done: entry.done,
      });
    }
  });

  let totalPlanned = 0;
  let totalDone = 0;
  const groups = new Map<number, {
    rank: number; planned: number; done: number; entries: number;
  }>();
  for (const entry of entries) {
    totalPlanned += entry.planned ?? 0;
    totalDone += entry.done ?? 0;
    const slot = groups.get(entry.groupKey) ?? {
      rank: entry.groupRank, planned: 0, done: 0, entries: 0,
    };
    slot.planned += entry.planned ?? 0;
    slot.done += entry.done ?? 0;
    slot.entries += 1;
    groups.set(entry.groupKey, slot);
  }

  if (declaredPlanned !== null && declaredPlanned !== totalPlanned) {
    anomalies.push({
      kind: "declared_planned",
      declared: declaredPlanned, summed: totalPlanned,
    });
  }
  if (declaredDone !== null && declaredDone !== totalDone) {
    anomalies.push({
      kind: "declared_done",
      declared: declaredDone, summed: totalDone,
    });
  }

  const groupProgress = [...groups.entries()]
    .sort((a, b) => a[1].rank - b[1].rank)
    .map(([groupKey, slot]) => ({
      group_key: groupKey,
      planned: slot.planned,
      done: slot.done,
      entries: slot.entries,
    }));

  return {
    complete,
    anomalies,
    total_planned: totalPlanned,
    total_done: totalDone,
    progress_pct: totalPlanned > 0
      ? roundOneDecimal(totalDone * 100.0 / totalPlanned)
      : null,
    group_progress: groupProgress,
  };
}

// --- dispatch -------------------------------------------------------

export interface ContentPatrolRequest {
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

export function dispatchContentPatrol(
  request: ContentPatrolRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.content_patrol_space_id);
  switch (request.method) {
    case "judge_patrol":
      return judgePatrolOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown content patrol method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ContentPatrolRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchContentPatrol(request),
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
