import assert from "node:assert/strict";
import test from "node:test";
import {
  dispatchComputerStatus,
} from "./computer-status-judgement.ts";

function call(params: Record<string, unknown>, space = "global_legacy") {
  return dispatchComputerStatus({
    space_id: space, method: "computer_status", params,
  });
}

function statusFacts(over: Record<string, unknown> = {}) {
  return {
    phase: "status",
    maintenance_truthy: false,
    eq_quarantined: false,
    eq_suspending: false,
    known_matches: [false, false, true],
    mode_computer_truthy: true,
    scope_ne_team: true,
    takeover_bool: false,
    viewer_truthy: null,
    screen_computer_bool: true,
    screen_maintenance_truthy: false,
    screen_width: "1920",
    screen_height: "1080",
    can_update: true,
    terminal_available: false,
    id_computer_truthy: true,
    id_truthy: true,
    shared_truthy: false,
    ...over,
  };
}

test("running dedicated screen available slot order", () => {
  const verdict = call(statusFacts());
  assert.equal(verdict.state, "running");
  assert.equal(verdict.mode, "dedicated");
  assert.equal(verdict.screen_available, true);
  assert.equal(verdict.takeover_kind, "false");
  assert.deepEqual((verdict.slots as string[]).slice(-2), [
    "terminalAvailable", "computerId",
  ]);
});

test("maintenance wins, quarantined errors, unknown stops", () => {
  const maintenance = call(statusFacts({
    maintenance_truthy: true,
    eq_quarantined: null,
    eq_suspending: null,
    known_matches: null,
    screen_maintenance_truthy: true,
  }));
  assert.equal(maintenance.state, "booting");
  assert.equal(maintenance.screen_available, false);
  const quarantined = call(statusFacts({
    eq_quarantined: true, eq_suspending: null, known_matches: null,
  }));
  assert.equal(quarantined.state, "error");
  const unknown = call(statusFacts({
    known_matches: [false, false, false, false, false],
  }));
  assert.equal(unknown.state, "stopped");
});

test("absent computer team mode and takeover kinds", () => {
  const absent = call(statusFacts({
    maintenance_truthy: null,
    known_matches: [true],
    mode_computer_truthy: false,
    scope_ne_team: null,
    screen_computer_bool: false,
    screen_maintenance_truthy: null,
    id_computer_truthy: false,
    id_truthy: null,
    shared_truthy: true,
  }));
  assert.equal(absent.mode, "team");
  assert.equal(absent.screen_available, false);
  assert.equal((absent.slots as string[]).at(-1), "shared");
  assert.equal(call(statusFacts({
    takeover_bool: true, viewer_truthy: false,
  })).takeover_kind, "true");
  assert.equal(call(statusFacts({
    takeover_bool: true, viewer_truthy: true,
  })).takeover_kind, "eq_result");
});

function bits(value: number): string {
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  let out = "";
  for (let i = 0; i < 8; i += 1) {
    out += view.getUint8(i).toString(16).padStart(2, "0");
  }
  return out;
}

test("disk percent warning line and dismissed gate", () => {
  const full = call({
    phase: "disk", computer_truthy: true,
    used_none: false, free_none: false,
    used_bits: bits(95), free_bits: bits(5), used2_bits: bits(95),
  });
  assert.equal(full.percent_bits, bits(95));
  assert.equal(full.needs_dismissed, true);
  assert.equal(call({
    phase: "disk_final",
    percent_bits: full.percent_bits, dismissed_bits: bits(90),
  }).include, true);
  assert.equal(call({
    phase: "disk_final",
    percent_bits: full.percent_bits, dismissed_bits: bits(95),
  }).include, false);
  const roomy = call({
    phase: "disk", computer_truthy: true,
    used_none: false, free_none: false,
    used_bits: bits(10), free_bits: bits(90), used2_bits: bits(10),
  });
  assert.equal(roomy.needs_dismissed, false);
  const absent = call({
    phase: "disk", computer_truthy: false,
    used_none: null, free_none: null,
    used_bits: null, free_bits: null, used2_bits: null,
  });
  assert.equal(absent.percent_bits, null);
});

test("bad facts and space mismatch refuse", () => {
  assert.throws(() => call(statusFacts({
    maintenance_truthy: true,
  })));
  assert.throws(() => call({
    phase: "disk", computer_truthy: true,
    used_none: true, free_none: false,
    used_bits: bits(1), free_bits: null, used2_bits: null,
  }));
  assert.throws(() => call(
    { ...statusFacts(), space_id: "other" }));
  assert.throws(() => dispatchComputerStatus({
    space_id: "", method: "computer_status",
    params: statusFacts(),
  }));
});
