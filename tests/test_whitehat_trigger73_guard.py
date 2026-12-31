"""Whitehat trigger-73 slice A guard (2026-12-25).

Locks the three trigger-met integrations (DevSkim, ApplicationInspector,
SpotBugs) so they cannot silently drift:

1. The workflow stays a non-blocking baseline: continue-on-error on
   every job, least-privilege permissions (contents:read only, no
   write scopes at all), no pull_request_target trigger, every action
   SHA-pinned (zizmor unpinned-uses baseline must not grow).
2. Tool versions stay pinned (DevSkim 1.0.103, ApplicationInspector
   1.10.5, SpotBugs 4.10.5 with sha256 check) and scans stay scoped to
   this repository's own sdk/ and skills/ trees.
3. SpotBugs (LGPL-2.1) stays external-only: it must never become a
   Maven dependency in sdk/java pom.xml, never be vendored in tree.
4. All three tools are registered in oss-registry.yaml with
   shipped=false; the LGPL entry carries an acknowledged reason.
5. The trigger surfaces the integration rests on still exist
   (sdk/csharp, sdk/java, sdk/kotlin, skills/).
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "whitehat-trigger73.yml"

SHA_PIN = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")


def _load(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), f"{path} must parse to a mapping"
    return data


def test_workflow_non_blocking_least_privilege_sha_pinned():
    wf = _load(WORKFLOW)
    triggers = wf.get("on", wf.get(True))
    assert isinstance(triggers, dict)
    assert "pull_request_target" not in triggers
    assert wf.get("permissions") == {"contents": "read"}
    jobs = wf.get("jobs") or {}
    assert set(jobs) == {"devskim", "applicationinspector", "spotbugs"}
    for name, job in jobs.items():
        assert job.get("continue-on-error") is True, name
        assert "permissions" not in job, f"{name} widens permissions"
        for step in job.get("steps") or []:
            uses = step.get("uses")
            if uses:
                assert SHA_PIN.match(uses), f"{name}: unpinned {uses}"


def test_tool_versions_pinned_and_scan_scope_own_tree():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "Microsoft.CST.DevSkim.CLI --version 1.0.103" in text
    assert "Microsoft.CST.ApplicationInspector.CLI --version 1.10.5" in text
    assert "spotbugs/releases/download/4.10.5/spotbugs-4.10.5.tgz" in text
    assert "sha256sum -c" in text
    assert "--source-code sdk" in text
    assert "analyze -s skills" in text
    assert "analyze -s sdk" in text
    # Own-tree only: no external target may ever appear in scan scope.
    assert "http" not in text.replace(
        "https://github.com/spotbugs/spotbugs/releases/download/", ""
    ).replace(
        # Pinned Maven toolchain download (workflow cluster59).
        "https://archive.apache.org/dist/maven/maven-3/3.9.11/"
        "binaries/apache-maven-3.9.11-bin.tar.gz", "")


def test_spotbugs_lgpl_stays_external_never_a_dependency():
    pom = (ROOT / "sdk" / "java" / "jarvis-sdk" / "pom.xml").read_text(
        encoding="utf-8")
    assert "spotbugs" not in pom.lower()
    assert not list(ROOT.glob("**/spotbugs*.jar"))


def test_registry_entries_shipped_false_lgpl_acknowledged():
    reg = _load(ROOT / "oss-registry.yaml")
    entries = (reg.get("components") or []) + (
        reg.get("non_python_components") or [])
    by_name = {c.get("name"): c for c in entries}
    for name, version in (("devskim", "1.0.103"),
                          ("applicationinspector", "1.10.5"),
                          ("spotbugs", "4.10.5")):
        entry = by_name.get(name)
        assert entry, f"oss-registry missing {name}"
        assert str(entry.get("version")) == version, entry
        assert entry.get("shipped") is False, entry
    assert by_name["devskim"]["license"] == "MIT"
    assert by_name["applicationinspector"]["license"] == "MIT"
    assert by_name["spotbugs"]["license"] == "LGPL-2.1"
    assert (by_name["spotbugs"].get("acknowledged") or "").strip()


def test_trigger_surfaces_still_exist():
    assert (ROOT / "sdk" / "csharp" / "jarvis-sdk"
            / "JarvisSdk.csproj").exists()
    assert (ROOT / "sdk" / "java" / "jarvis-sdk" / "pom.xml").exists()
    assert (ROOT / "sdk" / "kotlin" / "jarvis-sdk"
            / "build.gradle.kts").exists()
    assert (ROOT / "skills").is_dir()
