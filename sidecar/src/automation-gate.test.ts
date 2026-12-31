import assert from "node:assert/strict";
import test from "node:test";

import {
  AutomationGateCoreError,
  dispatchAutomationGate,
} from "./automation-gate.ts";

function call(method: string, params: Record<string, unknown>) {
  return dispatchAutomationGate({ space_id: "global_legacy", method, params });
}

const OPEN = {
  assembly_value: "1",
  backend_value: "native",
  backend_kinds: ["native"],
  principal_present: true,
  principal_kind: "human",
  space_present: true,
  member_ok: true,
  desktop_open: true,
};

test("all four gates open allows with reason open", () => {
  assert.deepEqual(call("evaluate_gate", OPEN), {
    allowed: true,
    reason: "open",
    assembly_open: true,
    backend_open: true,
    principal_open: true,
    space_open: true,
    backend_kind: "native",
    principal_kind: "human",
  });
});

test("closed gates join reasons in assembly/backend/principal/space order", () => {
  const verdict = call("evaluate_gate", {
    ...OPEN,
    assembly_value: "off",
    backend_value: "fake",
    principal_kind: "bot",
    space_present: false,
    member_ok: null,
    desktop_open: null,
  });
  assert.equal(verdict.allowed, false);
  assert.equal(
    verdict.reason,
    "assembly_closed;backend_closed;principal_closed;space_missing",
  );
  assert.equal(verdict.backend_kind, null);
});

test("assembly truthy table is exactly 1/true/yes/on, trimmed", () => {
  for (const value of ["1", " TRUE ", "yes", "on"]) {
    assert.equal(
      call("evaluate_gate", { ...OPEN, assembly_value: value }).assembly_open,
      true,
    );
  }
  for (const value of ["0", "enabled", "", null, "2"]) {
    assert.equal(
      call("evaluate_gate", { ...OPEN, assembly_value: value }).assembly_open,
      false,
    );
  }
});

test("backend must be allowed and a known kind; kinds normalize", () => {
  const verdict = call("evaluate_gate", {
    ...OPEN,
    backend_value: " Native ",
    backend_kinds: [" NATIVE "],
  });
  assert.equal(verdict.backend_open, true);
  assert.equal(verdict.backend_kind, "native");
  // Allowed by config but not a BackendKind: gate closes, no kind.
  const unknown = call("evaluate_gate", {
    ...OPEN,
    backend_value: "quantum",
    backend_kinds: ["quantum"],
  });
  assert.equal(unknown.backend_open, false);
  assert.equal(unknown.backend_kind, null);
});

test("space present but member or desktop closed is space_closed", () => {
  const member = call("evaluate_gate", {
    ...OPEN,
    member_ok: false,
    desktop_open: null,
  });
  assert.equal(member.reason, "space_closed");
  const desktop = call("evaluate_gate", { ...OPEN, desktop_open: false });
  assert.equal(desktop.reason, "space_closed");
  assert.equal(desktop.space_open, false);
});

test("inconsistent short-circuit facts fail closed", () => {
  assert.throws(
    () => call("evaluate_gate", { ...OPEN, space_present: false }),
    AutomationGateCoreError,
  );
  assert.throws(
    () => call("evaluate_gate", { ...OPEN, member_ok: false }),
    AutomationGateCoreError,
  );
  assert.throws(
    () => call("evaluate_gate", { ...OPEN, assembly_value: 1 }),
    AutomationGateCoreError,
  );
});

test("observation gate: enabled plus human principal", () => {
  assert.deepEqual(
    call("evaluate_observation", {
      enabled: true,
      principal_present: true,
      principal_kind: "human",
    }),
    {
      allowed: true,
      reason: "open",
      enabled: true,
      principal_open: true,
      principal_kind: "human",
    },
  );
  const closed = call("evaluate_observation", {
    enabled: false,
    principal_present: false,
    principal_kind: "",
  });
  assert.equal(closed.allowed, false);
  assert.equal(
    closed.reason,
    "observation_disabled_by_config;principal_closed",
  );
  assert.equal(closed.principal_kind, "unknown");
});

test("space claim must match envelope; unknown method refused", () => {
  assert.throws(
    () =>
      dispatchAutomationGate({
        space_id: "global_legacy",
        method: "evaluate_gate",
        params: { ...OPEN, automation_gate_space_id: "other-space" },
      }),
    AutomationGateCoreError,
  );
  assert.throws(() => call("nope", {}), AutomationGateCoreError);
  assert.throws(
    () =>
      dispatchAutomationGate({
        space_id: "",
        method: "evaluate_gate",
        params: OPEN,
      }),
    AutomationGateCoreError,
  );
});
