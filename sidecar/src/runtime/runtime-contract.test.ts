// Negative tests for the TS Runtime contract face. Every case must
// refuse fail-closed; agent.step in particular must never fake a
// result while unwired. Run: node --test runtime-contract.test.ts
import { test } from "node:test";
import assert from "node:assert/strict";

import {
  RUNTIME_METHOD,
  RUNTIME_METHOD_SCHEMA,
  RUNTIME_WIRED,
  RuntimeContractError,
  dispatchRuntime,
  runtimeCapabilityDescriptor,
} from "./runtime-contract.ts";

const SPACE = "space-1";

function attempt(
  op: string,
  payload: Record<string, unknown> = {},
  envelope: string | null = SPACE,
) {
  return () =>
    dispatchRuntime(
      { space_id: SPACE, method: op, params: payload },
      envelope === null ? undefined : envelope,
    );
}

function reasonOf(fn: () => unknown): string {
  try {
    fn();
  } catch (error) {
    assert.ok(error instanceof RuntimeContractError, String(error));
    return (error as RuntimeContractError).reason;
  }
  assert.fail("expected refusal, got a result");
}

test("descriptor: contract only, not wired, Python keeps truth/orchestrator", () => {
  const descriptor = runtimeCapabilityDescriptor();
  assert.equal(RUNTIME_WIRED, false);
  assert.equal(descriptor["wired"], false);
  assert.equal(descriptor["capability"], "agent.step");
  assert.equal(descriptor["method"], RUNTIME_METHOD);
  assert.equal(descriptor["state_authority"], "python");
  assert.equal(descriptor["orchestrator"], "python");
});

test("schema matches converged sidecar opMethod shape", () => {
  assert.deepEqual(RUNTIME_METHOD_SCHEMA.params.required, [
    "space_id",
    "op",
    "payload",
  ]);
  assert.equal(RUNTIME_METHOD_SCHEMA.params.additionalProperties, false);
  assert.deepEqual(RUNTIME_METHOD_SCHEMA.result.required, ["outcome"]);
});

test("unwired agent.step refuses instead of faking execution", () => {
  assert.equal(
    reasonOf(attempt("agent.step", { bot_id: "bot-1", run_id: "run-1" })),
    "runtime_not_wired",
  );
});

test("state-write ops refused (no second truth)", () => {
  for (const op of [
    "state.write",
    "task.update",
    "session.delete",
    "approval.decide",
    "memory.write",
    "run.update",
  ]) {
    assert.equal(reasonOf(attempt(op)), "state_write_forbidden", op);
  }
});

test("delegation ops refused (orchestrator truth stays Python)", () => {
  for (const op of ["orchestrator.delegate", "task.dispatch", "bot.delegate"]) {
    assert.equal(reasonOf(attempt(op)), "orchestrator_python", op);
  }
});

test("plaintext credentials refused, nested included; vault ref passes guard", () => {
  assert.equal(
    reasonOf(attempt("agent.step", { api_key: "sk-plain" })),
    "plaintext_credential",
  );
  assert.equal(
    reasonOf(attempt("agent.step", { input: { tools: [{ token: "x" }] } })),
    "plaintext_credential",
  );
  assert.equal(
    reasonOf(attempt("agent.step", { credential_ref: "sk-plain" })),
    "credential_ref_invalid",
  );
  // A vault:// reference clears the credential guard and only then
  // hits the unwired refusal.
  assert.equal(
    reasonOf(attempt("agent.step", { credential_ref: "vault://bots/bot-1/model" })),
    "runtime_not_wired",
  );
});

test("approval bypass fields refused", () => {
  for (const field of ["auto_approve", "skip_approval", "pre_approved"]) {
    assert.equal(
      reasonOf(attempt("agent.step", { [field]: true })),
      "approval_bypass",
      field,
    );
  }
});

test("cross-Space refused: envelope, payload and delegation target", () => {
  assert.equal(reasonOf(attempt("agent.step", {}, "space-2")), "space_mismatch");
  assert.equal(reasonOf(attempt("agent.step", {}, null)), "space_mismatch");
  assert.equal(
    reasonOf(attempt("agent.step", { space_id: "space-2" })),
    "cross_space",
  );
  assert.equal(
    reasonOf(attempt("agent.step", { delegate_space_id: "space-2" })),
    "cross_space",
  );
  assert.equal(
    reasonOf(attempt("agent.step", { run: { space_id: "space-2" } })),
    "cross_space",
  );
});

test("sensitive category needs non-bot approval", () => {
  assert.equal(
    reasonOf(attempt("agent.step", { bot_id: "bot-1", category: "external_send" })),
    "approval_required",
  );
  assert.equal(
    reasonOf(
      attempt("agent.step", {
        bot_id: "bot-1",
        category: "payment",
        approval_id: "ap-1",
        approver_id: "bot-1",
      }),
    ),
    "self_approve_forbidden",
  );
  assert.equal(
    reasonOf(
      attempt("agent.step", {
        bot_id: "bot-1",
        category: "publish",
        approval_id: "ap-1",
        approver_id: "owner-1",
      }),
    ),
    "runtime_not_wired",
  );
});

test("unknown op and run mismatch refused", () => {
  assert.equal(reasonOf(attempt("agent.explode")), "op_unknown");
  assert.equal(
    reasonOf(
      attempt("agent.step", { bot_id: "bot-1", run: { bot_id: "bot-2" } }),
    ),
    "run_mismatch",
  );
});

// Slice B (2026-12-24): nested space claims and category
// case/malformed variants must not bypass the guards.
test("nested cross-space claims refused", () => {
  assert.equal(
    reasonOf(attempt("agent.step", { args: { target_space_id: "space-2" } })),
    "cross_space",
  );
  assert.equal(
    reasonOf(attempt("agent.step", { args: [{ delegate_space_id: "space-2" }] })),
    "cross_space",
  );
  assert.equal(
    reasonOf(attempt("agent.step", { args: { credential_ref: "sk-plain" } })),
    "credential_ref_invalid",
  );
});

test("category case variant still sensitive; malformed refused", () => {
  assert.equal(
    reasonOf(attempt("agent.step", { bot_id: "bot-1", category: "Payment" })),
    "approval_required",
  );
  assert.equal(
    reasonOf(attempt("agent.step", { category: ["payment"] })),
    "payload_invalid",
  );
});
