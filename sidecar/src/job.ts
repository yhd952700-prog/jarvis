// Stateless job execution absorbed from the governance branch's
// B-15 job contract (governance/merge-20261219c) into this single
// TS sidecar host (governance takeover shard D, 2026-12-19): one
// Node execution process only, no second sidecar is created.
// node:vm is used compile-only (new vm.Script, never run); the
// payload import gate registers this file as the sole vm exception
// and forbids every vm execution API here.
//
// Contract preserved verbatim in semantics: immutable job envelope
// (bot/task/session/idempotency_key/capability/deadline_ms, optional
// space_id passthrough -- Space layer added later), capability
// allowlist, unregistered capabilities refused honestly
// (capability_not_registered, never faked), state-write methods do
// not exist in the contract (see FORBIDDEN_STATE_WRITE_METHODS in
// protocol.ts), results only -- this module persists nothing and
// writes no state; Python remains the single truth.

import vm from "node:vm";

import { RpcError } from "./protocol.ts";

export const JOB_CAPABILITIES: Record<
  string,
  (payload: Record<string, unknown>) => Record<string, unknown>
> = {
  // JS source syntax check: vm.Script compiles only, never executes.
  "js.syntax_check": (payload) => {
    const source = payload?.source;
    if (typeof source !== "string") {
      throw new RpcError(
        "CONTRACT_INVALID", "payload.source must be a string", 400);
    }
    try {
      new vm.Script(source);
      return { ok: true };
    } catch (err) {
      return { ok: false, error: String((err as Error)?.message ?? err) };
    }
  },
};

const ENVELOPE_REQUIRED = [
  "bot_id", "task_id", "session_id",
  "idempotency_key", "capability", "deadline_ms",
] as const;

export function executeJob(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const missing = ENVELOPE_REQUIRED.filter(
    (k) => params[k] === undefined || params[k] === null || params[k] === "",
  );
  if (missing.length) {
    throw new RpcError(
      "CONTRACT_INVALID",
      `job envelope missing required fields: ${missing.join(",")}`, 400);
  }
  if (typeof params.deadline_ms !== "number" || params.deadline_ms <= 0) {
    throw new RpcError(
      "CONTRACT_INVALID", "deadline_ms must be a positive number", 400);
  }
  const handler = JOB_CAPABILITIES[params.capability as string];
  if (!handler) {
    throw new RpcError(
      "METHOD_UNKNOWN",
      `capability_not_registered: ${String(params.capability)}` +
        " (sidecar has not registered this capability; not faked)",
      404);
  }
  const started = Date.now();
  const output = handler(
    (params.payload as Record<string, unknown> | undefined) ?? {});
  return {
    task_id: params.task_id,
    idempotency_key: params.idempotency_key,
    capability: params.capability,
    output,
    elapsed_ms: Date.now() - started,
    state_written: false,
  };
}
