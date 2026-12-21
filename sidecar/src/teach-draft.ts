// Teach draft core: the teach-mode draft judgement
// (recording noise filter -- mouse_move interval /
// distance merging and adjacent wait merging with
// stats; event summarisation into draft steps --
// typing runs merged into one manual-input step, pure
// moves form no step, per-kind step formation, risky
// key judgement, empty / too-many-steps gates; draft
// risk selection order) as a deterministic unit plan.
// This core stores nothing and reads nothing -- Python
// keeps events, drafts and writes as single truth and
// passes typed facts only: kind categories, numeric
// conversion outcomes for ts / x / y / seconds /
// typing length, presence booleans for url / target /
// key, the risky-key outcome, and title containment
// outcomes. Event bodies, typed text, urls, labels,
// keys and step titles never cross IPC; Python refills
// wording and event objects locally by verdict code.
// Redaction stays in Python and runs before facts are
// extracted, so no plaintext ever reaches this core.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/tasks/teach.py filter_events / summarize_events /
// draft_risks): the rules are JARVIS's own judgement,
// moved here verbatim so teach draft formation has ONE
// authority; the Python copy is deleted. Quirks
// preserved: a move run's last point always survives,
// dropped-move counting only counts a replaced pending
// point, wait merging swallows seconds conversion
// errors and keeps the previous value, typing steps
// force manual input + approval, unknown kinds form
// no step, and deleted-code errors surface at their
// deleted positions via replay descriptors (Python
// re-raises locally for the exact message; the branch
// decision is this core's). Sidecar unavailable fails
// closed in Python: no draft is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// draft judgement is over already-read facts, so calls
// travel under the global_legacy envelope bucket; the
// signed envelope Space must match the params Space
// (enforced in server.ts), and a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class TeachDraftCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "TeachDraftCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new TeachDraftCoreError(reason, message, params);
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

interface NumOutcome {
  state: string;
  text: string;
  error: string;
  typeName: string;
}

function numOutcome(value: unknown): NumOutcome {
  const obj = asObj(value);
  return {
    state: typeof obj.state === "string" ? obj.state : "error",
    text: typeof obj.text === "string" ? obj.text : "",
    error: typeof obj.error === "string" ? obj.error : "type",
    typeName: typeof obj.type_name === "string" ? obj.type_name : "object",
  };
}

function numValue(outcome: NumOutcome): number {
  if (outcome.text === "inf") return Infinity;
  if (outcome.text === "-inf") return -Infinity;
  if (outcome.text === "nan") return NaN;
  return Number(outcome.text);
}

const MOVE_MIN_INTERVAL_S = 0.1;
const MOVE_MIN_DISTANCE_PX = 4.0;

interface KeptEntry {
  index: number;
  mergedSeconds: string | null;
  mergedFrom: number[];
}

function errorVerdict(
  error: string,
  index: number,
  field: string,
): Record<string, unknown> {
  return { state: "error", error, index, field };
}

function filterVerdict(p: Obj): Record<string, unknown> {
  const events = asList(p.events);
  const kept: KeptEntry[] = [];
  let movesDropped = 0;
  let waitsMerged = 0;
  let lastMove: number | null = null;
  let pendingMove: number | null = null;

  const flushMove = (): void => {
    if (pendingMove !== null) {
      kept.push({ index: pendingMove, mergedSeconds: null, mergedFrom: [] });
      lastMove = pendingMove;
      pendingMove = null;
    }
  };

  for (let i = 0; i < events.length; i += 1) {
    const event = events[i];
    if (event.is_dict !== true) {
      return errorVerdict("replay_kind", i, "kind");
    }
    if (event.kind_state !== "present") {
      return errorVerdict("replay_kind", i, "kind");
    }
    const kind = typeof event.kind === "string" ? event.kind : null;
    if (kind === "mouse_move") {
      if (lastMove === null && pendingMove === null) {
        pendingMove = i;
        continue;
      }
      const anchor = pendingMove !== null ? pendingMove : (lastMove as number);
      const tsEvent = numOutcome(event.ts);
      if (tsEvent.state !== "value") {
        return errorVerdict("replay_float", i, "ts");
      }
      const tsAnchor = numOutcome(events[anchor].ts);
      if (tsAnchor.state !== "value") {
        return errorVerdict("replay_float", anchor, "ts");
      }
      const dt = numValue(tsEvent) - numValue(tsAnchor);
      let dist = MOVE_MIN_DISTANCE_PX;
      const anchorEvent = events[anchor];
      // Deleted order: dx reads event params/x then anchor
      // params/x, dy likewise; float() TypeError/ValueError
      // was caught (dist stays at the threshold), but a
      // missing/non-dict params raised KeyError/AttributeError
      // straight through -- replay those at their positions.
      if (event.params_state !== "dict") {
        return errorVerdict("replay_params_get", i, "params");
      }
      const xEvent = numOutcome(event.x);
      if (xEvent.state === "value") {
        if (anchorEvent.params_state !== "dict") {
          return errorVerdict("replay_params_get", anchor, "params");
        }
        const xAnchor = numOutcome(anchorEvent.x);
        const yEvent = numOutcome(event.y);
        const yAnchor = numOutcome(anchorEvent.y);
        if (
          xAnchor.state === "value" &&
          yEvent.state === "value" && yAnchor.state === "value"
        ) {
          const dx = numValue(xEvent) - numValue(xAnchor);
          const dy = numValue(yEvent) - numValue(yAnchor);
          dist = Math.pow(dx * dx + dy * dy, 0.5);
        }
      }
      if (dt < MOVE_MIN_INTERVAL_S && dist < MOVE_MIN_DISTANCE_PX) {
        if (pendingMove !== null) movesDropped += 1;
        pendingMove = i;
        continue;
      }
      flushMove();
      pendingMove = i;
      continue;
    }
    flushMove();
    lastMove = null;
    const lastKept = kept.length ? kept[kept.length - 1] : null;
    const lastKind = lastKept
      ? (typeof events[lastKept.index].kind === "string"
          ? (events[lastKept.index].kind as string)
          : null)
      : null;
    if (kind === "wait" && lastKept !== null && lastKind === "wait") {
      const prevEvent = events[lastKept.index];
      if (prevEvent.params_state !== "dict") {
        return errorVerdict("replay_params_dict", lastKept.index, "params");
      }
      let mergedSeconds = lastKept.mergedSeconds;
      const prevSeconds = mergedSeconds !== null
        ? { state: "value", text: mergedSeconds, error: "", typeName: "float" }
        : numOutcome(prevEvent.seconds);
      // Deleted merge try evaluated float(prev seconds)
      // first: its failure was caught and event params was
      // never read. With prev readable, a missing/non-dict
      // event params raised KeyError/AttributeError through.
      if (prevSeconds.state === "value" && event.params_state !== "dict") {
        return errorVerdict("replay_params_get", i, "params");
      }
      const eventSeconds = numOutcome(event.seconds);
      if (
        prevSeconds.state === "value" &&
        eventSeconds.state === "value"
      ) {
        mergedSeconds = String(
          numValue(prevSeconds) + numValue(eventSeconds),
        );
      }
      kept[kept.length - 1] = {
        index: lastKept.index,
        mergedSeconds,
        mergedFrom: [...lastKept.mergedFrom, i],
      };
      waitsMerged += 1;
      continue;
    }
    kept.push({ index: i, mergedSeconds: null, mergedFrom: [] });
  }
  flushMove();
  return {
    state: "ok",
    kept: kept.map((entry) => ({
      index: entry.index,
      merged_seconds: entry.mergedSeconds,
      merged_from: entry.mergedFrom,
    })),
    stats: {
      raw_count: events.length,
      kept_count: kept.length,
      mouse_move_dropped: movesDropped,
      wait_merged: waitsMerged,
      move_min_interval_s: MOVE_MIN_INTERVAL_S,
      move_min_distance_px: MOVE_MIN_DISTANCE_PX,
    },
  };
}

interface StepVerdict {
  step_kind: string;
  event_indices: number[];
  buffer_kind: string;
  total_chars: string;
  risky: boolean;
}

function summarizeVerdict(p: Obj): Record<string, unknown> {
  const events = asList(p.events);
  const steps: StepVerdict[] = [];
  let buffer: number[] = [];
  let bufferKind = "";

  const flush = (): Record<string, unknown> | null => {
    if (!buffer.length) return null;
    let total = 0n;
    for (const index of buffer) {
      const event = events[index];
      if (event.marker_state === "params_other") {
        return errorVerdict("replay_params_get", index, "params");
      }
      if (event.marker_state === "redaction" || event.marker_state === "str") {
        const length = numOutcome(event.marker_length);
        if (length.state !== "value") {
          return errorVerdict("replay_marker_length", index, "length");
        }
        total += BigInt(length.text);
      }
    }
    steps.push({
      step_kind: "typing",
      event_indices: [...buffer],
      buffer_kind: bufferKind,
      total_chars: total.toString(),
      risky: false,
    });
    buffer = [];
    bufferKind = "";
    return null;
  };

  for (let i = 0; i < events.length; i += 1) {
    const event = events[i];
    if (event.is_dict !== true || event.kind_state !== "present") {
      return errorVerdict("replay_kind", i, "kind");
    }
    if (event.params_state === "absent") {
      return errorVerdict("replay_params", i, "params");
    }
    const seq = numOutcome(event.seq);
    if (seq.state !== "value") {
      return errorVerdict("replay_seq", i, "_seq");
    }
    const kind = typeof event.kind === "string" ? event.kind : null;
    if (kind === "key_text" || kind === "browser_type") {
      if (buffer.length && bufferKind !== kind) {
        const err = flush();
        if (err) return err;
      }
      bufferKind = kind;
      buffer.push(i);
      continue;
    }
    const err = flush();
    if (err) return err;
    if (kind === "mouse_move") continue;
    const stepKinds: Record<string, string> = {
      browser_navigate: "navigate",
      mouse_click: "click",
      browser_click: "click",
      key_press: "key",
      scroll: "scroll",
      wait: "wait",
    };
    if (kind === null || !(kind in stepKinds)) continue;
    if (event.params_state !== "dict") {
      return errorVerdict("replay_params_get", i, "params");
    }
    steps.push({
      step_kind: stepKinds[kind],
      event_indices: [i],
      buffer_kind: "",
      total_chars: "0",
      risky: kind === "key_press" && event.key_risky === true,
    });
  }
  const err = flush();
  if (err) return err;
  if (!steps.length) {
    return { state: "error", error: "empty_recording", index: -1, field: "" };
  }
  if (steps.length > 50) {
    return { state: "error", error: "too_many_steps", index: -1, field: "" };
  }
  return { state: "ok", steps };
}

function risksVerdict(p: Obj): Record<string, unknown> {
  const steps = asList(p.steps);
  const titles: Obj[] = [];
  for (let i = 0; i < steps.length; i += 1) {
    const step = steps[i];
    if (step.is_dict !== true) {
      return errorVerdict("replay_step_get", i, "risk");
    }
    const risk = typeof step.risk === "string" ? step.risk : null;
    if (risk === "medium" || risk === "high") {
      if (step.title_hashable !== true) {
        return errorVerdict("replay_title_hash", i, "title");
      }
      titles.push(step);
    }
  }
  // Deleted code iterated a set of titles; extraction
  // supplies each title's set-iteration rank so the first
  // non-iterable title raises at its deleted position.
  const byRank = [...titles].sort(
    (a, b) => Number(a.title_rank ?? 0) - Number(b.title_rank ?? 0),
  );
  // Deleted any() short-circuits: a non-iterable title
  // raises only when reached before a matching title.
  const codes: string[] = [];
  for (const step of byRank) {
    if (step.title_state === "other") {
      return errorVerdict(
        "replay_title_contains",
        steps.indexOf(step),
        "title",
      );
    }
    if (step.title_input === true) {
      codes.push("typing");
      break;
    }
  }
  for (const step of byRank) {
    if (step.title_state === "other") {
      return errorVerdict(
        "replay_title_contains",
        steps.indexOf(step),
        "title",
      );
    }
    if (step.title_nav === true) {
      codes.push("navigate");
      break;
    }
  }
  if (steps.some((step) => step.approval_truthy === true)) {
    codes.push("approval");
  }
  codes.push("first_run");
  return { state: "ok", risk_codes: codes };
}

export interface TeachDraftRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchTeachDraft(
  request: TeachDraftRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.teach_draft_space_id);
  switch (request.method) {
    case "filter":
      return filterVerdict(params);
    case "summarize":
      return summarizeVerdict(params);
    case "risks":
      return risksVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown teach draft method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as TeachDraftRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchTeachDraft(request),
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
