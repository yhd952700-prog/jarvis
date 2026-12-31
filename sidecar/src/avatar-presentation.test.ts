import assert from "node:assert/strict";
import test from "node:test";

import {
  AvatarPresentationCoreError,
  dispatchAvatarPresentation,
} from "./avatar-presentation.ts";

function present(items: unknown[]) {
  return dispatchAvatarPresentation({
    space_id: "global_legacy",
    method: "present",
    params: { items },
  }).presentations as Record<string, unknown>[];
}

test("state presentation mapping is verbatim", () => {
  const [idle, working, blocked] = present([
    { mascot_index: 1, state: "idle", activity_collaborating: false },
    { mascot_index: 14, state: "working", activity_collaborating: true },
    { mascot_index: 0, state: "blocked", activity_collaborating: false },
  ]);
  assert.deepEqual(idle, {
    state: "idle",
    badge: { icon: "dot", tone: "neutral" },
    animation_class: "mascot-anim-idle",
    reduced_motion_class: "mascot-static",
    static_badge: "待命",
    activity_badge: null,
    detail_keys: [],
  });
  assert.equal(
    (working.activity_badge as Record<string, unknown>).label_zh,
    "协作中",
  );
  assert.deepEqual(blocked.detail_keys, [
    "blocked_reason",
    "blocked_waiting_on",
  ]);
});

test("waiting surfaces only waiting_prompt, batch order kept", () => {
  const out = present([
    { mascot_index: 3, state: "waiting_for_input", activity_collaborating: false },
    { mascot_index: 3, state: "error", activity_collaborating: false },
  ]);
  assert.deepEqual(out[0].detail_keys, ["waiting_prompt"]);
  assert.equal(out[1].static_badge, "异常");
});

test("out-of-domain inputs refuse fail-closed", () => {
  for (const items of [
    [{ mascot_index: 15, state: "idle", activity_collaborating: false }],
    [{ mascot_index: 1.5, state: "idle", activity_collaborating: false }],
    [{ mascot_index: 1, state: "nope", activity_collaborating: false }],
    [{ mascot_index: 1, state: "idle", activity_collaborating: "yes" }],
  ]) {
    assert.throws(
      () => present(items),
      (e: unknown) =>
        e instanceof AvatarPresentationCoreError &&
        e.reason === "avatar_presentation_invalid",
    );
  }
  assert.throws(
    () =>
      dispatchAvatarPresentation({
        space_id: "global_legacy",
        method: "present",
        params: { items: "x" },
      }),
    AvatarPresentationCoreError,
  );
});

test("space claim must match the envelope", () => {
  assert.throws(
    () =>
      dispatchAvatarPresentation({
        space_id: "global_legacy",
        method: "present",
        params: { items: [], avatar_presentation_space_id: "other" },
      }),
    (e: unknown) =>
      e instanceof AvatarPresentationCoreError &&
      e.reason === "space_mismatch",
  );
});
