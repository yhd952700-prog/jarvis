// Skill-package install-plan judgement core: which entries of an
// incoming skill package may be written inside the skill folder,
// judged over an entry skeleton (raw name, kind, declared size) the
// Python layer supplies. This core writes nothing and reads no
// archive; Python owns zip/directory reading, filesystem link
// checks, extraction and streaming byte counters, and enforces the
// limits this plan returns while it writes.
//
// Upstream provenance: ported from OpenMausBot (Apache-2.0,
// Copyright 2026 Milind Soni and OpenMausBot contributors, commit
// a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11)
// electron/skill-folder-plan.mjs (SKILL_FOLDER_LIMITS,
// unsafeFileNameProblem: control/Windows-refused characters,
// trailing dot or space, Windows device names incl. com0/lpt0 and
// superscript digits, 255-byte segment cap; skillFilePathProblem:
// per-segment problems plus depth cap; planSkillFolder: entry
// limits, per-file/total byte limits, case-insensitive duplicate
// and file/folder clash detection). Directory-level licence: the
// repository root LICENSE is Apache-2.0, LICENSING.md states
// everything outside enterprise/ is Apache-2.0 (the enterprise/
// carve-out was never read or used), root package.json declares
// "license": "Apache-2.0", and the root NOTICE covers the tree.
// No ee/AGPL/BSL/SSPL code exists in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/gateway/skill_install.py):
// - Reject-the-whole-package, never skip-and-continue: upstream
//   planSkillFolder skips unsafe entries and imports the rest;
//   JARVIS install refuses the entire package and names the entry
//   (a half-installed skill is never acceptable). The upstream
//   skip reasons become refusal reasons here.
// - JARVIS limits win over upstream folder limits: 2000 entries,
//   8 MiB per file, 32 MiB total, depth 10, path 240 code points
//   (upstream: 200 files, 2 MiB, 16 MiB, depth 8). The suffix
//   whitelist/blocklist is JARVIS-only and moved here verbatim.
// - Upstream-stricter name rules adopted: Windows-refused
//   characters <>:"|?* in any segment, the 255-byte segment cap,
//   the device-name superset (com0/lpt0, superscript digits), and
//   duplicate/clash refusal (the deleted Python silently overwrote
//   duplicate zip entries; a file entry colliding with a folder
//   prefix only failed mid-extraction).
// - Hidden/generated segment skipping is NOT adopted: upstream
//   skips dotfiles and generated dirs; JARVIS zip installs judge
//   every entry (the suffix whitelist already refuses extensionless
//   dotfiles) and the directory walk's hidden-entry shape stays in
//   Python filesystem extraction, not in this judgement.
// - Declared sizes are judged up front (zip header file_size,
//   directory stat size); Python still counts actual streamed
//   bytes against the limits returned here, so a lying header is
//   caught during extraction. Counting is enforcement, not a
//   second judgement: the limit values live only in this file.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts) and a payload
//   claiming a Space must claim the envelope Space. Skill-install
//   callers are principal-scoped and carry no real space_id, so an
//   explicitly unbound call travels under the global_legacy bucket
//   (skill-draft precedent); the bucket grants nothing.
// - When this core is unavailable the Python adapter fails closed
//   and refuses the install: never a fabricated plan, never a
//   Python fallback judgement.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const MAX_ENTRIES = 2000;
export const MAX_FILE_BYTES = 8 * 1024 * 1024;
export const MAX_TOTAL_BYTES = 32 * 1024 * 1024;
export const MAX_PATH_CHARS = 240;
export const MAX_DEPTH = 10;
export const GLOBAL_SPACE = "global_legacy";

const ALLOWED_SUFFIX = new Set([
  ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg",
  ".csv", ".tsv", ".xml", ".html", ".htm", ".css", ".sql",
  ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".ps1",
  ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico", ".pdf",
]);

const BLOCKED_SUFFIX = new Set([
  ".exe", ".dll", ".sys", ".com", ".scr", ".msi", ".msp", ".cpl",
  ".bat", ".cmd", ".lnk", ".vbs", ".vbe", ".wsf", ".wsh", ".hta",
  ".jar", ".class", ".pif", ".reg", ".ps2", ".ps2xml", ".msc",
]);

const CONTROL_RE = /[\x00-\x1f\x7f]/;
const DRIVE_RE = /^[A-Za-z]:/;
// Upstream unsafeCharacter: control chars plus the characters a
// filesystem or Windows refuses in a name.
const UNSAFE_CHAR_RE = /[\x00-\x1f\x7f<>:"|?*\\]/;
// Upstream WINDOWS_DEVICE, verbatim form.
const WINDOWS_DEVICE_RE =
  /^(?:con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³])(?:\..*)?$/i;

export class SkillPackageError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "SkillPackageError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new SkillPackageError(reason, message);
}

export interface PackageLimits {
  max_entries: number;
  max_file_bytes: number;
  max_total_bytes: number;
}

export function packageLimits(): PackageLimits {
  return {
    max_entries: MAX_ENTRIES,
    max_file_bytes: MAX_FILE_BYTES,
    max_total_bytes: MAX_TOTAL_BYTES,
  };
}

/** Python os.path.splitext suffix semantics for one path. */
function suffixOf(path: string): string {
  const base = path.slice(path.lastIndexOf("/") + 1);
  const dot = base.lastIndexOf(".");
  if (dot <= 0) return "";
  return base.slice(dot).toLowerCase();
}

export function normalizeRelpath(raw: unknown): string {
  if (typeof raw !== "string" || !raw.trim()) {
    fail("empty_name", "压缩包里有空文件名条目，拒绝安装。");
  }
  const name = raw as string;
  if (CONTROL_RE.test(name)) {
    fail("control_char", `条目「${name}」的文件名包含控制字符，拒绝安装。`);
  }
  let path = name.replace(/\\/g, "/");
  if (path.startsWith("/")) {
    fail("absolute_path", `条目「${name}」是绝对路径，拒绝安装。`);
  }
  if (DRIVE_RE.test(path)) {
    fail("drive_path", `条目「${name}」带盘符，拒绝安装。`);
  }
  if (path.endsWith("/")) path = path.replace(/\/+$/, "");
  if (!path) {
    fail("empty_name", `条目「${name}」规范化后为空，拒绝安装。`);
  }
  const parts = path.split("/");
  if (parts.length > MAX_DEPTH) {
    fail("too_deep", `条目「${name}」目录层级超过 ${MAX_DEPTH} 层，拒绝安装。`);
  }
  if ([...path].length > MAX_PATH_CHARS) {
    fail(
      "path_too_long",
      `条目「${name}」路径超过 ${MAX_PATH_CHARS} 字符，拒绝安装。`,
    );
  }
  for (const part of parts) {
    if (part === "" || part === "." || part === "..") {
      fail("dot_segment", `条目「${name}」包含 . / .. / 空路径段，拒绝安装。`);
    }
    if (UNSAFE_CHAR_RE.test(part)) {
      fail(
        "unsafe_name",
        `条目「${name}」的文件名包含文件系统不允许的字符，拒绝安装。`,
      );
    }
    if (Buffer.byteLength(part, "utf8") > 255) {
      fail("name_too_long", `条目「${name}」的文件名段超过 255 字节，拒绝安装。`);
    }
    if (/[. ]$/.test(part)) {
      fail("trailing_dot_space", `条目「${name}」的文件名以空格或点结尾，拒绝安装。`);
    }
    if (WINDOWS_DEVICE_RE.test(part.trim())) {
      fail("windows_reserved", `条目「${name}」使用了 Windows 保留名，拒绝安装。`);
    }
  }
  return parts.join("/");
}

export function checkSuffix(relpath: string): void {
  const suffix = suffixOf(relpath);
  if (BLOCKED_SUFFIX.has(suffix)) {
    fail(
      "blocked_suffix",
      `条目「${relpath}」是 ${suffix} 可执行文件，技能包不允许携带，拒绝安装。`,
    );
  }
  if (!ALLOWED_SUFFIX.has(suffix)) {
    const allowed = [...ALLOWED_SUFFIX].sort().join("、");
    fail(
      "suffix_not_allowed",
      `条目「${relpath}」的类型「${suffix || "无扩展名"}」不在允许清单内` +
        `（允许：${allowed}），拒绝安装。`,
    );
  }
}

export interface EntrySkeleton {
  raw?: unknown;
  kind?: unknown;
  size?: unknown;
}

export interface PlannedEntry {
  raw: string;
  rel: string;
}

function entrySize(entry: EntrySkeleton): number {
  const size = entry.size;
  if (size === undefined || size === null) return 0;
  if (typeof size !== "number" || !Number.isFinite(size) || size < 0) {
    fail("invalid_params", "entry size must be a non-negative number");
  }
  return size;
}

export function planPackageEntries(
  source: unknown,
  entries: unknown,
): { entries: PlannedEntry[]; limits: PackageLimits } {
  if (source !== "zip" && source !== "directory" && source !== "export") {
    fail("invalid_params", `unknown package source: ${String(source)}`);
  }
  if (!Array.isArray(entries)) {
    fail("invalid_params", "entries must be an array");
  }
  const list = entries as EntrySkeleton[];
  if (source === "zip" && list.length > MAX_ENTRIES) {
    fail(
      "too_many_entries",
      `压缩包有 ${list.length} 个条目，超过上限 ${MAX_ENTRIES}，` +
        "疑似解压炸弹，已中止并清理半成品。",
    );
  }
  if (source === "export") {
    if (list.length > MAX_ENTRIES) {
      fail(
        "too_many_entries",
        `技能包文件数超过 ${MAX_ENTRIES}，拒绝导出。`,
      );
    }
    return {
      entries: list.map((entry) => ({
        raw: String(entry.raw ?? ""),
        rel: String(entry.raw ?? ""),
      })),
      limits: packageLimits(),
    };
  }
  const planned: PlannedEntry[] = [];
  // Upstream planSkillFolder clash tracking: case-insensitive,
  // NFC-comparable prefixes; a file may not collide with another
  // file or with a folder prefix, nor sit under a file prefix.
  const held = new Map<string, { spelling: string; folder: boolean }>();
  const comparable = (path: string): string =>
    path.normalize("NFC").toLowerCase();
  let count = 0;
  let total = 0;
  for (const entry of list) {
    const raw = typeof entry.raw === "string" ? entry.raw : "";
    if (source === "zip") {
      if (entry.kind === "link") {
        fail("link_entry", `条目「${raw}」是符号链接，拒绝整包安装。`);
      }
      if (entry.kind === "encrypted") {
        fail("encrypted_entry", `条目「${raw}」是加密条目，拒绝整包安装。`);
      }
      if (entry.kind === "dir") continue;
    }
    const rel = normalizeRelpath(entry.raw);
    checkSuffix(rel);
    count += 1;
    if (count > MAX_ENTRIES) {
      fail(
        "too_many_entries",
        source === "zip"
          ? `压缩包条目数超过上限 ${MAX_ENTRIES}，已中止并清理半成品。`
          : `目录文件数超过上限 ${MAX_ENTRIES}，已中止并清理半成品。`,
      );
    }
    const parts = rel.split("/");
    for (let index = 0; index < parts.length; index += 1) {
      const prefix = parts.slice(0, index + 1).join("/");
      const holder = held.get(comparable(prefix));
      const isLeaf = index === parts.length - 1;
      if (
        holder !== undefined &&
        (isLeaf || !holder.folder || holder.spelling !== prefix)
      ) {
        fail(
          "duplicate_entry",
          `条目「${raw}」与包内已有条目「${holder.spelling}」重名或冲突，拒绝安装。`,
        );
      }
    }
    parts.forEach((_, index) => {
      const prefix = parts.slice(0, index + 1).join("/");
      held.set(comparable(prefix), {
        spelling: prefix,
        folder: index < parts.length - 1,
      });
    });
    const size = entrySize(entry);
    if (size > MAX_FILE_BYTES) {
      fail(
        "file_too_large",
        source === "zip"
          ? `条目「${raw}」解压后超过单文件上限 ` +
            `${MAX_FILE_BYTES / (1024 * 1024)} MB，已中止并清理半成品。`
          : `文件「${rel}」超过单文件上限 ` +
            `${MAX_FILE_BYTES / (1024 * 1024)} MB，已中止并清理半成品。`,
      );
    }
    total += size;
    if (total > MAX_TOTAL_BYTES) {
      fail(
        "total_too_large",
        source === "zip"
          ? `压缩包解压后总量超过 ${MAX_TOTAL_BYTES / (1024 * 1024)} MB，` +
            "已中止并清理半成品。"
          : `目录总量超过 ${MAX_TOTAL_BYTES / (1024 * 1024)} MB，` +
            "已中止并清理半成品。",
      );
    }
    planned.push({ raw, rel });
  }
  return { entries: planned, limits: packageLimits() };
}

export function planSingleFile(
  filename: unknown,
  size: unknown,
): { main: string; hint: string; format: string; limits: PackageLimits } {
  const name = typeof filename === "string" ? filename : "";
  const suffix = suffixOf(name.replace(/\\/g, "/"));
  if (suffix !== ".md" && suffix !== ".json") {
    fail(
      "single_suffix",
      `单文件安装只接受 .md 或 .json（收到「${name}」）。`,
    );
  }
  const bytes = typeof size === "number" && Number.isFinite(size) ? size : -1;
  if (bytes < 0) fail("invalid_params", "size must be a non-negative number");
  if (bytes > MAX_FILE_BYTES) {
    fail(
      "file_too_large",
      `文件「${name}」超过单文件上限 ${MAX_FILE_BYTES / (1024 * 1024)} MB，拒绝安装。`,
    );
  }
  const normalized = name.replace(/\\/g, "/");
  const slash = normalized.lastIndexOf("/");
  const hint = slash >= 0 ? normalized.slice(0, slash).replace(/^\/+|\/+$/g, "") : "";
  const main = normalizeRelpath(
    slash >= 0 ? normalized.slice(slash + 1) : normalized,
  );
  checkSuffix(main);
  return {
    main,
    hint,
    format: suffix === ".md" ? "agent-skill" : "jarvis-json",
    limits: packageLimits(),
  };
}

export function classifyUpload(
  filename: unknown,
  mode: unknown,
): { kind: string } {
  const name = typeof filename === "string" ? filename : "";
  const suffix = suffixOf(name.replace(/\\/g, "/"));
  if (suffix === ".zip") return { kind: "zip" };
  if (suffix === ".md" || suffix === ".json") return { kind: "single" };
  if (mode === "path") {
    fail(
      "unsupported_type",
      `不支持的文件类型「${suffix || "无扩展名"}」，请选择目录、.zip、.md 或 .json。`,
    );
  }
  fail(
    "unsupported_type",
    `不支持「${name || "未命名文件"}」：技能安装接受 .zip（技能包）、` +
      ".md（Agent Skills）、.json（技能清单）或一个目录。",
  );
}

// ---------------------------------------------------------------------------
// JSON dispatch (Space guard layer)
// ---------------------------------------------------------------------------

export interface SkillPackageRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return; // unbound: envelope bucket carries the call
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchSkillPackage(
  request: SkillPackageRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) {
    fail("space_missing", "space_id is required");
  }
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  switch (request.method) {
    case "package_limits":
      return { limits: packageLimits() };
    case "plan_package_entries": {
      const plan = planPackageEntries(params.source, params.entries);
      return { entries: plan.entries, limits: plan.limits };
    }
    case "plan_single_file": {
      const plan = planSingleFile(params.filename, params.size);
      return { ...plan };
    }
    case "classify_upload":
      return { ...classifyUpload(params.filename, params.mode) };
    default:
      fail(
        "unknown_method",
        `unknown skill package method: ${String(request.method)}`,
      );
  }
}

// One-shot test transport: request JSON on stdin, envelope JSON on
// stdout. The persistent sidecar host imports dispatchSkillPackage
// instead.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SkillPackageRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchSkillPackage(request) }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
