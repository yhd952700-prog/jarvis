import assert from "node:assert/strict";
import test from "node:test";

import {
  CenterStatusCoreError,
  dispatchCenterStatus,
} from "./center-status-judgement.ts";

function call(params: Record<string, unknown> = {}) {
  return dispatchCenterStatus({
    space_id: "global_legacy",
    method: "center_status_judgement",
    params,
  });
}

test("connected phase", () => {
  assert.deepEqual(
    call({ phase: "connected", center_is_none: true }),
    { action: "false" },
  );
  assert.deepEqual(
    call({
      phase: "connected",
      center_is_none: false,
      probe_error: true,
    }),
    { action: "false" },
  );
  assert.deepEqual(
    call({
      phase: "connected",
      center_is_none: false,
      probe_error: false,
    }),
    { action: "probe_result" },
  );
  // Missing facts are not true: probe result passes.
  assert.deepEqual(call({ phase: "connected" }), {
    action: "probe_result",
  });
});

test("status dict phase", () => {
  const keys = [
    "configured",
    "status",
    "route",
    "route_label",
    "risk",
    "source",
    "missing",
    "setup_steps",
  ];
  assert.deepEqual(
    call({ phase: "status_dict", configured_truthy: true }),
    {
      action: "status_dict",
      status: "configured",
      route: "official_api",
      risk: "low",
      keys,
    },
  );
  assert.deepEqual(
    call({ phase: "status_dict", configured_truthy: false }),
    {
      action: "status_dict",
      status: "not_configured",
      route: "official_api",
      risk: "low",
      keys,
    },
  );
  assert.equal(
    call({ phase: "status_dict" }).status,
    "not_configured",
  );
});

test("space guard and bad phase/method", () => {
  assert.throws(
    () =>
      dispatchCenterStatus({
        space_id: "sp1",
        method: "center_status_judgement",
        params: { phase: "connected", space_id: "sp2" },
      }),
    CenterStatusCoreError,
  );
  assert.deepEqual(
    dispatchCenterStatus({
      space_id: "sp1",
      method: "center_status_judgement",
      params: {
        phase: "connected",
        center_status_space_id: "sp1",
        center_is_none: true,
      },
    }),
    { action: "false" },
  );
  assert.throws(() => call({ phase: "nope" }), CenterStatusCoreError);
  assert.throws(
    () =>
      dispatchCenterStatus({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      }),
    CenterStatusCoreError,
  );
  assert.throws(
    () =>
      dispatchCenterStatus({
        method: "center_status_judgement",
        params: { phase: "connected" },
      }),
    CenterStatusCoreError,
  );
});
