// OpenClaw payload subset A (2026-12-26): mechanical adaptation of vendored
// upstream (MIT 66c4daa), bare specifiers rewritten relative; agent.step
// switch remains OFF (503 runtime_not_wired) until wiring acceptance.
import { asNonNegativeFiniteNumber } from "../../normalization-core/number-coercion.ts";
import type { Usage } from "../types.ts";

export function resolveOpenAICacheSplit(params: {
  read: unknown;
  write: unknown;
  prompt: unknown;
}): {
  cacheRead: number;
  cacheWrite: number;
  cacheTelemetry?: NonNullable<Usage["cacheTelemetry"]>;
} {
  const cacheWrite = asNonNegativeFiniteNumber(params.write) ?? 0;
  const read = asNonNegativeFiniteNumber(params.read);
  if (read === undefined) {
    return { cacheRead: 0, cacheWrite, cacheTelemetry: { state: "unavailable" } };
  }
  const prompt = asNonNegativeFiniteNumber(params.prompt);
  return prompt !== undefined && read + cacheWrite > prompt
    ? { cacheRead: read, cacheWrite }
    : { cacheRead: read, cacheWrite, cacheTelemetry: { state: "available" } };
}
