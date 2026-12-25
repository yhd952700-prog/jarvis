// Negative tests for the sidecar host-callback proxy (ruling
// 2026-12-23 option (a)). Run: node --test host-callback.test.ts
import { test } from "node:test";
import assert from "node:assert/strict";

import {
  HostCallbackClient,
  HostCallbackError,
  type HostRequestFrame,
} from "./host-callback.ts";

function client(
  respond: (frame: HostRequestFrame) => unknown = () => ({ ok: true }),
) {
  const sent: HostRequestFrame[] = [];
  const c = new HostCallbackClient("space-1", "bot-1", async (frame) => {
    sent.push(frame);
    return {
      type: "host.response" as const,
      id: frame.id,
      ...(respond(frame) as object),
    } as never;
  });
  return { c, sent };
}

async function reasonOf(p: Promise<unknown>): Promise<string> {
  try {
    await p;
  } catch (error) {
    assert.ok(error instanceof HostCallbackError, String(error));
    return (error as HostCallbackError).reason;
  }
  assert.fail("expected refusal, got a result");
}

test("streamSimple proxies via host.request with run binding", async () => {
  const { c, sent } = client(() => ({ ok: true, result: { text: "hi" } }));
  assert.deepEqual(await c.streamSimple({ messages: [] }), { text: "hi" });
  assert.equal(sent[0].type, "host.request");
  assert.equal(sent[0].kind, "model.stream");
  assert.equal(sent[0].space_id, "space-1");
  assert.equal(sent[0].employee_id, "bot-1");
});

test("unknown kind, credential, bypass, cross-space refused pre-send", async () => {
  const { c, sent } = client();
  assert.equal(await reasonOf(c.request("vault.read", {})), "kind_unknown");
  assert.equal(
    await reasonOf(c.streamSimple({ api_key: "sk-x" })),
    "plaintext_credential",
  );
  assert.equal(
    await reasonOf(c.executeTool({ auto_approve: true })),
    "approval_bypass",
  );
  assert.equal(
    await reasonOf(c.checkBudget({ space_id: "space-2" })),
    "cross_space",
  );
  assert.equal(sent.length, 0);
});

test("host refusal surfaces reason; mismatched response refused", async () => {
  const { c } = client(() => ({
    ok: false,
    error: { reason: "approval_required", message: "needs approval" },
  }));
  assert.equal(
    await reasonOf(c.executeTool({ category: "external_send" })),
    "approval_required",
  );
  const bad = new HostCallbackClient("space-1", "bot-1", async () => ({
    type: "host.response" as const,
    id: "other",
    ok: true,
  }));
  assert.equal(await reasonOf(bad.checkApproval({})), "response_mismatch");
});

// Slice B (2026-12-24): nested claims, credential_ref shape and
// the response face must fail closed pre-/post-send.
test("nested cross-space and bad credential_ref refused pre-send", async () => {
  const { c, sent } = client();
  assert.equal(
    await reasonOf(c.executeTool({ category: "read", run: { space_id: "space-2" } })),
    "cross_space",
  );
  assert.equal(
    await reasonOf(c.executeTool({ category: "read", args: { target_space_id: "space-2" } })),
    "cross_space",
  );
  assert.equal(
    await reasonOf(c.streamSimple({ credential_ref: "sk-plain" })),
    "credential_ref_invalid",
  );
  assert.equal(
    await reasonOf(c.streamSimple({ args: { credential_ref: "vault://" } })),
    "credential_ref_invalid",
  );
  assert.equal(
    await reasonOf(c.executeTool({ tool: "send_mail" })),
    "category_invalid",
  );
  assert.equal(sent.length, 0);
});

test("host result carrying plaintext credential refused, never returned", async () => {
  const { c } = client(() => ({ ok: true, result: { x: [{ api_key: "sk-leak" }] } }));
  assert.equal(await reasonOf(c.checkBudget({})), "plaintext_credential");
  const badRef = client(() => ({ ok: true, result: { credential_ref: "sk-plain" } }));
  assert.equal(await reasonOf(badRef.c.checkBudget({})), "credential_ref_invalid");
});


// Slice C (2026-12-25): encoding variants, nested employee
// claims, truthy non-true ok, payload mutation TOCTOU,
// deep/cyclic payloads, malformed payload, transport timeout.
test("encoding variants and nested employee refused pre-send", async () => {
  const { c, sent } = client();
  assert.equal(
    await reasonOf(c.executeTool({ category: "read", "api-key": "sk-x" })),
    "plaintext_credential",
  );
  assert.equal(
    await reasonOf(c.executeTool({ category: "read", skipApproval: true })),
    "approval_bypass",
  );
  assert.equal(
    await reasonOf(c.executeTool({ category: "read", args: { spaceId: "space-2" } })),
    "cross_space",
  );
  assert.equal(
    await reasonOf(c.executeTool({ category: "read", args: { employee_id: "bot-2" } })),
    "employee_mismatch",
  );
  assert.equal(
    await reasonOf(c.executeTool({ category: "read", args: { credentialRef: "sk-plain" } })),
    "credential_ref_invalid",
  );
  assert.equal(await reasonOf(c.executeTool({ category: "   " })), "category_invalid");
  assert.equal(sent.length, 0);
});

test("malformed payload refused typed, never sent", async () => {
  const { c, sent } = client();
  assert.equal(await reasonOf(c.executeTool(null as never)), "payload_invalid");
  assert.equal(await reasonOf(c.streamSimple([1, 2] as never)), "payload_invalid");
  assert.equal(sent.length, 0);
});

test("truthy non-true ok is not a success verdict", async () => {
  for (const ok of ["false", 1, "true"]) {
    const bad = new HostCallbackClient("space-1", "bot-1", async (frame) => ({
      type: "host.response" as const,
      id: frame.id,
      ok: ok as never,
      result: { done: true },
    }));
    assert.equal(await reasonOf(bad.checkBudget({})), "response_mismatch");
  }
});

test("payload snapshot immune to caller mutation during transport", async () => {
  let seen: unknown = null;
  const c = new HostCallbackClient("space-1", "bot-1", async (frame) => {
    await new Promise((r) => setTimeout(r, 20));
    seen = JSON.parse(JSON.stringify(frame.payload));
    return { type: "host.response" as const, id: frame.id, ok: true, result: {} };
  });
  const payload: Record<string, unknown> = { category: "read" };
  const pending = c.executeTool(payload);
  payload["category"] = "payment";
  payload["api_key"] = "sk-x";
  payload["space_id"] = "space-2";
  await pending;
  assert.deepEqual(seen, { category: "read" });
});

test("result cross-employee refused; deep/cyclic payload refused typed", async () => {
  const bad = client(() => ({ ok: true, result: { employee_id: "bot-2" } }));
  assert.equal(await reasonOf(bad.c.checkBudget({})), "employee_mismatch");
  const { c, sent } = client();
  let deep: Record<string, unknown> = {};
  let cur = deep;
  for (let i = 0; i < 20000; i++) {
    cur["a"] = {};
    cur = cur["a"] as Record<string, unknown>;
  }
  assert.equal(await reasonOf(c.streamSimple({ x: deep })), "payload_too_large");
  const cyclic: Record<string, unknown> = { category: "read" };
  cyclic["self"] = cyclic;
  assert.equal(await reasonOf(c.executeTool(cyclic)), "payload_too_large");
  assert.equal(sent.length, 0);
});

test("transport timeout opt-in refuses instead of hanging", async () => {
  const c = new HostCallbackClient(
    "space-1",
    "bot-1",
    () => new Promise(() => {}),
    { timeoutMs: 50 },
  );
  assert.equal(await reasonOf(c.checkBudget({})), "transport_timeout");
});
