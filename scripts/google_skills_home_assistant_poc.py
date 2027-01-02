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

homeassistant 2026.12.4 (home-assistant/core, Apache-2.0
verbatim wheel licenses/LICENSE.md "Apache License
Version 2.0, January 2004", METADATA License-Expression
Apache-2.0, wheel sha256 6ae7df2b... hash-pinned closure
in packaging/ci-skills-home-poc-requirements.txt;
documentation CC BY-NC-SA and the Nabu Casa cloud
subscription never taken): official package installed
whole into an isolated Python 3.14.2 venv (uv, hash
pinned in tools-verify) and run offline (core
HomeAssistant object, state machine set/get, event bus
listen/fire, service registry register/call, 1600
component manifests in the wheel, oversize state
fail-closed). Division: shipped automation_value
judged_home_automation/home_automation_may_run stays
sole home-automation admission authority -- queue
class-2 pinned preset only, no second home console, no
real device/account wiring, real home NOT_VERIFIED,
src zero homeassistant import.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

GOOGLE_SKILLS_PIN = "6b178b3d204f26def0ba36df99090e288b3ed469"
HA_VERSION = "2026.12.4"
HA_WHEEL_SHA256 = (
    "6ae7df2b2a90bae19524e4b20333c69bc7823c8c89f63f9a9c76f37e4eaff586")

HA_FIXTURE = r"""
import asyncio
import json
import sys
import tempfile
from pathlib import Path

import homeassistant
from homeassistant.const import __version__
from homeassistant.core import HomeAssistant, InvalidStateError

assert __version__ == "2026.12.4", __version__
components = Path(homeassistant.__file__).parent / "components"
manifests = sorted(components.rglob("manifest.json"))
assert len(manifests) == 1600, len(manifests)
domains = {json.loads(p.read_text(encoding="utf-8"))["domain"]
           for p in manifests}
assert {"light", "automation", "mqtt"} <= domains


async def main():
    with tempfile.TemporaryDirectory() as config_dir:
        hass = HomeAssistant(config_dir)
        hass.states.async_set(
            "light.kitchen", "on", {"brightness": 200})
        state = hass.states.async_get("light.kitchen")
        assert state is not None and state.state == "on"
        assert state.attributes["brightness"] == 200
        assert hass.states.async_entity_ids("light") == [
            "light.kitchen"]
        seen = []
        hass.bus.async_listen(
            "jarvis_poc_event",
            lambda event: seen.append(event.data["n"]))
        hass.bus.async_fire("jarvis_poc_event", {"n": 7})
        await hass.bus.async_block_till_done()
        assert seen == [7], seen
        calls = []

        async def turn_on(call):
            calls.append(call.data["entity_id"])

        hass.services.async_register("light", "turn_on", turn_on)
        assert hass.services.async_has_service("light", "turn_on")
        await hass.services.async_call(
            "light", "turn_on",
            {"entity_id": "light.kitchen"}, blocking=True)
        assert calls == ["light.kitchen"], calls
        try:
            hass.states.async_set("light.kitchen", "x" * 256)
        except InvalidStateError:
            pass
        else:
            raise AssertionError("oversize state not fail-closed")
        print(
            "HA_POC version=%s manifests=%d domains=%d "
            "state=%s event=%d service=%s bad=oversize-state"
            % (__version__, len(manifests), len(domains),
               state.state, seen[0], calls[0]))


asyncio.run(main())
"""


def _run(cmd, **kwargs):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, check=True, **kwargs)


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
        check=True, capture_output=True, text=True).stdout.strip()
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


def home_assistant_half(tmp: Path) -> None:
    uv = shutil.which("uv")
    assert uv, "uv (hash-pinned in tools-verify) not on PATH"
    venv = tmp / "ha-venv"
    env = dict(os.environ)
    env["UV_PYTHON_INSTALL_DIR"] = str(tmp / "uv-python")
    env["UV_CACHE_DIR"] = str(tmp / "uv-cache")
    _run([uv, "venv", "--python", "3.14.2", str(venv)], env=env)
    python = venv / "bin" / "python"
    req = ROOT / "packaging" / "ci-skills-home-poc-requirements.txt"
    assert HA_WHEEL_SHA256 in req.read_text(encoding="utf-8")
    _run([uv, "pip", "install", "--python", str(python),
          "--require-hashes", "-r", str(req)], env=env)
    fixture = tmp / "ha_fixture.py"
    fixture.write_text(HA_FIXTURE, encoding="utf-8")
    _run([str(python), str(fixture)], env=env)


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)
        google_skills_half(tmp)
        home_assistant_half(tmp)
    print("GOOGLE_SKILLS_HOME_ASSISTANT_POC ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
