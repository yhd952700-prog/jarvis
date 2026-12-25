// Agent-core callback adapter face (residual slice A
// 2026-12-25): builds the exact callback shapes the vendored
// OpenClaw agent-core injects -- llm-core StreamFn /
// CompleteSimpleFn (model, context, options) and AgentTool
// execute(toolCallId, params, signal, onUpdate) -- on top of
// the host reverse-callback proxy (host-callback.ts, ruling
// 2026-12-23 option (a)). Structural types only: this module
// imports no vendored code, so the sidecar payload stays
// zero-dependency while agent.step remains 503
// runtime_not_wired (runtime-contract.ts) until the payload
// migration + wiring acceptance is green.
//
// Honest limits of the current host face, refused fail-closed
// instead of silently dropped or faked:
// - host model.stream is text-only (Python Model Hub provider
//   chat_stream): it cannot emit tool calls, so a context
//   carrying tools is refused (tools_unsupported), as are
//   image / thinking / toolCall history blocks
//   (context_unsupported) and sampling options the host does
//   not accept (options_unsupported).
// - credentials never enter this process: options.apiKey,
//   options.headers and a getApiKey resolver (agent-loop
//   spreads its whole config into options, including a
//   resolved apiKey) are refused pre-send
//   (plaintext_credential); the model object is never
//   forwarded (its headers/baseUrl stay out of the frame) and
//   provider selection stays the Python Model Hub binding.
// - usage is not fabricated: AssistantMessage.usage carries
//   cost.status "unavailable"; budget accounting is Python
//   truth (host budget.check gate in the dispatcher).
//
// Stream semantics mirror llm-core AssistantMessageEventStream:
// events start/text_start/text_delta*/text_end/done, host or
// validation failure is an error event and result() resolves
// the error AssistantMessage (stopReason "error", errorCode =
// refusal reason) instead of throwing. Zero third-party
// dependencies; erasable types only.

import {
  HostCallbackClient,
  HostCallbackError,
} from "./host-callback.ts";

export interface AgentCoreModelLike {
  id?: unknown;
  provider?: unknown;
  api?: unknown;
}

export interface AgentCoreContextLike {
  systemPrompt?: unknown;
  messages?: unknown;
  tools?: unknown;
}

export interface AssistantMessageLike {
  role: "assistant";
  content: { type: "text"; text: string }[];
  api: string;
  provider: string;
  model: string;
  usage: Record<string, unknown>;
  stopReason: "stop" | "error" | "aborted";
  errorCode?: string;
  errorMessage?: string;
  timestamp: number;
}

export interface AssistantMessageEventLike {
  type: string;
  [key: string]: unknown;
}

export interface AssistantMessageEventStreamLike
  extends AsyncIterable<AssistantMessageEventLike> {
  result(): Promise<AssistantMessageLike>;
}

export interface HostToolSpec {
  name: string;
  label: string;
  description: string;
  parameters: Record<string, unknown>;
  category: string;
  approval_id?: string;
  approver_id?: string;
}

export interface HostToolLike {
  name: string;
  label: string;
  description: string;
  parameters: Record<string, unknown>;
  execute: (
    toolCallId: string,
    params: Record<string, unknown>,
    signal?: { aborted?: unknown },
    onUpdate?: unknown,
  ) => Promise<{
    content: { type: "text"; text: string }[];
    details: unknown;
    terminate?: boolean;
  }>;
}

export interface AgentCoreCallbacks {
  streamSimple: (
    model: AgentCoreModelLike,
    context: AgentCoreContextLike,
    options?: Record<string, unknown>,
  ) => AssistantMessageEventStreamLike;
  completeSimple: (
    model: AgentCoreModelLike,
    context: AgentCoreContextLike,
    options?: Record<string, unknown>,
  ) => Promise<AssistantMessageLike>;
  hostTool: (spec: HostToolSpec) => HostToolLike;
}

// AgentLoopConfig fields agent-loop spreads into stream options
// (agent-stream-response.ts: {...config, apiKey, signal, ...}):
// loop-owned, not provider semantics, ignored by name. Anything
// else unknown is refused rather than silently dropped.
const LOOP_OPTION_FIELDS: ReadonlySet<string> = new Set([
  "model", "convertToLlm", "transformContext", "shouldStopAfterTurn",
  "prepareNextTurn", "getSteeringMessages", "getFollowUpMessages",
  "consumeQueuedMessageCancellation", "toolExecution", "beforeToolCall",
  "afterToolCall", "completesToolTurn", "repetitionGuard",
  "toolInterruptions", "onActiveResponse", "asyncToolExecution",
  "toolRepeatGuard", "toolRepeatState", "onToolRepeat",
  "resolveDeferredTool", "afterToolOutcome",
  "signal", "sessionId", "requestId",
]);

// Provider-semantic options the host model.stream face does not
// accept yet; forwarding them would be silently ignored by the
// host, so they refuse until the host face grows them.
const SEMANTIC_OPTION_FIELDS: ReadonlySet<string> = new Set([
  "temperature", "maxTokens", "stop", "responseFormat", "reasoning",
  "thinkingLevel", "thinkingBudgets", "serviceTier", "transport",
  "cacheRetention", "cacheRetentionDefault", "promptCacheTtl",
  "cachePrewarm", "promptCacheKey", "timeoutMs", "maxRetries",
  "maxRetryDelayMs", "metadata", "onPayload", "onResponse",
  "onProviderWait",
]);

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function textOfBlocks(content: unknown): string {
  if (typeof content === "string") return content;
  if (!Array.isArray(content)) {
    throw new HostCallbackError(
      "context_unsupported", "message content must be text or text blocks");
  }
  let text = "";
  for (const block of content) {
    if (!isRecord(block) || block["type"] !== "text"
        || typeof block["text"] !== "string") {
      throw new HostCallbackError(
        "context_unsupported",
        "host model.stream is text-only; non-text history blocks refuse");
    }
    text += block["text"];
  }
  return text;
}

function flattenContext(
  context: AgentCoreContextLike,
): { role: string; content: string }[] {
  if (!isRecord(context)) {
    throw new HostCallbackError(
      "context_unsupported", "context must be an object");
  }
  if (Array.isArray(context.tools) && context.tools.length > 0) {
    throw new HostCallbackError(
      "tools_unsupported",
      "host model.stream cannot emit tool calls; refusing tools context");
  }
  const messages: { role: string; content: string }[] = [];
  if (typeof context.systemPrompt === "string"
      && context.systemPrompt.length > 0) {
    messages.push({ role: "system", content: context.systemPrompt });
  } else if (context.systemPrompt !== undefined
             && context.systemPrompt !== "") {
    throw new HostCallbackError(
      "context_unsupported", "systemPrompt must be a string");
  }
  if (!Array.isArray(context.messages)) {
    throw new HostCallbackError(
      "context_unsupported", "context.messages must be an array");
  }
  for (const entry of context.messages) {
    if (!isRecord(entry)) {
      throw new HostCallbackError(
        "context_unsupported", "context messages must be objects");
    }
    const role = entry["role"];
    const hostRole = role === "toolResult" ? "tool" : role;
    if (hostRole !== "user" && hostRole !== "assistant"
        && hostRole !== "tool") {
      throw new HostCallbackError(
        "context_unsupported", `unsupported message role ${String(role)}`);
    }
    const text = textOfBlocks(entry["content"]);
    if (text.length === 0) {
      throw new HostCallbackError(
        "context_unsupported", "empty message text refuses");
    }
    messages.push({ role: hostRole, content: text });
  }
  if (messages.length === 0) {
    throw new HostCallbackError(
      "context_unsupported", "context carries no messages");
  }
  return messages;
}

function checkOptions(options: Record<string, unknown> | undefined): void {
  if (options === undefined) return;
  if (!isRecord(options)) {
    throw new HostCallbackError(
      "options_unsupported", "options must be an object");
  }
  for (const [key, value] of Object.entries(options)) {
    if (value === undefined) continue;
    if (key === "apiKey" || key === "headers" || key === "getApiKey") {
      throw new HostCallbackError(
        "plaintext_credential",
        `options.${key} would bring credentials into the sidecar; `
        + "provider resolution stays in the Python host");
    }
    if (LOOP_OPTION_FIELDS.has(key)) continue;
    if (SEMANTIC_OPTION_FIELDS.has(key)) {
      throw new HostCallbackError(
        "options_unsupported",
        `options.${key} is not accepted by the host model.stream face yet`);
    }
    throw new HostCallbackError(
      "options_unsupported", `unknown stream option ${key} refuses`);
  }
  const signal = options["signal"];
  if (isRecord(signal) && signal["aborted"] === true) {
    throw new HostCallbackError("aborted", "stream aborted before send");
  }
}

function zeroUsage(): Record<string, unknown> {
  return {
    input: 0, output: 0, cacheRead: 0, cacheWrite: 0, totalTokens: 0,
    cost: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0, total: 0,
            status: "unavailable" },
  };
}

function baseMessage(model: AgentCoreModelLike): AssistantMessageLike {
  return {
    role: "assistant",
    content: [],
    api: typeof model?.api === "string" ? model.api : "",
    provider: typeof model?.provider === "string" ? model.provider : "",
    model: typeof model?.id === "string" ? model.id : "",
    usage: zeroUsage(),
    stopReason: "stop",
    timestamp: Date.now(),
  };
}

interface HostStreamResult {
  text: string;
  chunks: string[];
  model: string;
}

function validateStreamResult(result: unknown): HostStreamResult {
  if (!isRecord(result) || typeof result["text"] !== "string"
      || result["text"].length === 0
      || !Array.isArray(result["chunks"])
      || result["chunks"].some((chunk) => typeof chunk !== "string")
      || result["chunks"].join("") !== result["text"]
      || (result["chunk_count"] !== undefined
          && result["chunk_count"] !== result["chunks"].length)) {
    throw new HostCallbackError(
      "result_invalid",
      "host model.stream result must carry text + matching chunks");
  }
  return {
    text: result["text"],
    chunks: result["chunks"] as string[],
    model: typeof result["model"] === "string" ? result["model"] : "",
  };
}

class HostEventStream implements AssistantMessageEventStreamLike {
  private queue: AssistantMessageEventLike[] = [];
  private waiters: ((value: IteratorResult<AssistantMessageEventLike>) => void)[] = [];
  private done = false;
  private final: Promise<AssistantMessageLike>;
  private resolveFinal!: (message: AssistantMessageLike) => void;

  constructor() {
    this.final = new Promise((resolve) => {
      this.resolveFinal = resolve;
    });
  }

  push(event: AssistantMessageEventLike): void {
    if (this.done) return;
    const waiter = this.waiters.shift();
    if (waiter) waiter({ value: event, done: false });
    else this.queue.push(event);
  }

  end(message: AssistantMessageLike): void {
    if (this.done) return;
    this.done = true;
    this.resolveFinal(message);
    for (const waiter of this.waiters) waiter({ value: undefined, done: true });
    this.waiters = [];
  }

  result(): Promise<AssistantMessageLike> {
    return this.final;
  }

  async *[Symbol.asyncIterator](): AsyncIterator<AssistantMessageEventLike> {
    for (;;) {
      const queued = this.queue.shift();
      if (queued !== undefined) {
        yield queued;
      } else if (this.done) {
        return;
      } else {
        const next = await new Promise<IteratorResult<AssistantMessageEventLike>>(
          (resolve) => this.waiters.push(resolve));
        if (next.done) return;
        yield next.value;
      }
    }
  }
}

export function createAgentCoreCallbacks(
  client: HostCallbackClient,
): AgentCoreCallbacks {
  async function runStream(
    model: AgentCoreModelLike,
    context: AgentCoreContextLike,
    options: Record<string, unknown> | undefined,
    stream: HostEventStream,
  ): Promise<void> {
    const partial = baseMessage(model);
    stream.push({ type: "start", partial });
    try {
      checkOptions(options);
      const messages = flattenContext(context);
      const result = validateStreamResult(
        await client.streamSimple({ messages }));
      if (result.model) partial.model = result.model;
      stream.push({ type: "text_start", contentIndex: 0, partial });
      let text = "";
      for (const chunk of result.chunks) {
        text += chunk;
        stream.push({
          type: "text_delta", contentIndex: 0, delta: chunk,
          partial: { ...partial, content: [{ type: "text", text }] },
        });
      }
      const message: AssistantMessageLike = {
        ...partial,
        content: [{ type: "text", text: result.text }],
        stopReason: "stop",
        timestamp: Date.now(),
      };
      stream.push({
        type: "text_end", contentIndex: 0, content: result.text,
        partial: message,
      });
      stream.push({ type: "done", reason: "stop", message });
      stream.end(message);
    } catch (error) {
      const reason = error instanceof HostCallbackError
        ? error.reason : "host_error";
      const message: AssistantMessageLike = {
        ...partial,
        content: [],
        stopReason: reason === "aborted" ? "aborted" : "error",
        errorCode: reason,
        errorMessage: error instanceof Error ? error.message : String(error),
        timestamp: Date.now(),
      };
      stream.push({
        type: "error",
        reason: message.stopReason,
        error: message,
      });
      stream.end(message);
    }
  }

  function streamSimple(
    model: AgentCoreModelLike,
    context: AgentCoreContextLike,
    options?: Record<string, unknown>,
  ): AssistantMessageEventStreamLike {
    const stream = new HostEventStream();
    void runStream(model, context, options, stream);
    return stream;
  }

  async function completeSimple(
    model: AgentCoreModelLike,
    context: AgentCoreContextLike,
    options?: Record<string, unknown>,
  ): Promise<AssistantMessageLike> {
    return streamSimple(model, context, options).result();
  }

  function hostTool(spec: HostToolSpec): HostToolLike {
    if (!isRecord(spec) || typeof spec.name !== "string" || !spec.name
        || typeof spec.label !== "string" || !spec.label
        || typeof spec.description !== "string" || !spec.description
        || !isRecord(spec.parameters)
        || typeof spec.category !== "string" || !spec.category) {
      throw new HostCallbackError(
        "tool_spec_invalid",
        "tool spec requires name/label/description/parameters/category");
    }
    return {
      name: spec.name,
      label: spec.label,
      description: spec.description,
      parameters: spec.parameters,
      async execute(toolCallId, params, signal) {
        if (signal && signal.aborted === true) {
          throw new HostCallbackError(
            "aborted", "tool execution aborted before send");
        }
        if (typeof toolCallId !== "string" || !toolCallId
            || !isRecord(params)) {
          throw new HostCallbackError(
            "tool_call_invalid", "tool execute requires id + params object");
        }
        const payload: Record<string, unknown> = {
          tool: spec.name,
          tool_call_id: toolCallId,
          category: spec.category,
          args: params,
        };
        if (spec.approval_id !== undefined) {
          payload["approval_id"] = spec.approval_id;
        }
        if (spec.approver_id !== undefined) {
          payload["approver_id"] = spec.approver_id;
        }
        const result = await client.executeTool(payload);
        if (!isRecord(result)) {
          throw new HostCallbackError(
            "result_invalid", "host tool.execute result must be an object");
        }
        let content: { type: "text"; text: string }[];
        if (typeof result["text"] === "string") {
          content = [{ type: "text", text: result["text"] }];
        } else if (Array.isArray(result["content"])
                   && result["content"].every(
                     (block) => isRecord(block)
                       && block["type"] === "text"
                       && typeof block["text"] === "string")) {
          content = result["content"] as { type: "text"; text: string }[];
        } else {
          throw new HostCallbackError(
            "result_invalid",
            "host tool.execute result must carry text or text content");
        }
        return {
          content,
          details: result["details"],
          ...(result["terminate"] === true ? { terminate: true } : {}),
        };
      },
    };
  }

  return { streamSimple, completeSimple, hostTool };
}
