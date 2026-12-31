// OpenClaw payload subset A (2026-12-26): mechanical adaptation of vendored
// upstream (MIT 66c4daa), bare specifiers rewritten relative; agent.step
// switch remains OFF (503 runtime_not_wired) until wiring acceptance.
import type { AgentMessage } from "./types.ts";

export const TRANSCRIPT_NOT_CONTINUABLE_ERROR_CODE = "openclaw_transcript_not_continuable";
export const REPETITIVE_OUTPUT_ERROR_MESSAGE =
  "Repetitive output stopped. Shorten or rephrase your request before retrying.";
export const REPETITIVE_OUTPUT_STOPPED_TEXT = "[Repetitive output stopped]";

export function temporaryAuthorizationFailureKind(code: unknown) {
  if (code === "MCP_AUTHORIZATION_UNAVAILABLE") {
    return "auth_unavailable" as const;
  }
  return code === "refresh_contention" ? ("refresh_contention" as const) : undefined;
}

export class ToolArgumentValidationError extends Error {
  constructor(message: string, options?: ErrorOptions) {
    super(message, options);
    this.name = "ToolArgumentValidationError";
  }
}

export class TranscriptNotContinuableError extends Error {
  public readonly code = TRANSCRIPT_NOT_CONTINUABLE_ERROR_CODE;
  public readonly role: AgentMessage["role"];

  constructor(role: AgentMessage["role"]) {
    super(`Cannot continue from message role: ${role}`);
    this.name = "TranscriptNotContinuableError";
    this.role = role;
  }
}
