ry or a previous extraction can leave files that the new package omitted.
4. Run `scan_package(Path("candidate"))` from Pattern 1. If it succeeds, copy the retained manifest to `candidate/INTEGRITY.json` and run `promotion_check` below. Regenerating the manifest from the candidate would make the comparison miss changes since review.

**Step 1 example for `github/awesome-copilot` only**

Use a disposable checkout of the reviewed revision because the script overwrites plugin source manifests in place. From the repository root, run `node .github/scripts/catalog/materialize-plugins.mjs`. Verify that `plugins/context-engineering/` now contains the agent and all three skills, including `skills/context-map/SKILL.md`.

Agent Plugins packages keep `plugin.json` and the optional `mcp.json` at the package root. The example also checks older plugin layouts. [Agent Plugins specification](https://agent-plugins.org/specification)

```python
def promotion_check(plugin_dir: str) -> dict:
    """Run the example package checks."""
    checks = {}

    # 1. Integrity manifest exists and verifies
    passed, errors = verify_manifest(plugin_dir)
    checks["integrity"] = {
        "passed": passed,
        "errors": errors
    }

    if not passed:
        return {"ready": False, "checks": checks}

    # 2. Required files exist
    root = Path(plugin_dir)
    required = ["README.md"]
    missing = [f for f in required if not (root / f).exists()]

    # Check for the standard manifest or a legacy plugin manifest.
    manifest_paths = [
        "plugin.json",
        ".plugin/plugin.json",
        ".github/plugin/plugin.json",
        ".claude-plugin/plugin.json",
    ]
    if not any((root / path).is_file() for path in manifest_paths):
        missing.append(f"plugin manifest (expected one of {', '.join(manifest_paths)})")

    checks["required_files"] = {
        "passed": len(missing) == 0,
        "missing": missing
    }

    # 3. Check MCP server arguments for @latest, using the legacy filename as a fallback.
    mcp_path = root / "mcp.json"
    if not mcp_path.is_file():
        mcp_path = root / ".mcp.json"
    if mcp_path.is_file():
        config = json.loads(mcp_path.read_text())
        matches = []
        for server in config.get("mcpServers", {}).values():
            if isinstance(server, dict):
                for arg in server.get("args", []):
                    if isinstance(arg, str) and "@latest" in arg:
                        matches.append(arg)
        checks["no_at_latest_args"] = {
            "passed": not matches,
            "matches": matches
        }

    # Overall
    all_passed = all(c["passed"] for c in checks.values())
    return {"ready": all_passed, "checks": checks}

result = promotion_check("candidate/")
if result["ready"]:
    print("Example package checks passed")
else:
    print("Example package checks failed:")
    for name, check in result["checks"].items():
        if not check["passed"]:
            print(f"  FAILED: {name}")
```

---

## CI Integration

Prepare two sibling directories under the runner's temporary directory before this step.

- `review-tools/` holds `verify_plugin.py` from a trusted, reviewed revision. Use the imports and function definitions from Patterns 1 and 2, omit the example calls, and append the entry point below. Keep the workflow and verifier independent of the candidate.
- Unpack each build into a new, empty `candidate/` directory. Follow Pattern 4, steps 3 and 4, to stage the candidate and the retained `INTEGRITY.json`. Keep checkout metadata and build tools outside this directory.

```python
if __name__ == "__main__":
    import sys

    passed, errors = verify_manifest(sys.argv[1])
    if not passed:
        raise SystemExit("\n".join(errors))
    print("Plugin integrity verified")
```

Run Python in isolated mode from the trusted tools directory. The explicit candidate path keeps the comparison scoped to the assembled package.

```yaml
- name: Verify plugin integrity
  working-directory: ${{ runner.temp }}/review-tools
  run: python3 -I -B verify_plugin.py ../candidate
```

---

## Best Practices

| Practice | Rationale |
|----------|-----------|
| **Generate manifest after code review** | Ensures reviewed code matches production code |
| **Include manifest in the PR** | Reviewers can verify what was hashed |
| **Verify in CI before deploy** | Catches post-review modifications |
| **Chain hash for tamper evidence** | Single hash represents entire plugin state |
| **Hash the assembled package** | Include the agents and skills added during packaging. Keep local caches and repository metadata out of the package. |
| **Pin all dependency versions** | Unpinned deps = different code on every install |

---

## Related Resources

- [OpenSSF SLSA](https://slsa.dev/) — Supply-chain Levels for Software Artifacts
- [npm Provenance](https://docs.npmjs.com/generating-provenance-statements) — Sigstore-based package provenance
- [Agent Governance Toolkit](https://github.com/microsoft/agent-governance-toolkit) — Includes integrity verification and plugin signing
- [OWASP ASI-09: Supply Chain Integrity](https://owasp.org/www-project-agentic-ai-threats/)
