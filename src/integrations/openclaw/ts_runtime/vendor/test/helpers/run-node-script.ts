// JARVIS-written minimal test-only retention runner (2026-12-23,
// OpenClaw 8-suites audit slice C). This is NOT vendored upstream code:
// the upstream helper's closure drags in its host process-management /
// daemon runtime (managed-child-process, runtime-worker-url), which
// would duplicate JARVIS task/process authority. This file implements
// only the semantics the three vendored retention suites use: spawn
// `node --expose-gc <entry> [args]` for a source-tree test-support
// entry, bounded output, timeout, and abort-signal handling.
// Test-only: never imported by runtime/sidecar code, never shipped in
// the sidecar payload.
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";

export type RetentionEntrypoint = {
  currentModuleUrl: string;
  sourceWorkerName: string;
  distWorkerPath: string;
};

export type RetentionRunOptions = {
  cwd: string;
  signal?: AbortSignal;
  timeoutMs?: number;
};

export type RetentionRunResult = {
  error: Error | undefined;
  status: number | null;
  stdout: string;
  stderr: string;
};

const DEFAULT_TIMEOUT_MS = 15_000;
const MAX_OUTPUT_BYTES = 64 * 1024;
const KILL_GRACE_MS = 2_000;

export async function runRetentionNodeScript(
  entrypoint: RetentionEntrypoint,
  options: RetentionRunOptions,
  args: readonly string[] = [],
): Promise<RetentionRunResult> {
  // Vendor layout is source-only (no dist build), so only the source
  // branch of the upstream entrypoint contract is resolvable here:
  // <dir of currentModuleUrl>/<sourceWorkerName>.ts. distWorkerPath is
  // accepted for contract compatibility and deliberately unused.
  const entryPath = fileURLToPath(
    new URL(`./${entrypoint.sourceWorkerName}.ts`, entrypoint.currentModuleUrl),
  );
  if (!existsSync(entryPath)) {
    return {
      error: new Error(`retention entry not found: ${entryPath}`),
      status: null,
      stdout: "",
      stderr: "",
    };
  }
  if (options.signal?.aborted) {
    return {
      error: new Error("retention run aborted before spawn"),
      status: null,
      stdout: "",
      stderr: "",
    };
  }
  return await new Promise<RetentionRunResult>((resolve) => {
    const child = spawn(process.execPath, ["--expose-gc", entryPath, ...args], {
      cwd: options.cwd,
      env: process.env,
      stdio: ["ignore", "pipe", "pipe"],
    });
    let stdout = "";
    let stderr = "";
    let failure: Error | undefined;
    let settled = false;
    let graceTimer: ReturnType<typeof setTimeout> | undefined;

    const terminate = (reason: Error) => {
      if (failure === undefined) {
        failure = reason;
      }
      child.kill("SIGTERM");
      graceTimer ??= setTimeout(() => child.kill("SIGKILL"), KILL_GRACE_MS);
      graceTimer.unref();
    };
    const timeoutTimer = setTimeout(
      () => terminate(new Error(`retention run timed out after ${options.timeoutMs ?? DEFAULT_TIMEOUT_MS}ms`)),
      options.timeoutMs ?? DEFAULT_TIMEOUT_MS,
    );
    timeoutTimer.unref();
    const onAbort = () => terminate(new Error("retention run aborted"));
    options.signal?.addEventListener("abort", onAbort, { once: true });

    const collect = (chunk: Buffer, isStdout: boolean) => {
      const text = chunk.toString("utf8");
      if (isStdout) {
        stdout += text;
      } else {
        stderr += text;
      }
      if (stdout.length + stderr.length > MAX_OUTPUT_BYTES) {
        stdout = stdout.slice(0, MAX_OUTPUT_BYTES);
        stderr = stderr.slice(0, MAX_OUTPUT_BYTES);
        terminate(new Error(`retention run output exceeded ${MAX_OUTPUT_BYTES} bytes`));
      }
    };
    child.stdout.on("data", (chunk: Buffer) => collect(chunk, true));
    child.stderr.on("data", (chunk: Buffer) => collect(chunk, false));
    child.on("error", (error) => {
      failure ??= error;
    });
    child.on("close", (status) => {
      if (settled) {
        return;
      }
      settled = true;
      clearTimeout(timeoutTimer);
      if (graceTimer !== undefined) {
        clearTimeout(graceTimer);
      }
      options.signal?.removeEventListener("abort", onAbort);
      resolve({ error: failure, status, stdout, stderr });
    });
  });
}
