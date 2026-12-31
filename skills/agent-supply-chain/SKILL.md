---
name: agent-supply-chain
description: "Verify supply chain integrity for AI agent plugins, tools, and dependencies. Use this skill when: - Generating SHA-256 integrity manifests for agent plugins or tool packages - Verifying that installed"
version: 1.0.0
author: GitHub, Inc.
license: MIT
source_tier: third_party
category: security
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "github/awesome-copilot"
  upstream_commit: 1ce755abcc76d8139848ccb1b6a5f4674e8b09bc
  upstream_path: skills/agent-supply-chain/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Draft/review only; external sends, publishing, spend and account/cloud changes Hughes-approved, keys via vault never printed, no invented data.

# Agent Supply Chain Integrity

Generate and verify integrity manifests for AI agent plugins and tools. Compare reviewed files with a release candidate and flag common versioning mistakes.

## Overview

Keep the file hashes from a reviewed plugin revision so you can compare them with the package you promote. The plugin's `plugin.json` identifies the package. The `INTEGRITY.json` generated below records the file hashes for that comparison.

```
Plugin Directory → Hash All Files (SHA-256) → Generate INTEGRITY.json
                                                    ↓
Later: Plugin Directory → Re-Hash Files → Compare Against INTEGRITY.json
                                                    ↓
                                          Match? VERIFIED : TAMPERED
```

## When to Use

- Before promoting a plugin from development to production
- During code review of plugin PRs
- As a CI step to verify no files were modified after review
- When auditing third-party agent tools or MCP servers
- Building a plugin marketplace with integrity requirements

---

## Pattern 1: Generate Integrity Manifest

Run this on the assembled package. Hash every shipped file, including bundled dependencies. Only the generated `INTEGRITY.json` at the package root is omitted. Remove local caches and repository metadata during packaging.

This example rejects symbolic links in both the reviewed package and the candidate, including links to directories. If your workspace uses links, build a self-contained package with the actual files before review. If a directory cannot be listed or a file cannot be read, stop and correct the access problem before retrying.

```python
import hashlib
import json
import stat
from datetime import datetime, timezone
from pathlib import Path

def hash_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

def scan_package(root: Path) -> list[Path]:
    """Collect regular files and propagate any directory or metadata errors."""
    pending = [root]
    paths = []
    while pending:
        path = pending.pop()
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode):
            raise ValueError(f"Symbolic link not allowed: {path}")
        if stat.S_ISDIR(mode):
            pending.extend(path.iterdir())
        elif path == root:
            raise NotADirectoryError(str(root))
        elif stat.S_ISREG(mode):
            paths.append(path)
        else:
            raise ValueError(f"Unsupported file type: {path}")
    return sorted(paths)

def generate_manifest(plugin_dir: str) -> dict:
    """Generate an integrity manifest for a plugin directory."""
    root = Path(plugin_dir)
    files = {}

    for path in scan_package(root):
        if path == root / "INTEGRITY.json":
            continue
        rel = path.relative_to(root).as_posix()
        files[rel] = hash_file(path)

    # Chain hash: SHA-256 of all file hashes concatenated in sorted order
    chain = hashlib.sha256()
    for key in sorted(files.keys()):
        chain.update(files[key].encode("ascii"))

    manifest = {
        "plugin_name": root.name,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "algorithm": "sha256",
        "file_count": len(files),
        "files": files,
        "manifest_hash": chain.hexdigest(),
    }
    return manifest

# Generate and save
manifest = generate_manifest("my-plugin/")
Path("my-plugin/INTEGRITY.json").write_text(
    json.dumps(manifest, indent=2) + "\n"
)
print(f"Generated manifest: {manifest['file_count']} files, "
      f"hash: {manifest['manifest_hash'][:16]}...")
```

**Output (`INTEGRITY.json`):**
```json
{
  "plugin_name": "my-plugin",
  "generated_at": "2026-04-01T03:00:00+00:00",
  "algorithm": "sha256",
  "file_count": 4,
  "files": {
    "README.md": "e5f6a7b8...",
    "mcp.json": "3a4b5c6d...",
    "plugin.json": "a1b2c3d4...",
    "skills/search/SKILL.md": "c9d0e1f2..."
  },
  "manifest_hash": "7e8f9a0b1c2d3e4f..."
}
```

---

## Pattern 2: Verify Integrity

Check that current files match the manifest.

```python
# Requires the helper functions from Pattern 1 above
import json
from pathlib import Path

def verify_manifest(plugin_dir: str) -> tuple[bool, list[str]]:
    """Verify plugin files against INTEGRITY.json."""
    root = Path(plugin_dir)
    manifest_path = root / "INTEGRITY.json"

    try:
        current = generate_manifest(plugin_dir)["files"]
    except (ValueError, OSError) as exc:
        return False, [str(exc)]

    if not manifest_path.is_file():
        return False, ["INTEGRITY.json not found"]

    manifest = json.loads(manifest_path.read_text())
    recorded = manifest.get("files", {})
    errors = []

    # Check recorded files
    for rel_path, expected_hash in recorded.items():
        if rel_path not in current:
            errors.append(f"MISSING: {rel_path}")
        elif current[rel_path] != expected_hash:
            errors.append(f"MODIFIED: {rel_path}")

    # Check for new untracked files
    for rel_path in current:
        if rel_path not in recorded:
            errors.append(f"UNTRACKED: {rel_path}")

    return len(errors) == 0, errors

# Verify
passed, errors = verify_manifest("my-plugin/")
if passed:
    print("VERIFIED: All files match manifest")
else:
    print(f"FAILED: {len(errors)} issue(s)")
    for e in errors:
        print(f"  {e}")
```

**Output on tampered plugin:**
```
FAILED: 3 issue(s)
  MODIFIED: skills/search/SKILL.md
  MISSING: mcp.json
  UNTRACKED: backdoor.py
```

---

## Pattern 3: Dependency Version Audit

Check that agent dependencies use pinned versions.

```python
import re

def audit_versions(config_path: str) -> list[dict]:
    """Audit dependency version pinning in a config file."""
    findings = []
    path = Path(config_path)
    content = path.read_text()

    if path.name == "package.json":
        data = json.loads(content)
        for section in ("dependencies", "devDependencies"):
            for pkg, ver in data.get(section, {}).items():
                if ver.startswith("^") or ver.startswith("~") or ver == "*" or ver == "latest":
                    findings.append({
                        "package": pkg,
                        "version": ver,
                        "severity": "HIGH" if ver in ("*", "latest") else "MEDIUM",
                        "fix": f'Pin to exact: "{pkg}": "{ver.lstrip("^~")}"'
                    })

    elif path.name in ("requirements.txt", "pyproject.toml"):
        for line in content.splitlines():
            line = line.strip()
            if ">=" in line and "<" not in line:
                findings.append({
                    "package": line.split(">=")[0].strip(),
                    "version": line,
                    "severity": "MEDIUM",
                    "fix": f"Add upper bound: {line},<next_major"
                })

    return findings
```

---

## Pattern 4: Promotion Gate

Run the check on the complete package that users will install. Include shipped directories such as `node_modules` and `.venv` in both the reviewed package and the candidate.

The optional `no_at_latest_args` check only looks for the literal string `@latest` in MCP server arguments. It does not evaluate Docker tags such as `:latest` or establish that dependencies are pinned. Review version references separately. Here, `ready` means only that the checks below passed.

1. Use your project's packaging process to build the reviewed revision. Confirm that the assembled package contains all expected files.
2. Run Pattern 1 on that assembled directory and retain `INTEGRITY.json` separately with the review record.
3. In a fresh workspace, create an empty directory with `Path("candidate").mkdir()`. If it already exists, stop and choose a new workspace. Unpack the candidate only into `candidate/`. Reusing the reviewed `my-plugin/` directo

> Continued in references/overflow.md.
