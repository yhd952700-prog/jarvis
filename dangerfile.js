// Danger JS (MIT, danger@14.2.2) companion rules -- configuration
// only, the engine is upstream Danger. Mirrors scripts/merge_gate.py
// deps rule for PRs: a manifest change without its lock + license
// registry + NOTICE + SBOM companions fails the PR check. The
// merge gate remains the machine mouth for push/CAS paths Danger
// cannot see; both read the same companion list by convention.
const { danger, fail } = require("danger");

const MANIFEST_BASENAMES = new Set([
  "pyproject.toml", "requirements.txt", "package.json", "go.mod",
  "Cargo.toml", "pom.xml", "composer.json", "build.gradle.kts",
  "build.gradle", "Package.swift", "Dockerfile",
]);
const REGISTRY_COMPANIONS = [
  "NOTICE.md",
  "docs/compliance/sbom-cyclonedx.json",
  "compliance/LICENSE-INVENTORY.json",
];
const LOCK_FOR = {
  "package.json": "package-lock.json",
  "go.mod": "go.sum",
  "Cargo.toml": "Cargo.lock",
  "composer.json": "composer.lock",
};

const changed = [
  ...danger.git.created_files,
  ...danger.git.modified_files,
];
const changedSet = new Set(changed);
const manifests = changed.filter((p) => {
  const base = p.split("/").pop();
  return MANIFEST_BASENAMES.has(base) ||
    base.endsWith(".csproj") || base.endsWith(".gemspec") ||
    /^(docker-)?compose[^/]*\.ya?ml$/.test(base) ||
    (p.startsWith("packaging/") && base.endsWith("requirements.txt"));
});

if (manifests.length > 0) {
  const required = new Set(REGISTRY_COMPANIONS);
  if (manifests.some((p) => p === "pyproject.toml" ||
      p === "requirements.txt")) {
    required.add("uv.lock");
    required.add("requirements.txt");
  }
  for (const p of manifests) {
    const lock = LOCK_FOR[p.split("/").pop()];
    if (lock) {
      const dir = p.includes("/") ? p.slice(0, p.lastIndexOf("/")) : "";
      required.add(dir ? `${dir}/${lock}` : lock);
    }
  }
  const missing = [...required].filter((c) => !changedSet.has(c));
  if (missing.length > 0) {
    fail(
      "配套缺失: manifest changed (" + manifests.join(", ") +
      ") without same-PR companions: " + missing.join(", ") +
      " (lock + license registry + NOTICE + SBOM, 缺一不许合)"
    );
  }
}
