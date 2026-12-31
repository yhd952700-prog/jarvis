// Mechanical adaptation (payload A): upstream .mjs profile face as .ts;
// no compiler bootstrap in sidecar, profile is dynamic-execution.
export function getRuntimeExecutionProfile(): string {
  return "dynamic-execution";
}
