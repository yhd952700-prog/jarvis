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
