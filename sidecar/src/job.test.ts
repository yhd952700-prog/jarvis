// Absorbed B-15 job contract tests (semantic merge 2026-12-19).
import assert from "node:assert/strict";
import test from "node:test";

import { executeJob, JOB_CAPABILITIES } from "./job.ts";
import { FORBIDDEN_STATE_WRITE_METHODS, METHOD_SCHEMAS } from "./protocol.ts";

const ENVELOPE = {
  bot_id: "bot-1", task_id: "task-1", session_id: "sess-1",
  idempotency_key: "idem-1", capability: "js.syntax_check",
  deadline_ms: 5000, payload: { source: "const x = 1;" },
};

test("js.syntax_check compiles only, writes no state", () => {
  assert.deepEqual(Object.keys(JOB_CAPABILITIES), ["js.syntax_check"]);
  const result = executeJob({ ...ENVELOPE });
  assert.deepEqual(result.output, { ok: true });
  assert.equal(result.state_written, false);
  const bad = executeJob({ ...ENVELOPE, payload: { source: "const = ;" } });
  assert.equal((bad.output as { ok: boolean }).ok, false);
});

test("envelope missing field / bad deadline refused", () => {
  const { task_id: _drop, ...missing } = ENVELOPE;
  assert.throws(() => executeJob(missing), /missing required fields/);
  assert.throws(
    () => executeJob({ ...ENVELOPE, deadline_ms: 0 }), /deadline_ms/);
});

test("unregistered capability refused honestly", () => {
  assert.throws(
    () => executeJob({ ...ENVELOPE, capability: "agent.step" }),
    /capability_not_registered/);
});

test("state-write methods absent from contract", () => {
  for (const method of FORBIDDEN_STATE_WRITE_METHODS) {
    assert.equal(METHOD_SCHEMAS[method], undefined, method);
  }
  assert.ok(METHOD_SCHEMAS["job.execute"]);
});
