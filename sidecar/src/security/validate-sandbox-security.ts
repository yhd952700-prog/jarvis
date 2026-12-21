// Ported from OpenClaw src/agents/sandbox/validate-sandbox-security.ts
// @66c4daa, MIT License. This module is the SINGLE sandbox-validation
// authority for JARVIS (dual-engine ruling): Python
// src/computer/sandbox_policy.py is a contract adapter only and holds
// no second copy of these rules.
//
// JARVIS adaptations (all fail-closed, none weaken upstream):
//  - OpenClaw config plumbing (SandboxDockerConfig, agentBindSource
//    config-path wording) is replaced by the plain config type below.
//  - The dangerouslyAllow* escape hatches are NOT carried over: any
//    such key in the config is itself a refusal.
//  - Reserved container targets are the union of upstream
//    (/workspace, /agent) and the former Python layer
//    (/agent-workspace).
//  - privileged / dangerous capabilities / device passthrough are
//    rejected outright (carried over from the former Python layer,
//    which was stricter than upstream here; deleting it must not
//    lose those rules). Network modes "privileged" and "ns:*" are
//    likewise blocked in addition to upstream host/container:*/podman
//    host-loopback rules.
//  - Home roots come from cfg.homeDir, HOME, USERPROFILE and
//    os.homedir() instead of OpenClaw's OPENCLAW_HOME/cwd fallback.
//  - Refusals carry a machine-readable reason code for the Python
//    adapter; messages keep upstream wording where upstream had one.
import os from "node:os";
import path from "node:path";
import { splitSandboxBindSpec } from "./bind-spec.ts";
import {
  getSandboxHostPathPolicyKey,
  isSandboxHostPathAbsolute,
  normalizeSandboxHostPath,
  resolveSandboxHostPathViaExistingAncestor,
} from "./host-paths.ts";
import { formatPodmanNetworkBlockedMessage, getBlockedNetworkModeReason } from "./network-mode.ts";
import { mountTargetCoversPodmanInit, PODMAN_INIT_PATH } from "./podman-init-mount.ts";

const BLOCKED_HOST_PATHS = [
  "/etc",
  "/private/etc",
  "/proc",
  "/sys",
  "/dev",
  "/root",
  "/boot",
  "/run",
  "/var/run",
  "/private/var/run",
  "/var/run/docker.sock",
  "/private/var/run/docker.sock",
  "/run/docker.sock",
];

const BLOCKED_HOME_SUBPATHS = [
  ".aws",
  ".cargo",
  ".config",
  ".docker",
  ".gnupg",
  ".netrc",
  ".npm",
  ".ssh",
] as const;

const BLOCKED_SECCOMP_PROFILES = new Set(["unconfined"]);
const BLOCKED_APPARMOR_PROFILES = new Set(["unconfined"]);
// Upstream SANDBOX_AGENT_WORKSPACE_MOUNT is "/agent" (constants.ts);
// "/agent-workspace" is the former Python layer's reserved target.
const RESERVED_CONTAINER_TARGET_PATHS = ["/workspace", "/agent", "/agent-workspace"];

// Carried over from the former Python layer (stricter than upstream).
const DANGEROUS_CAPABILITIES = new Set([
  "ALL",
  "SYS_ADMIN",
  "SYS_MODULE",
  "SYS_PTRACE",
  "SYS_TIME",
  "NET_ADMIN",
  "DAC_READ_SEARCH",
  "DAC_OVERRIDE",
  "MKNOD",
  "SYS_RAWIO",
  "AUDIT_CONTROL",
  "MAC_ADMIN",
  "MAC_OVERRIDE",
]);

export class SandboxSecurityError extends Error {
  reason: string;
  kind: string | undefined;
  constructor(reason: string, message: string, kind?: string) {
    super(message);
    this.name = "SandboxSecurityError";
    this.reason = reason;
    this.kind = kind;
  }
}

export type SandboxSecurityConfig = {
  binds?: string[];
  allowedSourceRoots?: string[];
  network?: string;
  backend?: string;
  seccompProfile?: string;
  apparmorProfile?: string;
  privileged?: boolean;
  capAdd?: string[];
  devices?: string[];
  homeDir?: string;
  [key: string]: unknown;
};

type BlockedBindSourceReason =
  | { kind: "targets"; blockedPath: string }
  | { kind: "covers"; blockedPath: string }
  | { kind: "non_absolute"; sourcePath: string };

type BlockedBindReason =
  | BlockedBindSourceReason
  | { kind: "podman_init_target" }
  | { kind: "outside_allowed_roots"; sourcePath: string; allowedRoots: string[] }
  | { kind: "reserved_target"; targetPath: string; reservedPath: string };

function parseBindSourcePath(bind: string): string {
  return splitSandboxBindSpec(bind)?.host ?? bind;
}

export function getBlockedBindReason(
  bind: string,
  homeDir?: string,
): BlockedBindSourceReason | null {
  const sourceRaw = parseBindSourcePath(bind);
  if (!isSandboxHostPathAbsolute(sourceRaw)) {
    return { kind: "non_absolute", sourcePath: sourceRaw };
  }
  const normalized = normalizeSandboxHostPath(sourceRaw);
  const blockedHostPaths = getBlockedHostPaths(homeDir);
  const directReason = getBlockedReasonForSourcePath(normalized, blockedHostPaths);
  if (directReason) {
    return directReason;
  }

  const canonical = resolveSandboxHostPathViaExistingAncestor(normalized);
  if (canonical !== normalized) {
    return getBlockedReasonForSourcePath(canonical, blockedHostPaths);
  }

  return null;
}

function getBlockedReasonForSourcePath(
  sourceNormalized: string,
  blockedHostPaths: string[],
): BlockedBindSourceReason | null {
  if (sourceNormalized === "/") {
    return { kind: "covers", blockedPath: "/" };
  }
  for (const blocked of blockedHostPaths) {
    if (isPathInsidePolicyPath(blocked, sourceNormalized)) {
      return { kind: "targets", blockedPath: blocked };
    }
    if (isPathInsidePolicyPath(sourceNormalized, blocked)) {
      return { kind: "covers", blockedPath: blocked };
    }
  }

  return null;
}

function getBlockedHostPaths(homeDir?: string): string[] {
  const blocked = new Set(BLOCKED_HOST_PATHS.map(normalizeSandboxHostPath));
  // JARVIS Windows-first addition: system dirs are the /etc analogue.
  // Derived from the live environment so a non-C: system drive is
  // covered, plus the conventional C: locations as a floor.
  for (const candidate of [
    process.env.SystemRoot,
    process.env.ProgramFiles,
    process.env["ProgramFiles(x86)"],
    process.env.ProgramData,
    "C:/Windows",
    "C:/Program Files",
    "C:/Program Files (x86)",
    "C:/ProgramData",
  ]) {
    if (candidate) blocked.add(normalizeSandboxHostPath(candidate));
  }
  for (const home of getBlockedHomeRoots(homeDir)) {
    for (const suffix of BLOCKED_HOME_SUBPATHS) {
      blocked.add(normalizeSandboxHostPath(path.posix.join(home, suffix)));
    }
  }
  return [...blocked];
}

function getBlockedHomeRoots(homeDir?: string): string[] {
  const roots = new Set<string>();
  for (const candidate of [homeDir, process.env.HOME, process.env.USERPROFILE, os.homedir()]) {
    if (!candidate) {
      continue;
    }
    const normalized = normalizeSandboxHostPath(candidate);
    if (normalized !== "/") {
      roots.add(normalized);
    }
    const canonical = resolveSandboxHostPathViaExistingAncestor(normalized);
    if (canonical !== "/") {
      roots.add(canonical);
    }
  }
  return [...roots];
}

function normalizeAllowedRoots(roots: string[] | undefined): string[] {
  if (!roots?.length) {
    return [];
  }
  const normalized = roots.filter(isSandboxHostPathAbsolute).map(normalizeSandboxHostPath);
  const expanded = new Set<string>();
  for (const root of normalized) {
    expanded.add(root);
    const real = resolveSandboxHostPathViaExistingAncestor(root);
    if (real !== root) {
      expanded.add(real);
    }
  }
  return [...expanded];
}

function isPathInsidePolicyPath(root: string, target: string): boolean {
  const rootKey = getSandboxHostPathPolicyKey(root);
  const targetKey = getSandboxHostPathPolicyKey(target);
  if (rootKey === "/") {
    return true;
  }
  const rootPrefix = rootKey.endsWith("/") ? rootKey : `${rootKey}/`;
  return targetKey === rootKey || targetKey.startsWith(rootPrefix);
}

function getOutsideAllowedRootsReason(
  sourceNormalized: string,
  allowedRoots: string[],
): BlockedBindReason | null {
  if (allowedRoots.length === 0) {
    return null;
  }
  for (const root of allowedRoots) {
    if (isPathInsidePolicyPath(root, sourceNormalized)) {
      return null;
    }
  }
  return {
    kind: "outside_allowed_roots",
    sourcePath: sourceNormalized,
    allowedRoots,
  };
}

function getReservedTargetReason(bind: string): BlockedBindReason | null {
  const targetRaw = splitSandboxBindSpec(bind)?.container;
  if (!targetRaw || !targetRaw.startsWith("/")) {
    return null;
  }
  const target = normalizeSandboxHostPath(targetRaw);
  for (const reserved of RESERVED_CONTAINER_TARGET_PATHS) {
    if (isPathInsidePolicyPath(reserved, target)) {
      return {
        kind: "reserved_target",
        targetPath: target,
        reservedPath: reserved,
      };
    }
  }
  return null;
}

function formatBindRefusal(bind: string, reason: BlockedBindReason): string {
  const prefix = `Sandbox security: bind mount "${bind}"`;
  if (reason.kind === "non_absolute") {
    return (
      `${prefix} uses a non-absolute source path "${reason.sourcePath}". ` +
      "Only absolute POSIX or Windows drive-letter paths are supported for sandbox binds."
    );
  }
  if (reason.kind === "outside_allowed_roots") {
    return (
      `${prefix} source "${reason.sourcePath}" is outside allowed roots (${reason.allowedRoots.join(", ")}).`
    );
  }
  if (reason.kind === "podman_init_target") {
    return `${prefix} conflicts with Podman's init path at ${PODMAN_INIT_PATH}. Remove the bind or change its target.`;
  }
  if (reason.kind === "reserved_target") {
    return (
      `${prefix} targets reserved container path "${reason.reservedPath}" ` +
      `(resolved target: "${reason.targetPath}"). This can shadow sandbox mounts.`
    );
  }
  const verb = reason.kind === "covers" ? "covers" : "targets";
  return (
    `${prefix} ${verb} blocked path "${reason.blockedPath}". ` +
    "Mounting system directories, credential paths, or Docker socket paths into sandbox containers is not allowed. " +
    "Use project-specific paths instead (e.g. /home/user/myproject)."
  );
}

const REASON_BY_KIND: Record<string, string> = {
  targets: "bind_blocked",
  covers: "bind_blocked",
  non_absolute: "bind_blocked",
  podman_init_target: "bind_blocked",
  outside_allowed_roots: "bind_outside_allowed_roots",
  reserved_target: "reserved_container_target",
};

export function* iterateSandboxBindRefusals(cfg: SandboxSecurityConfig) {
  if (!cfg.binds?.length) {
    return;
  }

  const allowedRoots = normalizeAllowedRoots(cfg.allowedSourceRoots);
  for (const bind of cfg.binds) {
    if (!bind.trim()) {
      continue;
    }

    const target = cfg.backend === "podman" ? splitSandboxBindSpec(bind)?.container : undefined;
    let reason: BlockedBindReason | null =
      target && mountTargetCoversPodmanInit(target)
        ? { kind: "podman_init_target" }
        : getBlockedBindReason(bind, cfg.homeDir);
    if (!reason) {
      reason = getReservedTargetReason(bind);
    }
    if (!reason) {
      const source = normalizeSandboxHostPath(parseBindSourcePath(bind));
      for (const sourcePath of [source, resolveSandboxHostPathViaExistingAncestor(source)]) {
        reason = getOutsideAllowedRootsReason(sourcePath, allowedRoots);
        if (reason) {
          break;
        }
      }
    }
    if (reason) {
      yield {
        bind,
        kind: reason.kind,
        reason: REASON_BY_KIND[reason.kind] ?? "bind_blocked",
        message: formatBindRefusal(bind, reason),
      };
    }
  }
}

// Engines resolve bind sources again on every start, so restarting a retained container
// repeats the bind check that creating it ran.
export function validateSandboxBindsBeforeRestart(
  containerName: string,
  cfg: SandboxSecurityConfig,
): void {
  for (const refusal of iterateSandboxBindRefusals(cfg)) {
    throw new SandboxSecurityError(
      refusal.reason,
      `Sandbox container "${containerName}" was not restarted. ${refusal.message} ` +
        "If a link now sits at that bind source path, put the original directory back at that path and retry.",
      refusal.kind,
    );
  }
}

export function validateNetworkMode(network: string | undefined, backend?: string): void {
  // JARVIS additions: no container-namespace join escape hatch at all,
  // and "privileged"/"ns:*" modes (former Python layer) stay blocked.
  const normalized = network?.trim().toLowerCase();
  if (normalized === "privileged" || normalized?.startsWith("ns:")) {
    throw new SandboxSecurityError(
      "network_mode_blocked",
      `Sandbox security: network mode "${network}" is blocked. ` +
        'Use "bridge" or "none" instead.',
    );
  }
  const blockedReason = getBlockedNetworkModeReason({ network, backend });
  if (blockedReason === "host") {
    throw new SandboxSecurityError(
      "network_mode_blocked",
      `Sandbox security: network mode "${network}" is blocked. ` +
        'Network "host" mode bypasses container network isolation. ' +
        'Use "bridge" or "none" instead.',
    );
  }

  if (blockedReason === "podman_host_loopback") {
    throw new SandboxSecurityError(
      "network_mode_blocked",
      formatPodmanNetworkBlockedMessage(network),
    );
  }

  if (blockedReason === "container_namespace_join") {
    throw new SandboxSecurityError(
      "network_mode_blocked",
      `Sandbox security: network mode "${network}" is blocked. ` +
        'Network "container:*" joins another container namespace and bypasses sandbox network isolation. ' +
        "Use a custom bridge network instead.",
    );
  }
}

function validateSeccompProfile(profile: string | undefined): void {
  if (profile && BLOCKED_SECCOMP_PROFILES.has(profile.trim().toLowerCase())) {
    throw new SandboxSecurityError(
      "seccomp_profile_unconfined",
      `Sandbox security: seccomp profile "${profile}" is blocked. ` +
        "Disabling seccomp removes syscall filtering and weakens sandbox isolation. " +
        "Use a custom seccomp profile file or omit this setting.",
    );
  }
}

function validateApparmorProfile(profile: string | undefined): void {
  if (profile && BLOCKED_APPARMOR_PROFILES.has(profile.trim().toLowerCase())) {
    throw new SandboxSecurityError(
      "apparmor_profile_unconfined",
      `Sandbox security: apparmor profile "${profile}" is blocked. ` +
        "Disabling AppArmor removes mandatory access controls and weakens sandbox isolation. " +
        "Use a named AppArmor profile or omit this setting.",
    );
  }
}

export function validateSandboxSecurity(cfg: SandboxSecurityConfig): void {
  for (const key of Object.keys(cfg)) {
    if (/^dangerous/i.test(key)) {
      throw new SandboxSecurityError(
        "dangerous_option_forbidden",
        `Sandbox security: option "${key}" is not supported; there is no escape hatch.`,
      );
    }
  }
  if (cfg.privileged) {
    throw new SandboxSecurityError(
      "privileged_forbidden",
      "Sandbox security: privileged containers are not allowed.",
    );
  }
  const dangerousCaps = (cfg.capAdd ?? [])
    .map((cap) => cap.trim().toUpperCase())
    .filter((cap) => DANGEROUS_CAPABILITIES.has(cap));
  if (dangerousCaps.length > 0) {
    throw new SandboxSecurityError(
      "dangerous_capability",
      `Sandbox security: dangerous capabilities are not allowed: ${dangerousCaps.join(",")}`,
    );
  }
  if (cfg.devices?.length) {
    throw new SandboxSecurityError(
      "device_passthrough_forbidden",
      "Sandbox security: device passthrough is not allowed.",
    );
  }
  for (const refusal of iterateSandboxBindRefusals(cfg)) {
    throw new SandboxSecurityError(refusal.reason, refusal.message, refusal.kind);
  }
  validateNetworkMode(cfg.network, cfg.backend);
  validateSeccompProfile(cfg.seccompProfile);
  validateApparmorProfile(cfg.apparmorProfile);
}
