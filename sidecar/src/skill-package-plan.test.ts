// Skill-package install-plan core tests. Name/limit/clash semantics
// follow upstream OpenMausBot electron/skill-folder-plan.mjs
// (Apache-2.0 @a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11) with the
// JARVIS whole-package refusal, suffix whitelist and limits carried
// from the deleted Python judgement, plus the Space guard seam.
import assert from "node:assert/strict";
import { test } from "node:test";

import {
  classifyUpload,
  dispatchSkillPackage,
  MAX_ENTRIES,
  MAX_FILE_BYTES,
  MAX_TOTAL_BYTES,
  normalizeRelpath,
  planPackageEntries,
  planSingleFile,
  SkillPackageError,
} from "./skill-package-plan.ts";

function reason(fn: () => unknown): string {
  try {
    fn();
  } catch (error) {
    assert.ok(error instanceof SkillPackageError);
    return (error as SkillPackageError).reason;
  }
  throw new Error("expected SkillPackageError");
}

test("zip plan normalizes entries and returns limits", () => {
  const plan = planPackageEntries("zip", [
    { raw: "my-skill/", kind: "dir", size: 0 },
    { raw: "my-skill\\SKILL.md", kind: "file", size: 120 },
    { raw: "my-skill/scripts/run.py", kind: "file", size: 40 },
  ]);
  assert.deepEqual(
    plan.entries.map((entry) => entry.rel),
    ["my-skill/SKILL.md", "my-skill/scripts/run.py"],
  );
  assert.equal(plan.limits.max_entries, MAX_ENTRIES);
  assert.equal(plan.limits.max_file_bytes, MAX_FILE_BYTES);
  assert.equal(plan.limits.max_total_bytes, MAX_TOTAL_BYTES);
});

test("path traversal, absolute, drive and dot segments refuse whole", () => {
  for (const raw of ["../evil.md", "a/../../evil.md", "/abs.md", "C:/evil.md", "a/./b.md", "a//b.md", ""]) {
    assert.ok(reason(() => normalizeRelpath(raw)));
  }
  assert.equal(reason(() => normalizeRelpath("../evil.md")), "dot_segment");
  assert.equal(reason(() => normalizeRelpath("/abs.md")), "absolute_path");
  assert.equal(reason(() => normalizeRelpath("C:/evil.md")), "drive_path");
});

test("upstream unsafe names: refused chars, device names, byte cap", () => {
  assert.equal(reason(() => normalizeRelpath("a<b.md")), "unsafe_name");
  assert.equal(reason(() => normalizeRelpath('a"b.md')), "unsafe_name");
  assert.equal(reason(() => normalizeRelpath("con.md")), "windows_reserved");
  assert.equal(reason(() => normalizeRelpath("COM0.txt")), "windows_reserved");
  assert.equal(reason(() => normalizeRelpath("lpt¹.md")), "windows_reserved");
  assert.equal(reason(() => normalizeRelpath("name. /x.md")), "trailing_dot_space");
  assert.equal(
    reason(() => normalizeRelpath(`${"技".repeat(86)}.md`)),
    "name_too_long",
  );
});

test("depth and path length caps judge before segments", () => {
  const deep = `${"a/".repeat(10)}b.md`;
  assert.equal(reason(() => normalizeRelpath(deep)), "too_deep");
  assert.equal(
    reason(() => normalizeRelpath(`${"a".repeat(238)}.md`)),
    "path_too_long",
  );
});

test("suffix whitelist and blocklist refuse executables", () => {
  assert.equal(
    reason(() =>
      planPackageEntries("zip", [{ raw: "evil.exe", kind: "file", size: 1 }])
    ),
    "blocked_suffix",
  );
  assert.equal(
    reason(() =>
      planPackageEntries("zip", [{ raw: "data.bin", kind: "file", size: 1 }])
    ),
    "suffix_not_allowed",
  );
  assert.equal(
    reason(() =>
      planPackageEntries("zip", [{ raw: "LICENSE", kind: "file", size: 1 }])
    ),
    "suffix_not_allowed",
  );
});

test("link and encrypted zip entries refuse the whole package", () => {
  assert.equal(
    reason(() =>
      planPackageEntries("zip", [{ raw: "link.md", kind: "link", size: 0 }])
    ),
    "link_entry",
  );
  assert.equal(
    reason(() =>
      planPackageEntries("zip", [
        { raw: "secret.md", kind: "encrypted", size: 1 },
      ])
    ),
    "encrypted_entry",
  );
});

test("duplicate and file/folder clashes refuse (upstream plan)", () => {
  assert.equal(
    reason(() =>
      planPackageEntries("zip", [
        { raw: "SKILL.md", kind: "file", size: 1 },
        { raw: "skill.md", kind: "file", size: 1 },
      ])
    ),
    "duplicate_entry",
  );
  assert.equal(
    reason(() =>
      planPackageEntries("directory", [
        { raw: "scripts.md", kind: "file", size: 1 },
        { raw: "scripts.md/run.py", kind: "file", size: 1 },
      ])
    ),
    "duplicate_entry",
  );
  // Same folder prefix with identical spelling is fine.
  const plan = planPackageEntries("directory", [
    { raw: "docs/a.md", kind: "file", size: 1 },
    { raw: "docs/b.md", kind: "file", size: 1 },
  ]);
  assert.equal(plan.entries.length, 2);
});

test("entry, per-file and total limits refuse", () => {
  const many = Array.from({ length: MAX_ENTRIES + 1 }, (_, i) => ({
    raw: `f${i}.md`,
    kind: "file",
    size: 1,
  }));
  assert.equal(
    reason(() => planPackageEntries("zip", many)),
    "too_many_entries",
  );
  assert.equal(
    reason(() =>
      planPackageEntries("zip", [
        { raw: "big.md", kind: "file", size: MAX_FILE_BYTES + 1 },
      ])
    ),
    "file_too_large",
  );
  const chunk = MAX_FILE_BYTES - 1024 * 1024;
  assert.equal(
    reason(() =>
      planPackageEntries("directory", [
        { raw: "a.md", kind: "file", size: chunk },
        { raw: "b.md", kind: "file", size: chunk },
        { raw: "c.md", kind: "file", size: chunk },
        { raw: "d.md", kind: "file", size: chunk },
        { raw: "e.md", kind: "file", size: chunk },
      ])
    ),
    "total_too_large",
  );
  assert.equal(
    reason(() => planPackageEntries("export", many)),
    "too_many_entries",
  );
});

test("single file and upload classification judge", () => {
  assert.deepEqual(planSingleFile("my-skill/SKILL.md", 10).main, "SKILL.md");
  assert.equal(planSingleFile("my-skill/SKILL.md", 10).hint, "my-skill");
  assert.equal(planSingleFile("pack.json", 10).format, "jarvis-json");
  assert.equal(
    reason(() => planSingleFile("pack.zip", 10)),
    "single_suffix",
  );
  assert.equal(
    reason(() => planSingleFile("SKILL.md", MAX_FILE_BYTES + 1)),
    "file_too_large",
  );
  assert.equal(classifyUpload("pack.ZIP", "upload").kind, "zip");
  assert.equal(classifyUpload("SKILL.md", "upload").kind, "single");
  assert.equal(
    reason(() => classifyUpload("pack.tar", "upload")),
    "unsupported_type",
  );
  assert.equal(
    reason(() => classifyUpload("pack", "path")),
    "unsupported_type",
  );
});

test("dispatch space guard: mismatch and missing refuse", () => {
  const ok = dispatchSkillPackage({
    space_id: "global_legacy",
    method: "package_limits",
    params: {},
  });
  assert.ok(ok.limits);
  assert.equal(
    reason(() =>
      dispatchSkillPackage({
        space_id: "global_legacy",
        method: "package_limits",
        params: { space_id: "other-space" },
      })
    ),
    "space_mismatch",
  );
  assert.equal(
    reason(() =>
      dispatchSkillPackage({ method: "package_limits", params: {} })
    ),
    "space_missing",
  );
  assert.equal(
    reason(() =>
      dispatchSkillPackage({
        space_id: "global_legacy",
        method: "nope",
        params: {},
      })
    ),
    "unknown_method",
  );
});
