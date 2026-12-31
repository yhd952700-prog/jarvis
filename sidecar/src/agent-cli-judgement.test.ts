import assert from "node:assert/strict";
import test from "node:test";

import {
  dispatchAgentCli,
  AgentCliCoreError,
} from "./agent-cli-judgement.ts";

function call(params: Record<string, unknown>) {
  return dispatchAgentCli({
    space_id: "global_legacy",
    method: "agent_cli",
    params,
  });
}

function entry(over: Record<string, unknown> = {}) {
  return { role_eq: false, status_eq: false, ...over };
}

test("list filtering, total and pagination", () => {
  const entries = [
    entry({ role_eq: true }),
    entry({ status_eq: true }),
    entry({ role_eq: true, status_eq: true }),
  ];
  assert.deepEqual(
    call({
      phase: "list", has_role_filter: true,
      has_status_filter: false, limit_is_int: true,
      offset_is_int: true, limit: 1, offset: 1, entries,
    }),
    { action: "ok", total: 2, order: [2] });
  assert.deepEqual(
    call({
      phase: "list", has_role_filter: false,
      has_status_filter: false, limit_is_int: true,
      offset_is_int: true, limit: -1, offset: -2, entries,
    }),
    { action: "ok", total: 3, order: [] });
  assert.deepEqual(
    call({
      phase: "list", has_role_filter: false,
      has_status_filter: true, limit_is_int: false,
      offset_is_int: true, limit: 0, offset: 0, entries,
    }),
    { action: "raise_slice" });
});

test("create and exists gates", () => {
  assert.deepEqual(
    call({ phase: "create", config_truthy: true }),
    { action: "create", use_config: true, status: "idle" });
  assert.deepEqual(
    call({ phase: "create", config_truthy: false }),
    { action: "create", use_config: false, status: "idle" });
  assert.deepEqual(
    call({ phase: "exists", exists: false }), { found: false });
});

test("unconditional transitions and increment", () => {
  assert.deepEqual(
    call({
      phase: "transition", exists: true, kind: 0,
      total_tasks: 2,
    }),
    { found: true, status: "running", total_tasks: 3 });
  assert.deepEqual(
    call({
      phase: "transition", exists: true, kind: 1,
      total_tasks: 2,
    }),
    { found: true, status: "stopped", total_tasks: 2 });
  assert.deepEqual(
    call({
      phase: "transition", exists: false, kind: 0,
      total_tasks: 0,
    }),
    { found: false });
});

test("metrics and logs unavailable", () => {
  assert.deepEqual(
    call({ phase: "metrics", exists: true }),
    { found: true, unavailable: true });
  assert.deepEqual(
    call({ phase: "logs", exists: false }),
    { found: false, unavailable: true });
});

test("space mismatch refused", () => {
  assert.throws(
    () => call({
      phase: "exists", exists: true,
      agent_cli_space_id: "other",
    }),
    AgentCliCoreError);
});
