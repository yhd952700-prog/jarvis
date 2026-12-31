// Data-retention judgement core: given the raw retention
// environment values, judge the settings (enabled flag, per-class
// retention days, per-run delete cap) with the exact validation
// messages; given validated settings plus the current moment,
// judge the four cutoff values (conversation/workflow epoch,
// knowledge text, brief date); given brief file stems and brief
// run date values, judge which are expired. Deterministic
// judgement only: this core reads no environment, opens no
// database and deletes nothing -- Python keeps env/path shape
// extraction, the SQLite deletes, the file deletes and the daily
// schedule as single truth and applies the verdict.
//
// Upstream provenance: bounded-memory retention judgement form
// after Hermes Agent (MIT, commit
// f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785)
// tools/memory_tool.py and tools/memory_tool_store.py.
// Directory-level licence: the repository root LICENSE is MIT and
// covers tools/; no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/data_retention.py):
// - Defaults (365 days per class, 10000 delete cap), the enabled
//   flag spellings, the >= 1 day / >= 1 cap floors and the exact
//   ValueError message texts are JARVIS's own judgement, moved
//   here verbatim so retention judgement has ONE authority; the
//   Python copy is deleted. Settings day/cap values cross back as
//   decimal strings so a huge configured integer keeps Python's
//   exact int value (shape conversion in the adapter only).
// - The plan op additionally refuses a directly supplied settings
//   dict whose days/cap are below the floors: the old Python
//   prune_all trusted the dict and would have cut off at "now"
//   for 0 days. Refusing is the fail-closed direction (nothing
//   is deleted); env-derived settings were already floored.
// - Brief expiry keeps the old comparison shape exactly: a file
//   stem must parse as %Y-%m-%d and its zero-padded ISO form is
//   compared lexicographically with the cutoff; a run date must
//   parse as %Y-%m-%d and the RAW string is compared
//   lexicographically. Unparseable dates are kept, never guessed.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space. The daily
//   cleanup is global, so the call travels under the
//   global_legacy bucket and the bucket grants nothing. Sidecar
//   unavailable fails closed in Python: the daily job raises and
//   retries -- nothing is deleted on a fabricated verdict.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";
export const DEFAULT_RETENTION_DAYS = 365;
export const DEFAULT_MAX_DELETE = 10_000;

export class DataRetentionError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "DataRetentionError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new DataRetentionError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

// Python %r for the raw env strings the validation messages carry.
function pyRepr(value: string): string {
  const quote = value.includes("'") && !value.includes('"') ? '"' : "'";
  let out = quote;
  for (const ch of value) {
    if (ch === quote || ch === "\\") out += `\\${ch}`;
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else out += ch;
  }
  return `${out}${quote}`;
}

// Python str.strip() whitespace (ASCII + common Unicode spaces).
function pyStrip(text: string): string {
  return text.replace(
    /^[\s\u001c-\u001f\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+|[\s\u001c-\u001f\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+$/g,
    "",
  );
}

const UNICODE_DIGITS: Record<string, string> = {};
for (const zero of [
  0x0660, 0x06f0, 0x07c0, 0x0966, 0x09e6, 0x0a66, 0x0ae6, 0x0b66,
  0x0be6, 0x0c66, 0x0ce6, 0x0d66, 0x0e50, 0x0ed0, 0x0f20, 0x1040,
  0x1090, 0x17e0, 0x1810, 0x1946, 0x19d0, 0x1a80, 0x1a90, 0x1b50,
  0x1bb0, 0x1c40, 0x1c50, 0xa620, 0xa8d0, 0xa900, 0xa9d0, 0xa9f0,
  0xaa50, 0xabf0, 0xff10,
]) {
  for (let digit = 0; digit <= 9; digit += 1) {
    UNICODE_DIGITS[String.fromCodePoint(zero + digit)] = String(digit);
  }
}

// Python int(text) for a stripped string: optional sign, decimal
// digits (Unicode decimal digits accepted), single underscores
// between digits. Returns the exact decimal string, or null.
function pyIntText(stripped: string): string | null {
  if (!stripped) return null;
  let sign = "";
  let body = stripped;
  if (body.startsWith("+") || body.startsWith("-")) {
    sign = body[0] === "-" ? "-" : "";
    body = body.slice(1);
  }
  if (!body) return null;
  let digits = "";
  let previousUnderscore = true; // leading underscore is invalid
  for (const ch of body) {
    if (ch === "_") {
      if (previousUnderscore) return null;
      previousUnderscore = true;
      continue;
    }
    const digit = ch >= "0" && ch <= "9" ? ch : UNICODE_DIGITS[ch];
    if (digit === undefined) return null;
    digits += digit;
    previousUnderscore = false;
  }
  if (previousUnderscore || !digits) return null;
  const normalized = digits.replace(/^0+(?=\d)/, "");
  return normalized === "0" ? "0" : sign + normalized;
}

function envFlag(raw: unknown): boolean {
  if (raw === null || raw === undefined) return true;
  const text = pyStrip(String(raw)).toLowerCase();
  return !["0", "false", "no", "off", ""].includes(text);
}

function envDays(name: string, raw: unknown): string {
  if (raw === null || raw === undefined) return String(DEFAULT_RETENTION_DAYS);
  const text = String(raw);
  if (!pyStrip(text)) return String(DEFAULT_RETENTION_DAYS);
  const value = pyIntText(pyStrip(text));
  if (value === null) {
    fail(
      "invalid_settings",
      `${name} must be an integer number of days, got ${pyRepr(text)}`,
    );
  }
  if (BigInt(value as string) < 1n) {
    fail("invalid_settings", `${name} must be >= 1 day, got ${value}`);
  }
  return value as string;
}

function envMaxDelete(raw: unknown): string {
  const name = "JARVIS_RETENTION_MAX_DELETE";
  if (raw === null || raw === undefined) return String(DEFAULT_MAX_DELETE);
  const text = String(raw);
  if (!pyStrip(text)) return String(DEFAULT_MAX_DELETE);
  const value = pyIntText(pyStrip(text));
  if (value === null) {
    fail(
      "invalid_settings",
      `${name} must be an integer, got ${pyRepr(text)}`,
    );
  }
  if (BigInt(value as string) < 1n) {
    fail("invalid_settings", `${name} must be >= 1, got ${value}`);
  }
  return value as string;
}

export interface RetentionSettings {
  enabled: boolean;
  conversation_days: string;
  knowledge_days: string;
  workflow_days: string;
  brief_days: string;
  max_delete: string;
}

export function judgeSettings(params: Obj): RetentionSettings {
  const env = asObj(params.env);
  return {
    enabled: envFlag(env.JARVIS_RETENTION_ENABLED),
    conversation_days: envDays(
      "JARVIS_RETENTION_CONVERSATION_DAYS",
      env.JARVIS_RETENTION_CONVERSATION_DAYS,
    ),
    knowledge_days: envDays(
      "JARVIS_RETENTION_KNOWLEDGE_DAYS",
      env.JARVIS_RETENTION_KNOWLEDGE_DAYS,
    ),
    workflow_days: envDays(
      "JARVIS_RETENTION_WORKFLOW_DAYS",
      env.JARVIS_RETENTION_WORKFLOW_DAYS,
    ),
    brief_days: envDays(
      "JARVIS_RETENTION_BRIEF_DAYS",
      env.JARVIS_RETENTION_BRIEF_DAYS,
    ),
    max_delete: envMaxDelete(env.JARVIS_RETENTION_MAX_DELETE),
  };
}

// Python truthiness for a directly supplied settings dict value.
function pyTruthy(value: unknown): boolean {
  if (value === null || value === undefined || value === false) return false;
  if (typeof value === "number") return value !== 0 && !Number.isNaN(value);
  if (typeof value === "string") return value.length > 0;
  if (Array.isArray(value)) return value.length > 0;
  if (typeof value === "object") return Object.keys(value).length > 0;
  return true;
}

// Python int(value) for a settings dict value (bool/number/string),
// floored at >= 1 in the fail-closed direction. Returns a number;
// day counts beyond the representable date range refuse as
// plan_overflow instead of fabricating a cutoff.
function settingsInt(name: string, value: unknown, fallback: number): number {
  let parsed: number;
  if (value === undefined) {
    parsed = fallback;
  } else if (typeof value === "boolean") {
    parsed = value ? 1 : 0;
  } else if (typeof value === "number") {
    if (!Number.isFinite(value)) {
      fail("invalid_settings", `${name} must be a finite integer`);
    }
    parsed = Math.trunc(value);
  } else if (typeof value === "string") {
    const text = pyIntText(pyStrip(value));
    if (text === null) {
      fail(
        "invalid_settings",
        `${name} must be an integer, got ${pyRepr(value)}`,
      );
    }
    parsed = Number(text);
  } else {
    fail("invalid_settings", `${name} must be an integer`);
  }
  if ((parsed as number) < 1) {
    fail("invalid_settings", `${name} must be >= 1, got ${parsed}`);
  }
  return parsed as number;
}

function pad(value: number, width: number): string {
  return String(value).padStart(width, "0");
}

// Wall-clock fields minus whole days, in UTC arithmetic over the
// wall fields themselves (the old Python strftime/date cutoffs use
// the moment's own wall time, not a UTC conversion).
function wallMinusDays(
  wall: Obj,
  days: number,
): { year: number; month: number; day: number } {
  const baseDate = new Date(0);
  baseDate.setUTCFullYear(
    Number(wall.year),
    Number(wall.month) - 1,
    Number(wall.day),
  );
  baseDate.setUTCHours(0, 0, 0, 0);
  const base = baseDate.getTime();
  const shifted = new Date(base - days * 86_400_000);
  const year = shifted.getUTCFullYear();
  if (!Number.isFinite(base) || year < 1 || year > 9999) {
    fail(
      "plan_overflow",
      "retention cutoff is outside the representable date range",
    );
  }
  return {
    year,
    month: shifted.getUTCMonth() + 1,
    day: shifted.getUTCDate(),
  };
}

export interface RetentionPlan {
  enabled: boolean;
  max_delete: number;
  conversation_epoch_cutoff: number;
  knowledge_text_cutoff: string;
  workflow_epoch_cutoff: number;
  brief_date_cutoff: string;
}

export function judgePlan(params: Obj): RetentionPlan {
  const settings = asObj(params.settings);
  const wall = asObj(params.wall);
  const nowEpoch = Number(params.now_epoch);
  if (!Number.isFinite(nowEpoch)) {
    fail("invalid_settings", "now_epoch must be a finite number");
  }
  const conversationDays = settingsInt(
    "conversation_days",
    settings.conversation_days,
    DEFAULT_RETENTION_DAYS,
  );
  const knowledgeDays = settingsInt(
    "knowledge_days",
    settings.knowledge_days,
    DEFAULT_RETENTION_DAYS,
  );
  const workflowDays = settingsInt(
    "workflow_days",
    settings.workflow_days,
    DEFAULT_RETENTION_DAYS,
  );
  const briefDays = settingsInt(
    "brief_days",
    settings.brief_days,
    DEFAULT_RETENTION_DAYS,
  );
  const maxDelete = settingsInt(
    "max_delete",
    settings.max_delete,
    DEFAULT_MAX_DELETE,
  );
  const knowledge = wallMinusDays(wall, knowledgeDays);
  const brief = wallMinusDays(wall, briefDays);
  const time = `${pad(Number(wall.hour), 2)}:${pad(Number(wall.minute), 2)}:` +
    `${pad(Number(wall.second), 2)}`;
  return {
    enabled: settings.enabled === undefined
      ? true
      : pyTruthy(settings.enabled),
    max_delete: maxDelete,
    conversation_epoch_cutoff: nowEpoch - conversationDays * 86_400,
    knowledge_text_cutoff:
      `${pad(knowledge.year, 4)}-${pad(knowledge.month, 2)}-` +
      `${pad(knowledge.day, 2)} ${time}`,
    workflow_epoch_cutoff: nowEpoch - workflowDays * 86_400,
    brief_date_cutoff:
      `${pad(brief.year, 4)}-${pad(brief.month, 2)}-${pad(brief.day, 2)}`,
  };
}

// Python datetime.strptime(text, "%Y-%m-%d"): four-digit year,
// one/two-digit month and day, real calendar date. Returns the
// zero-padded ISO form, or null when unparseable (kept, not guessed).
function parseBriefDate(text: unknown): string | null {
  if (typeof text !== "string") return null;
  const match = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(text);
  if (!match) return null;
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  if (year < 1 || month < 1 || month > 12 || day < 1) return null;
  const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
  const monthDays = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  if (day > monthDays[month - 1]) return null;
  return `${pad(year, 4)}-${pad(month, 2)}-${pad(day, 2)}`;
}

export interface BriefVerdict {
  expired_file_indexes: number[];
  expired_run_indexes: number[];
}

export function judgeBriefs(params: Obj): BriefVerdict {
  const cutoff = typeof params.cutoff_date === "string"
    ? params.cutoff_date
    : "";
  const stems = Array.isArray(params.file_stems) ? params.file_stems : [];
  const runDates = Array.isArray(params.run_dates) ? params.run_dates : [];
  const expiredFiles: number[] = [];
  stems.forEach((stem, index) => {
    const iso = parseBriefDate(stem);
    if (iso !== null && iso < cutoff) expiredFiles.push(index);
  });
  const expiredRuns: number[] = [];
  runDates.forEach((raw, index) => {
    // Old shape: the raw string is compared, not the ISO form.
    if (parseBriefDate(raw) !== null && (raw as string) < cutoff) {
      expiredRuns.push(index);
    }
  });
  return {
    expired_file_indexes: expiredFiles,
    expired_run_indexes: expiredRuns,
  };
}

export interface DataRetentionRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Obj;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return; // unbound: envelope bucket carries the call
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchDataRetention(
  request: DataRetentionRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.retention_space_id);
  switch (request.method) {
    case "settings":
      return { ...judgeSettings(params) };
    case "plan":
      return { ...judgePlan(params) };
    case "briefs":
      return { ...judgeBriefs(params) };
    default:
      return fail(
        "unknown_method",
        `unknown data retention method: ${String(request.method)}`,
      );
  }
}

// One-shot test transport: request JSON on stdin, envelope JSON on
// stdout. The persistent sidecar host imports the dispatch instead.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DataRetentionRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchDataRetention(request) }),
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
