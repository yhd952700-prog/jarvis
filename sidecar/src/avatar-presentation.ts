// Avatar presentation judgement core: the 14-mascot x 13-state
// badge / animation / reduced-motion mapping, the collaborating
// activity badge and which detail fields surface per state, as
// deterministic verdicts. This core stores nothing and renders
// nothing -- Python keeps the avatar identity, the state engine,
// STATE_LABELS_ZH (the one label authority, filled in locally)
// and the detail values as single truth, and passes typed facts
// only: mascot index (0 = unknown/placeholder, 1..14 family),
// state enum and the collaborating-activity boolean, batched so
// a full snapshot / matrix is one IPC call. An avatar_id, a bot
// id, a waiting prompt, a blocked reason and a waiting-on name
// never cross IPC.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in
// src/avatar_state/presentation.py):
// - The presentation rules are JARVIS's own judgement, moved
//   here verbatim so the verdict has ONE authority; the Python
//   copy is deleted. Quirks preserved: an unknown mascot still
//   gets the state presentation (placeholder), collaborating is
//   an activity badge on top of the state (not a 14th state),
//   waiting_for_input surfaces waiting_prompt, blocked surfaces
//   blocked_reason + blocked_waiting_on, every other state
//   surfaces no detail field, reduced motion is always the
//   mascot-static class plus the per-state static badge.
// - label_zh is deliberately NOT judged here: the engine's
//   STATE_LABELS_ZH stays the one label authority and Python
//   fills it in locally, so the label has no second copy.
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: a non-array or
//   oversized batch, a mascot index outside 0..14, an unknown
//   state and a non-boolean collaborating flag are refused,
//   never silently judged.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls travel under the global_legacy
//   bucket, which grants nothing (presentation is global).
//   Sidecar unavailable fails closed in Python: the call raises
//   and no presentation is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class AvatarPresentationCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "AvatarPresentationCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new AvatarPresentationCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

// state -> [badge icon, tone, animation class, static badge]
const STATE_PRESENTATION: Record<string, [string, string, string, string]> = {
  idle: ["dot", "neutral", "mascot-anim-idle", "待命"],
  listening: ["ear", "info", "mascot-anim-listening", "聆听"],
  thinking: ["thought", "info", "mascot-anim-thinking", "思考"],
  planning: ["list", "info", "mascot-anim-planning", "规划"],
  working: ["gear", "active", "mascot-anim-working", "工作中"],
  tool_running: ["wrench", "active", "mascot-anim-tool", "工具运行"],
  awaiting_approval: ["shield", "attention", "mascot-anim-awaiting", "等待审批"],
  waiting_for_input: ["question", "attention", "mascot-anim-waiting-input", "等待输入"],
  blocked: ["barrier", "warning", "mascot-anim-blocked", "受阻"],
  completed: ["check", "success", "mascot-anim-completed", "已完成"],
  error: ["alert", "danger", "mascot-anim-error", "异常"],
  paused: ["pause", "muted", "mascot-anim-paused", "已暂停"],
  offline: ["offline", "muted", "mascot-anim-offline", "离线"],
};

const COLLABORATING_BADGE = {
  activity: "collaborating",
  label_zh: "协作中",
  icon: "people",
  tone: "active",
  animation_class: "mascot-anim-collaborating",
  reduced_motion_class: "mascot-static",
  static_badge: "协作中",
};

const MAX_BATCH = 4096;

function presentOne(item: unknown): Record<string, unknown> {
  const obj = asObj(item);
  const mascot = obj.mascot_index;
  if (
    typeof mascot !== "number" ||
    !Number.isInteger(mascot) ||
    mascot < 0 ||
    mascot > 14
  ) {
    return fail(
      "avatar_presentation_invalid",
      `mascot_index must be an integer in 0..14 (got ${String(mascot)})`,
    );
  }
  const state = obj.state;
  if (typeof state !== "string" || !(state in STATE_PRESENTATION)) {
    return fail(
      "avatar_presentation_invalid",
      `unknown avatar state: ${String(state)}`,
    );
  }
  const collaborating = obj.activity_collaborating;
  if (typeof collaborating !== "boolean") {
    return fail(
      "avatar_presentation_invalid",
      "activity_collaborating must be a boolean",
    );
  }
  const [icon, tone, animationClass, staticBadge] = STATE_PRESENTATION[state];
  return {
    state,
    badge: { icon, tone },
    animation_class: animationClass,
    reduced_motion_class: "mascot-static",
    static_badge: staticBadge,
    activity_badge: collaborating ? { ...COLLABORATING_BADGE } : null,
    detail_keys:
      state === "waiting_for_input"
        ? ["waiting_prompt"]
        : state === "blocked"
          ? ["blocked_reason", "blocked_waiting_on"]
          : [],
  };
}

function present(params: Obj): Record<string, unknown> {
  const items = params.items;
  if (!Array.isArray(items) || items.length > MAX_BATCH) {
    return fail(
      "avatar_presentation_invalid",
      `items must be an array of at most ${MAX_BATCH}`,
    );
  }
  return { presentations: items.map(presentOne) };
}

export interface AvatarPresentationRequest {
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

export function dispatchAvatarPresentation(
  request: AvatarPresentationRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.avatar_presentation_space_id);
  switch (request.method) {
    case "present":
      return present(params);
    default:
      return fail(
        "unknown_method",
        `unknown avatar presentation method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AvatarPresentationRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchAvatarPresentation(request),
      }),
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
