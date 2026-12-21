// Ported from OpenClaw src/agents/sandbox/host-paths.ts @66c4daa, MIT License.
// JARVIS change: only the boundary-path import is inlined above.
import { posix } from "node:path";
import fs from "node:fs";
import path from "node:path";

// Inlined equivalent of OpenClaw src/infra/boundary-path.ts
// resolvePathViaExistingAncestorSync (@openclaw/fs-safe/advanced):
// realpath the deepest existing ancestor, then re-append the
// not-yet-existing suffix, so a symlink inside an allowed root
// cannot smuggle a blocked target past the bind check.
function resolvePathViaExistingAncestorSync(targetPath: string, depth = 0): string {
  // Dangling symlink (e.g. Windows link -> /etc, target missing):
  // existsSync is false, so the ancestor walk would keep the link
  // name inside an allowed root and smuggle the blocked target.
  // Resolve the link target explicitly, fail-closed on loops.
  if (depth < 8) {
    try {
      const st = fs.lstatSync(targetPath);
      if (st.isSymbolicLink()) {
        const target = fs.readlinkSync(targetPath);
        const absolute = path.isAbsolute(target)
          ? target
          : path.join(path.dirname(targetPath), target);
        return resolvePathViaExistingAncestorSync(absolute, depth + 1);
      }
    } catch { /* not present: fall through to ancestor walk */ }
  }
  let existing = targetPath;
  const suffix: string[] = [];
  while (existing !== path.parse(existing).root && !fs.existsSync(existing)) {
    const parent = path.dirname(existing);
    if (parent === existing) break;
    suffix.unshift(path.basename(existing));
    existing = parent;
  }
  let resolved: string;
  try {
    resolved = fs.realpathSync(existing);
  } catch {
    resolved = existing;
  }
  for (const part of suffix) {
    resolved = path.join(resolved, part);
  }
  return resolved;
}

function stripWindowsNamespacePrefix(input: string): string {
  if (input.startsWith("\\\\?\\")) {
    const withoutPrefix = input.slice(4);
    if (withoutPrefix.toUpperCase().startsWith("UNC\\")) {
      return `\\\\${withoutPrefix.slice(4)}`;
    }
    return withoutPrefix;
  }
  if (input.startsWith("//?/")) {
    const withoutPrefix = input.slice(4);
    if (withoutPrefix.toUpperCase().startsWith("UNC/")) {
      return `//${withoutPrefix.slice(4)}`;
    }
    return withoutPrefix;
  }
  return input;
}

function isWindowsDriveAbsolutePath(raw: string): boolean {
  return /^[A-Za-z]:[\\/]/.test(stripWindowsNamespacePrefix(raw));
}

export function isSandboxHostPathAbsolute(raw: string): boolean {
  const input = stripWindowsNamespacePrefix(raw);
  return input.startsWith("/") || isWindowsDriveAbsolutePath(input);
}

export function normalizeSandboxHostPath(raw: string): string {
  const input = stripWindowsNamespacePrefix(raw);
  if (!input) {
    return "/";
  }
  const windows =
    process.platform === "win32" ||
    isWindowsDriveAbsolutePath(input) ||
    raw.startsWith("\\\\") ||
    raw.startsWith("//?/");
  let normalizedInput = windows ? input.replaceAll("\\", "/") : input;
  if (isWindowsDriveAbsolutePath(normalizedInput)) {
    normalizedInput = normalizedInput.charAt(0).toUpperCase() + normalizedInput.slice(1);
  }
  const normalized = posix.normalize(normalizedInput);
  const withoutTrailingSlash = normalized.replace(/\/+$/, "") || "/";
  if (/^[A-Z]:$/.test(withoutTrailingSlash)) {
    return `${withoutTrailingSlash}/`;
  }
  return withoutTrailingSlash;
}

export function getSandboxHostPathPolicyKey(raw: string): string {
  const normalized = normalizeSandboxHostPath(raw);
  if (isWindowsDriveAbsolutePath(normalized)) {
    return normalized.toLowerCase();
  }
  return normalized;
}

export function resolveSandboxHostPathViaExistingAncestor(sourcePath: string): string {
  if (!isSandboxHostPathAbsolute(sourcePath)) {
    return sourcePath;
  }
  if (isWindowsDriveAbsolutePath(sourcePath) && process.platform !== "win32") {
    return normalizeSandboxHostPath(sourcePath);
  }
  return normalizeSandboxHostPath(resolvePathViaExistingAncestorSync(sourcePath));
}
