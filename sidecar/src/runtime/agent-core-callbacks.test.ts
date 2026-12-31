// Agent-core callback adapter tests (residual slice A
// 2026-12-25): the vendored OpenClaw agent-core injects
// streamSimple/completeSimple (llm-core StreamFn /
// CompleteSimpleFn shapes) and AgentTool.execute; the host
// reverse-callback proxy alone does not match those signatures.
// Run: node --test agent-core-callbacks.test.ts
import { test } from "node:test";
import assert from "node:assert/strict";

import {
  HostCallbackClient,
  type HostRequestFrame,
} from "./host-callback.ts";
import { createAgentCoreCallbacks } from "./agent-core-callbacks.ts";

function callbacks(
  respond: (frame: HostRequestFrame) => unknown = () => ({
    ok: true,
    result: { text: "hello world", chunks: ["hello ", "world"],
              chunk_count: 2, model: "deepseek-flash" },
  }),
) {
  const sent: HostRequestFrame[] = [];
  const client = new HostCallbackClient("space-1", "bot-1", async (frame) => {
    sent.push(frame);
    return {
      type: "host.response" as const,
      id: frame.id,
      ...(respond(frame) as object),
    } as never;
  });
  return { cb: createAgentCoreCallbacks(client), sent };
}

const MODEL = { id: "deepseek-flash", provider: "deepseek",
                api: "openai-completions" };
const CONTEXT = {
  systemPrompt: "be brief",
  messages: [
    { role: "user", content: "hi", timestamp: 1 },
    { role: "assistant", content: [{ type: "text", text: "yo" }],
      timestamp: 2 },
    { role: "user", content: [{ type: "text", text: "again" }],
      timestamp: 3 },
  ],
};

test("streamSimple: host chunks become agent-core event stream", async () => {
  const { cb, sent } = callbacks();
  const stream = cb.streamSimple(MODEL, CONTEXT, { signal: undefined });
  const events: Record<string, unknown>[] = [];
  for await (const event of stream) events.push(event);
  assert.deepEqual(events.map((e) => e["type"]),
    ["start", "text_start", "text_delta", "text_delta", "text_end", "done"]);
  assert.deepEqual(
    events.filter((e) => e["type"] === "text_delta").map((e) => e["delta"]),
    ["hello ", "world"]);
  const message = await stream.result();
  assert.equal(message["role"], "assistant");
  assert.deepEqual(message["content"], [{ type: "text", text: "hello world" }]);
  assert.equal(message["stopReason"], "stop");
  assert.equal(message["model"], "deepseek-flash");
  // Usage is not fabricated: host budget accounting is Python truth.
  const usage = message["usage"] as Record<string, unknown>;
  assert.equal((usage["cost"] as Record<string, unknown>)["status"],
    "unavailable");
  // Only the host contract crosses IPC: flattened text messages,
  // no model object (headers/baseUrl never enter the frame).
  assert.equal(sent.length, 1);
  assert.equal(sent[0].kind, "model.stream");
  assert.deepEqual(sent[0].payload, {
    messages: [
      { role: "system", content: "be brief" },
      { role: "user", content: "hi" },
      { role: "assistant", content: "yo" },
      { role: "user", content: "again" },
    ],
  });
});

test("completeSimple resolves the same AssistantMessage face", async () => {
  const { cb } = callbacks();
  const message = await cb.completeSimple(MODEL, CONTEXT);
  assert.equal(message["stopReason"], "stop");
  assert.deepEqual(message["content"], [{ type: "text", text: "hello world" }]);
});

test("host refusal becomes error event + error result, not a throw", async () => {
  const { cb } = callbacks(() => ({
    ok: false,
    error: { reason: "provider_unconfigured", message: "no provider" },
  }));
  const stream = cb.streamSimple(MODEL, CONTEXT);
  const types: string[] = [];
  for await (const event of stream) types.push(String(event["type"]));
  assert.deepEqual(types, ["start", "error"]);
  const message = await stream.result();
  assert.equal(message["stopReason"], "error");
  assert.equal(message["errorCode"], "provider_unconfigured");
});

test("credential-bearing options refused pre-send, never forwarded", async () => {
  const { cb, sent } = callbacks();
  for (const options of [
    { apiKey: "sk-plain" },
    { headers: { authorization: "Bearer x" } },
    { getApiKey: async () => "sk-plain" },
  ]) {
    const stream = cb.streamSimple(MODEL, CONTEXT, options);
    const message = await stream.result();
    assert.equal(message["stopReason"], "error");
    assert.equal(message["errorCode"], "plaintext_credential");
  }
  assert.equal(sent.length, 0);
});

test("tools, images, tool calls, sampling options refused honestly", async () => {
  const { cb, sent } = callbacks();
  const cases: [unknown, unknown, string][] = [
    [MODEL, { ...CONTEXT, tools: [{ name: "t" }] }, "tools_unsupported"],
    [MODEL, { messages: [{ role: "user", timestamp: 1, content: [
      { type: "image", data: "AA", mimeType: "image/png" }] }] },
     "context_unsupported"],
    [MODEL, { messages: [{ role: "assistant", timestamp: 1, content: [
      { type: "toolCall", id: "1", name: "t", arguments: {} }] }] },
     "context_unsupported"],
    [MODEL, CONTEXT, "options_unsupported"],
  ];
  for (const [model, context, reason] of cases) {
    const options = reason === "options_unsupported"
      ? { temperature: 0.5 } : undefined;
    const message = await cb.streamSimple(model, context, options).result();
    assert.equal(message["stopReason"], "error");
    assert.equal(message["errorCode"], reason);
  }
  assert.equal(sent.length, 0);
});

test("malformed host result refused, not fabricated into text", async () => {
  for (const result of [
    { text: "hi", chunks: ["bye"], chunk_count: 1, model: "m" },
    { text: "", chunks: [], chunk_count: 0, model: "m" },
    { chunks: ["hi"] },
    "hi",
  ]) {
    const { cb } = callbacks(() => ({ ok: true, result }));
    const message = await cb.streamSimple(MODEL, CONTEXT).result();
    assert.equal(message["stopReason"], "error");
    assert.equal(message["errorCode"], "result_invalid");
  }
});

test("hostTool execute proxies tool.execute with category + approval claim", async () => {
  const { cb, sent } = callbacks(() => ({
    ok: true,
    result: { text: "sent", details: { id: "m-1" } },
  }));
  const tool = cb.hostTool({
    name: "send_mail", label: "Send mail", description: "send",
    parameters: { type: "object" }, category: "external_send",
    approval_id: "ap-1", approver_id: "owner-1",
  });
  assert.equal(tool.name, "send_mail");
  const result = await tool.execute("call-1", { to: "a@example.com" });
  assert.deepEqual(result.content, [{ type: "text", text: "sent" }]);
  assert.deepEqual(result.details, { id: "m-1" });
  assert.equal(sent[0].kind, "tool.execute");
  assert.deepEqual(sent[0].payload, {
    tool: "send_mail", tool_call_id: "call-1",
    category: "external_send", args: { to: "a@example.com" },
    approval_id: "ap-1", approver_id: "owner-1",
  });
});

test("hostTool refuses bad spec, aborted signal, malformed result", async () => {
  const { cb, sent } = callbacks(() => ({ ok: true, result: { nope: 1 } }));
  assert.throws(
    () => cb.hostTool({ name: "", label: "x", description: "x",
                        parameters: {}, category: "read" }),
    /tool spec/);
  assert.throws(
    () => cb.hostTool({ name: "t", label: "x", description: "x",
                        parameters: {}, category: "" }),
    /tool spec/);
  const tool = cb.hostTool({ name: "t", label: "x", description: "x",
                             parameters: {}, category: "read" });
  const aborted = new AbortController();
  aborted.abort();
  await assert.rejects(tool.execute("c", {}, aborted.signal),
    (error: Error & { reason?: string }) => error.reason === "aborted");
  assert.equal(sent.length, 0);
  await assert.rejects(tool.execute("c", {}),
    (error: Error & { reason?: string }) => error.reason === "result_invalid");
});

test("agent-loop config spread (incl. toolRepeatState) is not refused", async () => {
  // agent-stream-response.ts calls streamFn(model, context,
  // {...config, apiKey: resolvedApiKey, signal, onActiveResponse,
  // asyncToolExecution}); loop-owned fields must pass, only
  // credential/semantic fields refuse.
  const { cb, sent } = callbacks();
  const message = await cb.streamSimple(MODEL, CONTEXT, {
    model: MODEL, convertToLlm: (m: unknown) => m,
    toolRepeatState: {}, apiKey: undefined,
    onActiveResponse: () => undefined, asyncToolExecution: false,
  }).result();
  assert.equal(message["stopReason"], "stop");
  assert.equal(sent.length, 1);
});
