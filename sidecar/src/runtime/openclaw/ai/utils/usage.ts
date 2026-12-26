// OpenClaw payload subset A (2026-12-26): mechanical adaptation of vendored
// upstream (MIT 66c4daa), bare specifiers rewritten relative; agent.step
// switch remains OFF (503 runtime_not_wired) until wiring acceptance.
export function createZeroUsage() {
  return {
    input: 0,
    output: 0,
    cacheRead: 0,
    cacheWrite: 0,
    totalTokens: 0,
    cost: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0, total: 0 },
  };
}
