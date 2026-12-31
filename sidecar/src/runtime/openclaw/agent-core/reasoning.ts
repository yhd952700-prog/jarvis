// OpenClaw payload subset A (2026-12-26): mechanical adaptation of vendored
// upstream (MIT 66c4daa), bare specifiers rewritten relative; agent.step
// switch remains OFF (503 runtime_not_wired) until wiring acceptance.
import {
  resolveClaudeFable5ModelIdentity,
  resolveClaudeOpus5ModelIdentity,
  resolveClaudeSonnet5ModelIdentity,
  type Model,
  type SimpleStreamOptions,
} from "../llm-core/index.ts";
import type { ThinkingLevel } from "./types.ts";

export function resolveAgentReasoningOption(
  model: Model,
  thinkingLevel: ThinkingLevel,
): SimpleStreamOptions["reasoning"] {
  if (thinkingLevel !== "off") {
    return thinkingLevel;
  }
  const offFallback =
    model.thinkingLevelMap?.off ??
    ((model.api === "anthropic-messages" || model.api === "bedrock-converse-stream") &&
    resolveClaudeFable5ModelIdentity(model)
      ? "low"
      : undefined);
  switch (offFallback) {
    case "minimal":
    case "low":
    case "medium":
    case "high":
    case "xhigh":
    case "max":
      return offFallback;
    default:
      return model.thinkingLevelMap?.off !== null ||
        (model.api === "anthropic-messages" &&
          (resolveClaudeSonnet5ModelIdentity(model) || resolveClaudeOpus5ModelIdentity(model)))
        ? "off"
        : undefined;
  }
}
