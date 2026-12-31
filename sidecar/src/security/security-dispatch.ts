// Security dispatch: the one entry the persistent sidecar host and
// the Python oneshot adapter both call. Decisions live in the ported
// modules (validate-sandbox-security / mount-plan / network-mode /
// tool-policy / sanitize-env-vars / bind-spec); this file only
// routes and shapes JSON. It holds no state and no second rule copy.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { splitSandboxBindSpec } from "./bind-spec.ts";
import { prepareMountPlan } from "./mount-plan.ts";
import { sanitizeEnvVars } from "./sanitize-env-vars.ts";
import { decideToolCall, resolveToolPolicy } from "./tool-policy.ts";
import {
  getBlockedBindReason,
  SandboxSecurityError,
  validateSandboxSecurity,
  type SandboxSecurityConfig,
} from "./validate-sandbox-security.ts";

export type SecurityRequest = {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
};

function asRecord(value: unknown, name: string): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new Error(`${name} must be an object`);
  }
  return value as Record<string, unknown>;
}

function asStringArray(value: unknown, name: string): string[] | undefined {
  if (value === undefined) return undefined;
  if (!Array.isArray(value) || value.some((item) => typeof item !== "string")) {
    throw new Error(`${name} must be an array of strings`);
  }
  return value as string[];
}

// JARVIS env seam (stricter than upstream sanitize-env-vars, carried
// over from the former Python layer): broader secret-name pattern,
// and values upstream only warns about (base64-credential-shaped or
// over 32KiB) are blocked, not passed through with a warning.
const JARVIS_SECRET_NAME_PATTERN =
  /(SECRET|TOKEN|PASSWORD|PASSWD|API[_-]?KEY|PRIVATE[_-]?KEY|CREDENTIAL|AUTH|SESSION|COOKIE|BEARER)/i;

export function sanitizeSandboxEnv(
  env: Record<string, string | undefined>,
  strictMode = false,
): { allowed: Record<string, string>; blocked: string[]; warnings: string[] } {
  const result = sanitizeEnvVars(env, {
    strictMode,
    customBlockedPatterns: [JARVIS_SECRET_NAME_PATTERN],
  });
  const allowed = { ...result.allowed };
  const blocked = [...result.blocked];
  for (const warning of result.warnings) {
    const key = warning.split(":")[0] ?? "";
    if (key && key in allowed) {
      delete allowed[key];
      blocked.push(key);
    }
  }
  return { allowed, blocked, warnings: result.warnings };
}

function sandboxConfig(params: Record<string, unknown>): SandboxSecurityConfig {
  const cfg: SandboxSecurityConfig = { ...params };
  delete cfg.env;
  delete cfg.allowed_roots;
  delete cfg.home_dir;
  cfg.binds = asStringArray(params.binds, "binds");
  cfg.allowedSourceRoots =
    asStringArray(params.allowedSourceRoots, "allowedSourceRoots") ??
    asStringArray(params.allowed_roots, "allowed_roots");
  cfg.capAdd = asStringArray(params.capAdd ?? params.cap_add, "capAdd");
  delete cfg.cap_add;
  cfg.devices = asStringArray(params.devices, "devices");
  cfg.network = (params.network ?? params.network_mode) as string | undefined;
  delete cfg.network_mode;
  cfg.seccompProfile = (params.seccompProfile ?? params.seccomp_profile) as string | undefined;
  delete cfg.seccomp_profile;
  cfg.apparmorProfile = (params.apparmorProfile ?? params.apparmor_profile) as string | undefined;
  delete cfg.apparmor_profile;
  cfg.homeDir = (params.homeDir ?? params.home_dir) as string | undefined;
  return cfg;
}

export function dispatchSecurity(request: SecurityRequest): unknown {
  if (typeof request.space_id !== "string" || !request.space_id.trim()) {
    throw new Error("space_id is required");
  }
  const params = asRecord(request.params ?? {}, "params");
  switch (request.method) {
    case "sandbox_validate": {
      const cfg = sandboxConfig(params);
      validateSandboxSecurity(cfg);
      const mounts = prepareMountPlan(cfg.binds ?? [], {
        allowedSourceRoots: cfg.allowedSourceRoots,
        homeDir: cfg.homeDir,
        backend: cfg.backend,
      });
      const env = sanitizeSandboxEnv(
        asRecord(params.env ?? {}, "env") as Record<string, string | undefined>,
      );
      return {
        mounts: mounts.map((mount) => ({
          host_path: mount.hostPath,
          container_path: mount.containerPath,
          read_only: mount.readOnly,
        })),
        env: env.allowed,
        blocked_env: env.blocked,
        env_warnings: env.warnings,
      };
    }
    case "mount_plan": {
      const mounts = prepareMountPlan(asStringArray(params.binds, "binds") ?? [], {
        allowedSourceRoots:
          asStringArray(params.allowedSourceRoots, "allowedSourceRoots") ??
          asStringArray(params.allowed_roots, "allowed_roots"),
        homeDir: (params.homeDir ?? params.home_dir) as string | undefined,
        backend: params.backend as string | undefined,
      });
      return {
        mounts: mounts.map((mount) => ({
          host_path: mount.hostPath,
          container_path: mount.containerPath,
          read_only: mount.readOnly,
        })),
      };
    }
    case "blocked_bind_reason": {
      const reason = getBlockedBindReason(
        String(params.bind ?? ""),
        (params.homeDir ?? params.home_dir) as string | undefined,
      );
      return {
        reason: reason
          ? `${reason.kind}:${"blockedPath" in reason ? reason.blockedPath : reason.sourcePath}`
          : null,
      };
    }
    case "split_bind_spec": {
      const parsed = splitSandboxBindSpec(String(params.spec ?? ""), {
        allowWindowsContainerPath: params.allow_windows_container_path === true,
      });
      return { parsed: parsed ? [parsed.host, parsed.container, parsed.options] : null };
    }
    case "sanitize_env": {
      return sanitizeSandboxEnv(
        asRecord(params.env ?? {}, "env") as Record<string, string | undefined>,
        params.strict === true,
      );
    }
    case "tool_policy_decide": {
      return decideToolCall({
        tool: String(params.tool ?? ""),
        agent: params.agent as never,
        global: params.global as never,
        defaultDeny: asStringArray(params.default_deny, "default_deny"),
        registry: params.registry as never,
        annotations: params.annotations as Record<string, unknown> | undefined,
      });
    }
    case "tool_policy_resolve": {
      return resolveToolPolicy({
        agent: params.agent as never,
        global: params.global as never,
        defaultDeny: asStringArray(params.default_deny, "default_deny"),
        registry: params.registry as never,
      });
    }
    default:
      throw new Error(`unknown security method: ${String(request.method)}`);
  }
}

// One-shot JSON entry, same envelope as computer-recovery.ts:
// `echo '<request>' | node sidecar/src/security/security-dispatch.ts`
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(readFileSync(0, "utf8")) as SecurityRequest;
    process.stdout.write(JSON.stringify({ ok: true, result: dispatchSecurity(request) }));
  } catch (error) {
    const err = error as Error & { reason?: string; kind?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: {
          name: err.name,
          message: err.message,
          reason: err instanceof SandboxSecurityError ? err.reason : undefined,
          kind: err instanceof SandboxSecurityError ? err.kind : undefined,
        },
      }),
    );
    process.exitCode = 1;
  }
}
