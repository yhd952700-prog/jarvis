// OpenClaw payload subset A (2026-12-26): mechanical adaptation of vendored
// upstream (MIT 66c4daa), bare specifiers rewritten relative; agent.step
// switch remains OFF (503 runtime_not_wired) until wiring acceptance.
export function toStringifiedError(value: unknown): Error {
  return value instanceof Error ? value : new Error(String(value));
}
