// Bot patrol stall + restart-guard judgement core: given one resident
// pump's status snapshot, the dispatch-queue status, the emergency-stop
// fact and the patrol's persisted observation state, judge whether the
// Bot is protected (never restart), terminally stopped, fine, or
// stalled (loop_dead / never_started / stopped_with_pending_work /
// no_progress); and given the restart history + probation fact, judge
// the restart guardrail (window cap with probation stricter, escalate
// once per window, exponential backoff, or restart). Deterministic
// judgement only: this core keeps no state, touches no pump, sends no
// notice -- Python keeps the persisted patrol state, the pumps, audit
// and notifications as single truth and applies the verdict.
//
// Upstream provenance: heartbeat watchdog decision form after
// Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/db/src/schema/heartbeat_run_watchdog_decisions.ts and
// doc/TASK-WATCHDOG.md. Directory-level licence: packages/db and
// packages/shared package.json declare "license": "MIT", covered by
// the repository root LICENSE (MIT); no upstream root NOTICE, no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/ai/bot_patrol.py):
// - The stall criteria, protected/terminal sets, progress-snapshot
//   fingerprint, window cap / probation cap / backoff / escalation
//   window rules are JARVIS's own judgement, moved here verbatim so
//   patrol judgement has ONE authority; the Python copy is deleted.
//   The snapshot fingerprint keeps the exact Python
//   json.dumps(sort_keys=True) + sha256[:16] byte form so persisted
//   patrol_state.json snapshots stay comparable across the port (a
//   changed fingerprint would silently reset every no-progress
//   clock). Integer-valued numbers serialise as Python ints; the
//   real pump reports monthly_tokens_used / queue counts as ints.
// - assess_pump used to mutate bot_state in place; the core returns
//   the resulting snapshot/snapshot_since and the Python adapter
//   applies them to its persisted state (state truth stays Python).
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), a payload
//   claiming a Space must claim the envelope Space, and an
//   explicitly unbound call (pump with no space_id) travels under
//   the global_legacy bucket (routines precedent). The bucket
//   grants nothing. Sidecar unavailable fails closed in Python:
//   no verdict is fabricated and no Bot is restarted.

import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class BotPatrolError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "BotPatrolError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new BotPatrolError(reason, message);
}

// Terminal stop reasons: normal completion / budget breaker, never
// restarted. Terminal goal states do not count as pending work.
const TERMINAL_STOP_REASONS = new Set(["goal_complete", "budget_exceeded"]);
const TERMINAL_GOALS = new Set(["completed", "failed", "cancelled"]);

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function strOrEmpty(value: unknown): string {
  return value ? String(value) : "";
}

// Python int(value or 0): falsy -> 0, numbers cut toward zero, numeric
// strings parse, anything else raised (patrol error entry).
function intOrZero(value: unknown, field: string): number {
  if (!value) return 0;
  if (typeof value === "number" && Number.isFinite(value)) {
    return Math.trunc(value);
  }
  if (typeof value === "string" && /^[+-]?\d+$/.test(value.trim())) {
    return Number.parseInt(value.trim(), 10);
  }
  return fail("bad_params", `${field} must be an integer`);
}

function finiteNumber(value: unknown, field: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    fail("bad_params", `${field} must be a number`);
  }
  return value as number;
}

function hasPendingWork(pump: Obj, queue: Obj): boolean {
  const tracked = asObj(pump.tracked_goals);
  for (const goalState of Object.values(tracked)) {
    if (!TERMINAL_GOALS.has(goalState as string)) return true;
  }
  if (intOrZero(queue.queued, "queue_status.queued") > 0) return true;
  if (intOrZero(pump.deferred, "pump_status.deferred") > 0) return true;
  return false;
}

// Python json.dumps(value, sort_keys=True, default=str) byte form:
// ", " / ": " separators, ensure_ascii escaping, code-point key sort.
function pyJsonString(value: string): string {
  let out = '"';
  for (let i = 0; i < value.length; i += 1) {
    const code = value.charCodeAt(i);
    const ch = value[i];
    if (ch === '"') out += '\\"';
    else if (ch === "\\") out += "\\\\";
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else if (ch === "\b") out += "\\b";
    else if (ch === "\f") out += "\\f";
    else if (code < 0x20 || code >= 0x7f) {
      out += `\\u${code.toString(16).padStart(4, "0")}`;
    } else out += ch;
  }
  return `${out}"`;
}

function compareCodePoints(a: string, b: string): number {
  const ai = [...a];
  const bi = [...b];
  for (let i = 0; i < Math.min(ai.length, bi.length); i += 1) {
    const diff = (ai[i].codePointAt(0) ?? 0) - (bi[i].codePointAt(0) ?? 0);
    if (diff !== 0) return diff;
  }
  return ai.length - bi.length;
}

function pyJson(value: unknown): string {
  if (value === null || value === undefined) return "null";
  if (value === true) return "true";
  if (value === false) return "false";
  if (typeof value === "number") {
    return Number.isInteger(value) ? String(value) : String(value);
  }
  if (typeof value === "string") return pyJsonString(value);
  if (Array.isArray(value)) {
    return `[${value.map((item) => pyJson(item)).join(", ")}]`;
  }
  if (typeof value === "object") {
    const entries = Object.entries(value as Obj).sort(([a], [b]) =>
      compareCodePoints(a, b),
    );
    const body = entries
      .map(([key, item]) => `${pyJsonString(key)}: ${pyJson(item)}`)
      .join(", ");
    return `{${body}}`;
  }
  // Python default=str for anything else.
  return pyJsonString(String(value));
}

export function progressSnapshot(pump: Obj, queue: Obj): string {
  const material = {
    tracked: asObj(pump.tracked_goals),
    monthly_tokens: pump.monthly_tokens_used || 0,
    current: pump.current_item_id ?? null,
    q_running: queue.running ?? null,
    q_queued: queue.queued ?? null,
  };
  return createHash("sha256").update(pyJson(material), "utf8")
    .digest("hex").slice(0, 16);
}

export interface PatrolVerdict {
  bot_id: string;
  verdict: string;
  reason: string;
  snapshot: string | null;
  snapshot_since: number | null;
}

export function assessPump(params: Obj): PatrolVerdict {
  const pump = asObj(params.pump_status);
  const queue = asObj(params.queue_status);
  const botState = asObj(params.bot_state);
  const now = finiteNumber(params.now, "now");
  const stallSeconds = finiteNumber(params.stall_seconds, "stall_seconds");
  const botId = strOrEmpty(pump.bot_id);
  const state = strOrEmpty(pump.state);
  const stopReason = pump.stop_reason;
  const priorSnapshot = typeof botState.snapshot === "string"
    ? botState.snapshot
    : null;
  const priorSince = typeof botState.snapshot_since === "number"
    ? botState.snapshot_since
    : null;
  const early = (verdict: string, reason: string): PatrolVerdict => ({
    bot_id: botId,
    verdict,
    reason,
    snapshot: priorSnapshot,
    snapshot_since: priorSince,
  });
  if (params.estop_active) return early("protected", "emergency_stop");
  if (state === "suspended") return early("protected", "suspended_paused");
  if (state === "stopped" && TERMINAL_STOP_REASONS.has(stopReason as string)) {
    return early("terminal", String(stopReason));
  }

  const pending = hasPendingWork(pump, queue);
  const snapshot = progressSnapshot(pump, queue);
  // Stored observation: rewritten only when the snapshot changes.
  // The judgement clock falls back to now for a missing/zero stored
  // instant (Python float(bot_state.get("snapshot_since") or now))
  // without overwriting the stored value.
  const snapshotSince = priorSnapshot !== snapshot ? now : priorSince;
  const judgementSince = snapshotSince || now;
  const judged = (verdict: string, reason: string): PatrolVerdict => ({
    bot_id: botId,
    verdict,
    reason,
    snapshot,
    snapshot_since: snapshotSince,
  });
  if (!pending) return judged("ok", "no_pending_work");
  if (state === "stopped") {
    return judged("stalled", "stopped_with_pending_work");
  }
  if (!pump.resident && pump.started_at !== null &&
    pump.started_at !== undefined) {
    return judged("stalled", "loop_dead");
  }
  if (!pump.resident && state === "idle") {
    // Registered but never started (or stopped back to idle) with
    // work waiting: equally stalled.
    return judged("stalled", "never_started");
  }
  if (state === "running" && now - judgementSince >= stallSeconds) {
    return judged("stalled", "no_progress");
  }
  return judged("ok", "progressing");
}

export interface RestartGuard {
  action: string;
  recent_restarts: number[];
  restarts_in_window: number;
  window_bucket: number | null;
  escalate_notify: boolean;
  backoff_seconds: number | null;
}

export function restartGuard(params: Obj): RestartGuard {
  const now = finiteNumber(params.now, "now");
  const windowSeconds = finiteNumber(params.window_seconds, "window_seconds");
  const maxRestarts = finiteNumber(params.max_restarts, "max_restarts");
  const probationMax = finiteNumber(
    params.probation_max_restarts,
    "probation_max_restarts",
  );
  const baseBackoff = finiteNumber(
    params.base_backoff_seconds,
    "base_backoff_seconds",
  );
  const probation = strOrEmpty(params.probation);
  const rawRestarts = Array.isArray(params.restarts) ? params.restarts : [];
  const recent = rawRestarts
    .map((stamp, index) => finiteNumber(stamp, `restarts[${index}]`))
    .filter((stamp) => now - stamp < windowSeconds);
  // Probation Bots restart under stricter discipline; the restart
  // only revives the pump loop, dispatch still passes its own gate.
  const cap = probation === "probation" || probation === "supervised"
    ? probationMax
    : maxRestarts;
  if (recent.length >= cap) {
    const bucket = Math.floor(now / windowSeconds);
    return {
      action: "escalated",
      recent_restarts: recent,
      restarts_in_window: recent.length,
      window_bucket: bucket,
      escalate_notify: params.escalated_window !== bucket,
      backoff_seconds: null,
    };
  }
  const backoff = baseBackoff * 2 ** recent.length;
  if (recent.length > 0 && now - recent[recent.length - 1] < backoff) {
    return {
      action: "backoff_wait",
      recent_restarts: recent,
      restarts_in_window: recent.length,
      window_bucket: null,
      escalate_notify: false,
      backoff_seconds: backoff,
    };
  }
  return {
    action: "restart",
    recent_restarts: recent,
    restarts_in_window: recent.length,
    window_bucket: null,
    escalate_notify: false,
    backoff_seconds: backoff,
  };
}

// Goal-watch judgement (V3 proactive, Paperclip heartbeat watchdog
// form): one goal snapshot -> terminal | overdue | stalled | ok.
// Deterministic only; Python collects goals, persists state, notifies.
export function assessGoalWatch(params: Obj): Record<string, unknown> {
  const now = finiteNumber(params.now, "now");
  const stallSeconds = finiteNumber(params.stall_seconds ?? 86400, "stall_seconds");
  const state = strOrEmpty(params.state).toLowerCase();
  if (TERMINAL_GOALS.has(state) || state === "completed_unattributed" || state === "interrupted") {
    return { verdict: "terminal", reason: state };
  }
  const dueAt = typeof params.due_at === "number" && Number.isFinite(params.due_at) ? params.due_at : null;
  if (dueAt !== null && dueAt <= now) {
    return { verdict: "overdue", reason: "due_at_passed", overdue_seconds: now - dueAt };
  }
  const last = typeof params.last_progress_at === "number" && Number.isFinite(params.last_progress_at)
    ? params.last_progress_at
    : (typeof params.created_at === "number" && Number.isFinite(params.created_at) ? params.created_at : null);
  if (last !== null && now - last >= stallSeconds) {
    return { verdict: "stalled", reason: "no_progress", idle_seconds: now - last };
  }
  return { verdict: "ok", reason: "" };
}

export interface BotPatrolRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Obj;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return; // unbound: envelope bucket carries the call
  if (space !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match the signed envelope space");
  }
}

export function dispatchBotPatrol(
  request: BotPatrolRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.bot_space_id);
  switch (request.method) {
    case "assess_pump":
      return { ...assessPump(params) };
    case "goal_watch":
      return { ...assessGoalWatch(params) };
    case "restart_guard":
      return { ...restartGuard(params) };
    default:
      return fail(
        "unknown_method",
        `unknown bot patrol method: ${String(request.method)}`,
      );
  }
}

// One-shot test transport: request JSON on stdin, envelope JSON on
// stdout. The persistent sidecar host imports the dispatch instead.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(readFileSync(0, "utf8")) as BotPatrolRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchBotPatrol(request) }),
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
