import assert from "node:assert/strict";
import test from "node:test";

import { dispatchOpsFleet, OpsFleetCoreError } from "./ops-fleet.ts";

const call = (method: string, params: Record<string, unknown>) =>
  dispatchOpsFleet({ space_id: "global_legacy", method, params }) as any;
const fact = (truthy: boolean, code: number | null) => ({ truthy, code });

test("fleet_ids: bot_id else name else empty", () => {
  const out = call("fleet_ids", {
    empty_code: 0,
    bots: [
      { id: fact(true, 1), name: fact(true, 2) },
      { id: fact(false, null), name: fact(true, 3) },
      { id: fact(false, null), name: fact(false, null) },
    ],
  });
  assert.deepEqual(out.bot_id_codes, [1, 3, 0]);
});

test("fleet_rows: name/state/probation fallbacks and defaults", () => {
  const out = call("fleet_rows", {
    paused_code: 10,
    idle_code: 11,
    promoted_code: 12,
    rows: [
      {
        bot_id_code: 1,
        name: fact(true, 2),
        pump_state: fact(true, 3),
        paused: true,
        taken_over: false,
        probation_state: fact(true, 4),
        probation_error: false,
      },
      {
        bot_id_code: 5,
        name: fact(false, null),
        pump_state: fact(false, null),
        paused: true,
        taken_over: true,
        probation_state: fact(false, null),
        probation_error: false,
      },
      {
        bot_id_code: 6,
        name: fact(false, null),
        pump_state: fact(false, null),
        paused: false,
        taken_over: false,
        probation_state: fact(true, 7),
        probation_error: true,
      },
    ],
  });
  assert.equal(out.count, 3);
  assert.deepEqual(out.rows[0], {
    name_code: 2,
    state_code: 3,
    probation_state_code: 4,
    level_from_probation: true,
    pending_from_probation: true,
    paused: true,
    taken_over: false,
  });
  assert.equal(out.rows[1].name_code, 5);
  assert.equal(out.rows[1].state_code, 10);
  assert.equal(out.rows[1].probation_state_code, 12);
  assert.equal(out.rows[2].state_code, 11);
  assert.equal(out.rows[2].probation_state_code, 12);
  assert.equal(out.rows[2].level_from_probation, false);
  assert.equal(out.rows[2].pending_from_probation, false);
});

test("space guard fail-closed", () => {
  assert.throws(
    () =>
      dispatchOpsFleet({
        space_id: "global_legacy",
        method: "fleet_ids",
        params: { bots: [], empty_code: 0, space_id: "other" },
      }),
    OpsFleetCoreError,
  );
  assert.throws(
    () =>
      dispatchOpsFleet({
        space_id: "",
        method: "fleet_ids",
        params: { bots: [], empty_code: 0 },
      }),
    OpsFleetCoreError,
  );
});
