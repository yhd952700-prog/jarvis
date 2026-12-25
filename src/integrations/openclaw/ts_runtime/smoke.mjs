// Smoke/equivalence check for the vendored OpenClaw TS runtime core.
// Run: node --experimental-transform-types smoke.mjs  (after install;
// nested vendor/*/node_modules must not exist -- Node refuses type
// stripping under node_modules paths).
// The @openclaw/ai four-symbol seam is vendored in vendor/openclaw/ai
// (tier1-b 2026-12-22), so the agent-loop entry imports here; wiring
// into the sidecar still needs the host provider/tool callback ruling
// (see README.md), agent.step stays 503 runtime_not_wired.
import assert from "node:assert/strict";

const validation = await import("@openclaw/agent-core/validation");
const compaction = await import("@openclaw/agent-core/harness/compaction");
const llmCore = await import("@openclaw/llm-core");
const normalization = await import("@openclaw/normalization-core");
const shared = await import("@openclaw/ai/internal/shared");
const diagnostics = await import("@openclaw/ai/diagnostics");
const transports = await import("@openclaw/ai/transports");
const eventStream = await import("@openclaw/ai/event-stream");
const agentLoop = await import("@openclaw/agent-core/agent-loop");
const agent = await import("@openclaw/agent-core/agent");
// Package index entry: re-exports harness/env/kill-tree, which was
// missing from the vendor tree until residual slice B (2026-12-25)
// -- subpath-only smoke never caught the broken "." export.
const agentCoreIndex = await import("@openclaw/agent-core");

assert.equal(typeof validation.validateToolCall, "function");
assert.equal(typeof validation.validateToolArguments, "function");
assert.ok(compaction.DEFAULT_COMPACTION_SETTINGS);
assert.equal(typeof compaction.estimateTokens, "function");
assert.ok(Object.keys(llmCore).length > 50);
assert.ok(Object.keys(normalization).length > 100);
assert.equal(
  shared.prepareSystemPrompt("a\n<!-- OPENCLAW_CACHE_BOUNDARY -->\nb").stripped,
  "a\nb",
);
const carrier = {};
let seen = null;
shared.providerToolResultObserver.set(carrier, (r) => { seen = r; });
shared.providerToolResultObserver.get(carrier)?.({
  toolName: "t", resultContentSource: "network",
});
assert.deepEqual(seen, { toolName: "t", resultContentSource: "network" });
assert.equal(diagnostics.isResponsesOutputLimitToolCallError(
  { stopReason: "stop" }), false);
assert.equal(diagnostics.isResponsesOutputLimitToolCallError({
  stopReason: "error", errorCode: "incomplete_tool_call",
  diagnostics: [{ type: "openai_responses_terminal", details: {
    eventType: "response.incomplete", stopReason: "length",
    incompleteReason: "max_output_tokens" } }],
}), true);
assert.equal(transports.createEmptyTransportUsage().totalTokens, 0);
assert.equal(typeof eventStream.createAssistantMessageEventStream, "function");
assert.equal(typeof agentLoop.runAgentLoop, "function");
assert.equal(typeof agent.Agent, "function");
assert.equal(typeof agentCoreIndex.killProcessTree, "function");
assert.equal(typeof agentCoreIndex.signalProcessTree, "function");
console.log("ts_runtime smoke ok", {
  llmCore: Object.keys(llmCore).length,
  normalization: Object.keys(normalization).length,
});
