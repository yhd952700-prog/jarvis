// Mount-plan preparation: the pure-algorithm face of OpenClaw
// src/agents/sandbox/mount-plan.ts + mount-plan.prepare.ts @66c4daa,
// MIT License. Upstream mount-plan.ts proper is bound to a container
// engine (inspect/exec mountinfo reconciliation); that engine face is
// NOT ported — JARVIS execution backends stay separately registered
// and only the plan is prepared and validated here, before any
// backend runs (the mount-plan.prepare contract).
//
// Plan rules carried over from the former Python layer
// (src/computer/sandbox_policy.py plan_mounts, deleted as a second
// authority): every bind must parse, be absolute on both sides, pass
// validate-sandbox-security (blocked paths, allowed roots, reserved
// targets), carry only known options, and not duplicate or overlap
// another mount target. Default is read-only; "rw" must be explicit.
import { splitSandboxBindSpec } from "./bind-spec.ts";
import {
  isSandboxHostPathAbsolute,
  normalizeSandboxHostPath,
  resolveSandboxHostPathViaExistingAncestor,
} from "./host-paths.ts";
import {
  SandboxSecurityError,
  validateSandboxSecurity,
  type SandboxSecurityConfig,
} from "./validate-sandbox-security.ts";

export type PlannedMount = {
  hostPath: string;
  containerPath: string;
  readOnly: boolean;
};

const KNOWN_BIND_OPTIONS = new Set([
  "ro",
  "rw",
  "z",
  "shared",
  "slave",
  "private",
  "rshared",
  "rslave",
  "rprivate",
  "cached",
  "delegated",
  "consistent",
]);

function isInside(child: string, parent: string): boolean {
  return child === parent || child.startsWith(parent.endsWith("/") ? parent : `${parent}/`);
}

export function prepareMountPlan(
  binds: string[],
  options?: { allowedSourceRoots?: string[]; homeDir?: string; backend?: string },
): PlannedMount[] {
  // Single validation authority: blocked/reserved/outside-roots rules
  // live in validate-sandbox-security.ts, not re-decided here.
  const cfg: SandboxSecurityConfig = {
    binds,
    allowedSourceRoots: options?.allowedSourceRoots,
    homeDir: options?.homeDir,
    backend: options?.backend,
  };
  validateSandboxSecurity(cfg);

  const plan: PlannedMount[] = [];
  const seenTargets = new Map<string, string>();
  for (const raw of binds) {
    const parsed = splitSandboxBindSpec(raw, { allowWindowsContainerPath: true });
    if (!parsed) {
      throw new SandboxSecurityError("bind_unparseable", `bind mount "${raw}" does not parse`);
    }
    if (!isSandboxHostPathAbsolute(parsed.container)) {
      throw new SandboxSecurityError(
        "container_path_not_absolute",
        `bind mount "${raw}" container path is not absolute`,
      );
    }
    const containerPath = normalizeSandboxHostPath(parsed.container);
    if (seenTargets.has(containerPath)) {
      throw new SandboxSecurityError(
        "mount_target_collision",
        `mount target "${parsed.container}" is mounted twice`,
      );
    }
    for (const other of seenTargets.keys()) {
      if (isInside(containerPath, other) || isInside(other, containerPath)) {
        throw new SandboxSecurityError(
          "mount_target_overlap",
          `mount target "${parsed.container}" overlaps "${other}"`,
        );
      }
    }
    const opts = parsed.options
      .split(",")
      .map((option) => option.trim())
      .filter(Boolean);
    const unknown = opts.filter((option) => !KNOWN_BIND_OPTIONS.has(option.toLowerCase()));
    if (unknown.length > 0) {
      throw new SandboxSecurityError(
        "bind_option_unknown",
        `bind mount "${raw}" has unknown options: ${unknown.join(",")}`,
      );
    }
    const hostPath = resolveSandboxHostPathViaExistingAncestor(
      normalizeSandboxHostPath(parsed.host),
    );
    seenTargets.set(containerPath, hostPath);
    plan.push({
      hostPath,
      containerPath,
      readOnly: !opts.some((option) => option.toLowerCase() === "rw"),
    });
  }
  return plan;
}
