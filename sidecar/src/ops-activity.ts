// Ops activity core: the ops-console bot-observe and
// task-replay judgement (observe: principal/actor/empty
// fallback match against the bot, state_change exclusion,
// 20-item cap after scanning every event; replay:
// stable sort by float(timestamp or 0), correlation
// filter, step numbers keeping their sorted position)
// as deterministic verdicts. This core stores nothing
// and reads nothing -- Python keeps the audit events,
// pump status and ops store as single truth and passes
// typed facts only: identity-encoded principal / actor /
// bot / correlation / task codes, the system event_type
// string (or its non-string kind), and float-conversion
// outcome facts for timestamps. Bot ids, principal and
// correlation ids, timestamps, outcomes and credentials
// never cross IPC.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/ai/ops_console.py observe_bot / replay_task):
// - The rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the
//   Python copy is deleted. Quirks preserved: observe
//   keeps an event when str(principal_id or actor or "")
//   equals the bot id OR the empty string (unattributed
//   events show for every bot), a truthy principal_id
//   shadows actor even when actor would match, only a
//   string event_type equal to "state_change" is
//   excluded, and the 20 cap slices after the full scan
//   so a non-mapping event anywhere raises
//   AttributeError even past the cap; replay evaluates
//   float(timestamp or 0) for every event in event
//   order before sorting (first bad row / conversion
//   error in event order wins, falsy timestamps never
//   convert and sort as 0), the sort is stable with
//   NaN keys comparing equal to everything (the old
//   Python timsort order), the correlation filter runs
//   after the sort so step numbers keep their sorted
//   position and can skip, and include_all (audit
//   events fetched by correlation in Python) keeps
//   every event. Conversion failures report the Python
//   error name.
// - Fact encoding is Python-side shape conversion only:
//   identity strings become codes (the str() form of a
//   truthy principal/actor value), event_type crosses
//   as its string form or a non-string marker, and
//   float(timestamp) outcomes (finite value, nan/inf
//   kind, or error name) are captured per event; which
//   outcome applies, in which order, is judged only
//   here. Custom objects with side-effecting
//   __bool__/__float__/__str__, non-mapping events with
//   a .get method, and generator event sources
//   (consumed by the adapter's encoding pass) are
//   outside the typed surface.
// - Space guard layer + JSON dispatch are the JARVIS
//   seam: the signed envelope Space must match the
//   params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space.
//   Calls travel under the global_legacy bucket, which
//   grants nothing (the ops console is for the local
//   owner). Sidecar unavailable fails closed in Python:
//   the call raises, no activity view is fabricated.
//   Pump/store reads and item rendering stay Python
//   over this verdict.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class OpsActivityCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OpsActivityCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OpsActivityCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function codeOf(raw: unknown): number {
  return typeof raw === "number" ? raw : -1;
}

interface WhoFact {
  truthy: boolean;
  code: number | null;
}

function asWho(raw: unknown): WhoFact {
  const obj = asObj(raw);
  return {
    truthy: obj.truthy === true,
    code: typeof obj.code === "number" ? obj.code : null,
  };
}

function observe(params: Obj): Record<string, unknown> {
  const botCode = codeOf(params.bot_code);
  const emptyCode = codeOf(params.empty_code);
  const events = Array.isArray(params.events) ? params.events : [];
  const kept: number[] = [];
  for (let index = 0; index < events.length; index += 1) {
    const event = asObj(events[index]);
    if (typeof event.bad === "string") return { error: "AttributeError" };
    const principal = asWho(event.principal);
    const actor = asWho(event.actor);
    const who = principal.truthy
      ? principal.code
      : actor.truthy
        ? actor.code
        : emptyCode;
    if (who !== botCode && who !== emptyCode) continue;
    const eventType = asObj(event.event_type);
    if (eventType.is_str === true && eventType.value === "state_change") {
      continue;
    }
    kept.push(index);
  }
  const capped = kept.slice(0, 20);
  return { kept: capped, count: capped.length, error: null };
}

interface StampFact {
  kind: string;
  value: number | null;
  error: string | null;
}

function asStamp(raw: unknown): StampFact {
  const obj = asObj(raw);
  return {
    kind: typeof obj.kind === "string" ? obj.kind : "finite",
    value: typeof obj.value === "number" ? obj.value : null,
    error: typeof obj.error === "string" ? obj.error : null,
  };
}

function stampKey(stamp: StampFact): number {
  if (stamp.kind === "nan") return NaN;
  if (stamp.kind === "inf") return Infinity;
  if (stamp.kind === "-inf") return -Infinity;
  return stamp.value ?? 0;
}

function replay(params: Obj): Record<string, unknown> {
  const taskCode = codeOf(params.task_code);
  const includeAll = params.include_all === true;
  const events = Array.isArray(params.events) ? params.events : [];
  const keys: number[] = [];
  for (let index = 0; index < events.length; index += 1) {
    const event = asObj(events[index]);
    if (typeof event.bad === "string") return { error: "AttributeError" };
    const stamp = asStamp(event.timestamp);
    if (stamp.error !== null) return { error: stamp.error };
    keys.push(stampKey(stamp));
  }
  const order = events.map((_, index) => index);
  // Stable sort; NaN keys compare equal to everything,
  // matching the old Python timsort order.
  order.sort((a, b) =>
    keys[a] < keys[b] ? -1 : keys[a] > keys[b] ? 1 : 0,
  );
  const steps: Record<string, unknown>[] = [];
  order.forEach((index, position) => {
    const event = asObj(events[index]);
    if (includeAll || codeOf(event.correlation_code) === taskCode) {
      steps.push({ index, step: position + 1 });
    }
  });
  return { steps, count: steps.length, error: null };
}

export interface OpsActivityRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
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

export function dispatchOpsActivity(
  request: OpsActivityRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.ops_activity_space_id);
  switch (request.method) {
    case "observe":
      return observe(params);
    case "replay":
      return replay(params);
    default:
      return fail(
        "unknown_method",
        `unknown ops activity method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OpsActivityRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOpsActivity(request),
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
