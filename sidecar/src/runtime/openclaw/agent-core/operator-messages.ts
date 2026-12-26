// OpenClaw payload subset A (2026-12-26): mechanical adaptation of vendored
// upstream (MIT 66c4daa), bare specifiers rewritten relative; agent.step
// switch remains OFF (503 runtime_not_wired) until wiring acceptance.
import { asOptionalRecord } from "../normalization-core/record-coerce.ts";

export const SYSTEM_UPDATE_MESSAGE_CUSTOM_TYPE = "openclaw.system-update";

export function isSystemPromptUpdateBoundary(value: unknown): boolean {
  const entry = asOptionalRecord(value);
  return (
    entry?.type === "reset" ||
    entry?.type === "compaction" ||
    (entry?.type === "custom" &&
      entry.customType === "openclaw.system-prompt" &&
      asOptionalRecord(entry.data)?.restart === true)
  );
}

export function getOpenClawSystemUpdateKind(value: unknown) {
  const entry = asOptionalRecord(value);
  const message = entry?.type === "message" ? asOptionalRecord(entry.message) : entry;
  if (
    !message ||
    (message.role !== "custom" && message.type !== "custom_message") ||
    message.customType !== SYSTEM_UPDATE_MESSAGE_CUSTOM_TYPE
  ) {
    return undefined;
  }
  const kind = asOptionalRecord(message.details)?.kind;
  return kind === "prompt-update" || kind === "runtime-context" ? kind : undefined;
}

export function isOpenClawSystemUpdateMessage(message: {
  role: string;
  customType?: string;
}): boolean {
  return message.role === "custom" && message.customType === SYSTEM_UPDATE_MESSAGE_CUSTOM_TYPE;
}

export function orderSystemUpdateMessages<T extends { role: string; customType?: string }>(
  messages: T[],
): T[] {
  if (!messages.some(isOpenClawSystemUpdateMessage)) {
    return messages;
  }
  return [
    ...messages.filter((message) => !isOpenClawSystemUpdateMessage(message)),
    ...messages.filter(isOpenClawSystemUpdateMessage),
  ];
}
