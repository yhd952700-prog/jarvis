"""Batch 34 whole-official POC: google/skills + home-assistant.

google/skills at pinned commit
6b178b3d204f26def0ba36df99090e288b3ed469 (google/skills,
Apache-2.0 verbatim LICENSE "Apache License Version 2.0,
January 2004" read at the pin; no NOTICE file in repo as
read): official set fetched whole at the pin and run
through its own index contract (index.json 243 entries,
245 SKILL.md across cloud/ads/developers/analytics/
identity/platform-devices, frontmatter name == directory
for every skill, every indexed file present, 9 plugin
manifests parse). Division: shipped skill_frontmatter
stays sole SKILL.md frontmatter authority and the Jarvis
skill library stays sole shipped skill authority --
queue class-2 pinned preset only, no bulk import of the
cloud/ads account surface (connect-apps stays credential
authority), src zero google/skills import.

homeassistant 2026.12.4 (home-assistant/core, Apache-2.0)
BLOCKED, not installed: its exact-pinned closure carries
orjson==3.13.0, Critical CVE-2026-120506 /
GHSA-x24x-6cph-g679 with no fixed release (tools-verify
run 53302275160 grype --fail-on critical red, batch 34
step skipped). Following the Langflow precedent the hash
lock was withdrawn and the HA half does not run; the
grype gate was not lowered and no scan exclusion added.
Division unchanged: shipped automation_value stays sole
home-automation admission authority, status entry only,
real home NOT_VERIFIED, src zero homeassistant import.
Re-run whole only after upstream orjson fix / HA drops it.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

GOOGLE_SKILLS_PIN = "6b178b3d204f26def0ba36df99090e288b3ed469"

def _run(cmd, **kwargs):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, check=True, timeout=900, **kwargs)


def google_skills_half(tmp: Path) -> None:
    repo = tmp / "google-skills"
    repo.mkdir()
    _run(["git", "init", "-q", str(repo)])
    _run(["git", "-C", str(repo), "remote", "add", "origin",
          "https://github.com/google/skills.git"])
    _run(["git", "-C", str(repo), "fetch", "-q", "--depth", "1",
          "origin", GOOGLE_SKILLS_PIN])
    _run(["git", "-C", str(repo), "checkout", "-q", "FETCH_HEAD"])
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60).stdout.strip()
    assert head == GOOGLE_SKILLS_PIN, head
    licence = (repo / "LICENSE").read_text(encoding="utf-8")
    assert "Apache License" in licence
    assert "Version 2.0, January 2004" in licence
    assert not (repo / "NOTICE").exists()
    index = json.loads(
        (repo / "index.json").read_text(encoding="utf-8"))["skills"]
    skill_files = sorted((repo / "skills").rglob("SKILL.md"))
    categories = Counter(
        f.relative_to(repo / "skills").parts[0] for f in skill_files)
    assert len(index) == 243, len(index)
    assert len(skill_files) == 245, len(skill_files)
    assert categories == Counter({
        "cloud": 219, "ads": 17, "developers": 4,
        "analytics": 2, "identity": 2, "platform-devices": 1}), categories
    names = set()
    for skill_file in skill_files:
        text = skill_file.read_text(encoding="utf-8")
        match = re.match(r"---\n(.*?)\n---\n", text, re.S)
        assert match, skill_file
        name = re.search(r"^name:\s*(\S+)", match.group(1), re.M)
        assert name and name.group(1) == skill_file.parent.name, (
            skill_file)
        assert re.search(r"^description:", match.group(1), re.M), (
            skill_file)
        names.add(name.group(1))
    assert len(names) == 245
    index_names = {entry["name"] for entry in index}
    assert index_names < names
    assert len(names - index_names) == 2
    for entry in index:
        rel = entry["entrypoint"].split("/main/", 1)[1]
        base = repo / Path(rel).parent
        for filename in entry["files"]:
            assert (base / filename).exists(), base / filename
    manifests = sorted((repo / "plugins").rglob("plugin.json"))
    assert len(manifests) == 9, len(manifests)
    plugin_names = {
        json.loads(p.read_text(encoding="utf-8"))["name"]
        for p in manifests}
    assert plugin_names == {
        "google-cloud-developer", "google-health-developer",
        "google-home-developer"}, plugin_names
    print(
        "GOOGLE_SKILLS_POC pin=%s index=%d skills=%d "
        "categories=%s plugins=%d unindexed=2"
        % (GOOGLE_SKILLS_PIN[:12], len(index), len(skill_files),
           ",".join("%s:%d" % kv for kv in sorted(categories.items())),
           len(manifests)))


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)
        google_skills_half(tmp)
        print("HA_POC blocked orjson==3.13.0 Critical CVE-2026-120506 no fix; hash lock withdrawn, not installed")
    print("GOOGLE_SKILLS_HOME_ASSISTANT_POC ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
