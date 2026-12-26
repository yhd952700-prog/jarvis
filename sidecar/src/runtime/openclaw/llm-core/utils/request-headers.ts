// OpenClaw payload subset A (2026-12-26): mechanical adaptation of vendored
// upstream (MIT 66c4daa), bare specifiers rewritten relative; agent.step
// switch remains OFF (503 runtime_not_wired) until wiring acceptance.
import type { ModelRequestHeaders } from "../types.ts";

export function omitNullRequestHeaders(
  headers: ModelRequestHeaders | undefined,
): Record<string, string> | undefined {
  if (!headers) {
    return undefined;
  }
  const result: Record<string, string> = {};
  for (const [name, value] of Object.entries(headers)) {
    if (value !== null) {
      result[name] = value;
    }
  }
  return result;
}
