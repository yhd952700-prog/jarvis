import assert from "node:assert/strict";
import test from "node:test";
import { dispatchOfflineStatus } from "./offline-status.ts";

function call(
  params: Record<string, unknown>,
  space = "global_legacy",
) {
  return dispatchOfflineStatus({
    space_id: space,
    method: "status",
    params,
  }) as Record<string, unknown>;
}

function reason(params: Record<string, unknown>): string {
  try {
    call(params);
  } catch (error) {
    return (error as { reason: string }).reason;
  }
  throw new Error("expected refusal");
}

test("degraded mode: stub never selected, cloud unavailable", () => {
  assert.deepEqual(
    call({
      online: false,
      backends: [
        { backend: "stub", available: true },
        { backend: "llama_cpp", available: false },
        { backend: "ollama", available: false },
      ],
    }),
    {
      mode: "degraded",
      online: false,
      selected_index: 1,
      local_model_available: false,
      local_capabilities: [
        { name: "local_model", available: false },
        { name: "local_files", available: true },
        { name: "local_scheduler", available: true },
      ],
      cloud_capabilities: [
        { name: "cloud_models", available: false },
        { name: "web_search", available: false },
        { name: "cloud_sync", available: false },
      ],
    },
  );
});

test("online mode and first available real backend wins", () => {
  const plan = call({
    online: true,
    backends: [
      { backend: "llama_cpp", available: false },
      { backend: "stub", available: true },
      { backend: "ollama", available: true },
      { backend: "other", available: true },
    ],
  });
  assert.equal(plan.mode, "online");
  assert.equal(plan.selected_index, 2);
  assert.equal(plan.local_model_available, true);
  assert.deepEqual(
    (plan.cloud_capabilities as Record<string, unknown>[]).map(
      (cap) => cap.available,
    ),
    [true, true, true],
  );
});

test("no real backend selects none; stub spelling is exact", () => {
  const none = call({
    online: false,
    backends: [{ backend: "stub", available: true }],
  });
  assert.equal(none.selected_index, -1);
  assert.equal(none.local_model_available, false);
  // Only the exact harness id "stub" is the test double.
  const capitalised = call({
    online: false,
    backends: [{ backend: "Stub", available: true }],
  });
  assert.equal(capitalised.selected_index, 0);
  assert.equal(capitalised.local_model_available, true);
  assert.equal(call({ online: true, backends: [] }).selected_index, -1);
});

test("space guard and unknown method fail closed", () => {
  assert.equal(
    reason({ online: true, backends: [], space_id: "other" }),
    "space_mismatch",
  );
  assert.equal(
    reason({ online: true, backends: [], offline_status_space_id: "x" }),
    "space_mismatch",
  );
  assert.throws(
    () =>
      dispatchOfflineStatus({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    /unknown offline status method/,
  );
  assert.throws(
    () =>
      dispatchOfflineStatus({
        space_id: " ",
        method: "status",
        params: {},
      }),
    /space_id is required/,
  );
});
