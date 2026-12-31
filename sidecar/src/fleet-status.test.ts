import assert from "node:assert/strict";
import test from "node:test";

import { dispatchFleetStatus } from "./fleet-status.ts";

function aggregate(params: Record<string, unknown>) {
  return dispatchFleetStatus({
    space_id: "global_legacy",
    method: "aggregate",
    params,
  });
}

const base = {
  probation_code: 0,
  supervised_code: 1,
  promoted_code: 2,
  terminal_codes: [3, 4],
};

test("counts and headline", () => {
  const out = aggregate({
    ...base,
    bots: [{ state: 0 }, { state: 0 }, { state: 1 }, { state: 2 }, { state: 9 }],
    routines: [
      { enabled: true, auto_paused: false, first_run_pending: true },
      { enabled: false, auto_paused: true, first_run_pending: false },
    ],
    circuits: [{ cooling_down: true }, { cooling_down: false }],
    ledger: [
      { status: 0, count: 3 },
      { status: 3, count: 10 },
      { status: 1, count: 2 },
    ],
    pump_running: 4,
    queue_queued: 7,
  });
  assert.deepEqual(out.bots, {
    total: 5, on_probation: 2, supervised: 1, promoted: 1,
  });
  assert.deepEqual(out.routines, {
    total: 2, enabled: 1, auto_paused: 1, first_run_pending: 1,
  });
  assert.deepEqual(out.circuits, { cooling_down: 1 });
  assert.deepEqual(out.headline, {
    running_bots: 4, active_tasks: 5, queued_tasks: 7,
    circuits_cooling_down: 1,
  });
});

test("degraded null sections count zero in headline", () => {
  const out = aggregate({
    ...base, bots: null, routines: null, circuits: null,
    ledger: null, pump_running: null, queue_queued: null,
  });
  assert.equal(out.bots, null);
  assert.equal(out.routines, null);
  assert.equal(out.circuits, null);
  assert.deepEqual(out.headline, {
    running_bots: 0, active_tasks: 0, queued_tasks: 0,
    circuits_cooling_down: 0,
  });
});

test("absent probation states use -1 codes", () => {
  const out = aggregate({
    ...base, probation_code: -1, supervised_code: -1, promoted_code: -1,
    bots: [{ state: 5 }], routines: [], circuits: [], ledger: [],
    pump_running: 0, queue_queued: 0,
  });
  assert.deepEqual(out.bots, {
    total: 1, on_probation: 0, supervised: 0, promoted: 0,
  });
});

test("invalid facts and space claims fail closed", () => {
  assert.throws(
    () => aggregate({ ...base, bots: [{ state: 1.5 }] }),
    /must be a code/,
  );
  assert.throws(
    () => aggregate({ ...base, routines: [{ enabled: 1, auto_paused: false, first_run_pending: false }] }),
    /must be a boolean/,
  );
  assert.throws(
    () => dispatchFleetStatus({
      space_id: "global_legacy", method: "aggregate",
      params: { ...base, fleet_status_space_id: "other" },
    }),
    /does not match/,
  );
  assert.throws(
    () => dispatchFleetStatus({
      space_id: "", method: "aggregate", params: base,
    }),
    /space_id is required/,
  );
});
