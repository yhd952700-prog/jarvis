// Ported verbatim from OpenClaw src/agents/sandbox/bind-spec.ts
// Upstream commit 66c4daa, MIT License (see sidecar NOTICE registration in
// REPORT-dual-engine-vuln-map-20261219.md). No JARVIS changes.
export function splitSandboxBindSpec(
  spec: string,
  options?: { allowWindowsContainerPath?: boolean },
): {
  host: string;
  container: string;
  options: string;
} | null {
  const separator = getBindSeparatorIndex(spec);
  if (separator === -1) {
    return null;
  }

  const host = spec.slice(0, separator);
  const rest = spec.slice(separator + 1);
  const optionsStart =
    options?.allowWindowsContainerPath === true ? getBindSeparatorIndex(rest) : rest.indexOf(":");
  if (optionsStart === -1) {
    return { host, container: rest, options: "" };
  }
  return {
    host,
    container: rest.slice(0, optionsStart),
    options: rest.slice(optionsStart + 1),
  };
}

function getBindSeparatorIndex(spec: string): number {
  const hasDriveLetterPrefix = /^[A-Za-z]:[\\/]/.test(spec);
  return spec.indexOf(":", hasDriveLetterPrefix ? 2 : 0);
}
