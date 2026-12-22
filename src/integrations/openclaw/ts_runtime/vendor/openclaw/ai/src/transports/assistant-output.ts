import type { Api, AssistantMessage, Model } from "@openclaw/llm-core";
import { createEmptyTransportUsage } from "../transports.ts";

export function createAssistantOutput(
  model: Pick<Model, "api" | "provider" | "id">,
  api: Api = model.api,
): AssistantMessage {
  return {
    role: "assistant",
    content: [],
    api,
    provider: model.provider,
    model: model.id,
    usage: createEmptyTransportUsage(),
    stopReason: "stop",
    timestamp: Date.now(),
  };
}
