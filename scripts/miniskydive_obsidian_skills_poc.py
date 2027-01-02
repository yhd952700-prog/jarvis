"""Batch 37 whole-official POC: miniskydive + obsidian-skills.

miniskydive at pinned commit
d1420dc022ccee2074d8f845a791c861fd5753da
(MiG-NJU/MiniSkydive, Apache-2.0 verbatim LICENSE
"Apache License, Version 2.0, January 2004" read at
the pin; pyproject skydive-agent 0.2.1): official set
fetched whole at the pin (306 files, 36 src modules,
53 test files), every src module AST-compiled, and
the official action parser run for real (wait units,
click/drag coordinates, streaming line parser) --
parse only, no desktop action ever executed, no
screen/mic/account touched. Division: shipped
screen_value frame-change gating stays sole
frame-send judgement authority and the approval gate
stays sole execution authority -- MiniSkydive fast
mode unapproved line execution never taken; queue
class-2 pinned preset only, src zero import.

obsidian-skills at pinned commit
43d0e1faa2c671b07264cfd5e2406d6f5745eba5
(obsidianmd/obsidian-skills, MIT verbatim LICENSE
"Copyright (c) 2026 Steph Ango (@kepano)" read at
the pin; plugin obsidian 1.2.4): official set
fetched whole at the pin (30 files, 7 skills with
frontmatter name matching directory, plugin.json
name/version/license, marketplace manifests).
Proprietary Obsidian app and paid Sync/Publish
headless paths never taken. Division: shipped
note_value judged_vault_file_write stays sole vault
write admission authority and the Jarvis skill
catalogue stays sole shipped skill authority --
queue class-2 pinned preset only, no bulk skill
import, no vault touched, src zero import.
"""
from __future__ import annotations

import ast
import json
import subprocess
import sys
import tempfile
from pathlib import Path

MINISKYDIVE_PIN = "d1420dc022ccee2074d8f845a791c861fd5753da"
OBSIDIAN_PIN = "43d0e1faa2c671b07264cfd5e2406d6f5745eba5"
SKILLS = ("defuddle", "json-canvas", "knap",
          "obsidian-bases", "obsidian-cli",
          "obsidian-headless", "obsidian-markdown")


def _fetch(tmp: Path, name: str, url: str, pin: str) -> Path:
    repo = tmp / name
    repo.mkdir()
    for cmd in (["git", "init", "-q", str(repo)],
                ["git", "-C", str(repo), "remote", "add",
                 "origin", url],
                ["git", "-C", str(repo), "fetch", "-q",
                 "--depth", "1", "origin", pin],
                ["git", "-C", str(repo), "checkout", "-q",
                 "FETCH_HEAD"]):
        subprocess.run(cmd, check=True, timeout=900)
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60).stdout.strip()
    assert head == pin, head
    return repo


def miniskydive_half(tmp: Path) -> None:
    repo = _fetch(tmp, "MiniSkydive",
                  "https://github.com/MiG-NJU/MiniSkydive.git",
                  MINISKYDIVE_PIN)
    licence = (repo / "LICENSE").read_text(encoding="utf-8")
    assert "Apache License" in licence
    assert "Version 2.0, January 2004" in licence
    pyproject = (repo / "pyproject.toml").read_text(
        encoding="utf-8")
    assert 'name = "skydive-agent"' in pyproject
    assert 'version = "0.2.1"' in pyproject
    files = [p for p in repo.rglob("*")
             if p.is_file() and ".git" not in p.parts]
    src_py = sorted((repo / "src").rglob("*.py"))
    tests = sorted((repo / "tests").glob("test_*.py"))
    assert len(files) == 306, len(files)
    assert len(src_py) == 36, len(src_py)
    assert len(tests) == 53, len(tests)
    for path in src_py:
        ast.parse(path.read_text(encoding="utf-8"),
                  filename=str(path))
    probe = (
        "from skydive_agent.actions.parser import "
        "LineActionParser, parse_action_line\n"
        "assert parse_action_line('wait 1.5s').args == "
        "{'ms': 1500}\n"
        "assert parse_action_line('wait soon') is None\n"
        "c = parse_action_line('click 100,200 right')\n"
        "assert c.verb == 'click' and c.args == "
        "{'x': 100, 'y': 200, 'button': 'right'}\n"
        "d = parse_action_line('drag 10,20 30,40')\n"
        "assert d.args == {'x1': 10, 'y1': 20, "
        "'x2': 30, 'y2': 40}\n"
        "p = LineActionParser()\n"
        "out = p.feed('click 1 2\\nwait 500ms\\n')\n"
        "verbs = [a.verb for a in out]\n"
        "assert verbs == ['click', 'wait'], verbs\n"
        "print('parser=ok verbs=' + ','.join(verbs))\n")
    env = {"PYTHONPATH": str(repo / "src"),
           "PATH": "/usr/bin:/bin:/usr/local/bin"}
    out = subprocess.run(
        [sys.executable, "-c", probe], check=True,
        capture_output=True, text=True, env=env, timeout=120).stdout
    assert "parser=ok" in out, out
    print(f"MINISKYDIVE_POC pin={MINISKYDIVE_PIN[:12]} "
          f"files={len(files)} src={len(src_py)} "
          f"tests={len(tests)} {out.strip()}")


def obsidian_half(tmp: Path) -> None:
    repo = _fetch(
        tmp, "obsidian-skills",
        "https://github.com/obsidianmd/obsidian-skills.git",
        OBSIDIAN_PIN)
    licence = (repo / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in licence
    assert "Copyright (c) 2026 Steph Ango (@kepano)" in licence
    files = [p for p in repo.rglob("*")
             if p.is_file() and ".git" not in p.parts]
    assert len(files) == 30, len(files)
    plugin = json.loads(
        (repo / "plugins" / "obsidian" / "plugin.json")
        .read_text(encoding="utf-8"))
    assert plugin["name"] == "obsidian", plugin
    assert plugin["version"] == "1.2.4", plugin
    assert plugin["license"] == "MIT", plugin
    for name in SKILLS:
        text = (repo / "plugins" / "obsidian" / "skills"
                / name / "SKILL.md").read_text(encoding="utf-8")
        front = text.split("---", 2)[1]
        assert f"name: {name}" in front, name
        assert "description:" in front, name
    for rel in (".agents/plugins/marketplace.json",
                ".claude-plugin/marketplace.json",
                ".cursor-plugin/marketplace.json"):
        json.loads((repo / rel).read_text(encoding="utf-8"))
    print(f"OBSIDIAN_SKILLS_POC pin={OBSIDIAN_PIN[:12]} "
          f"files={len(files)} skills={len(SKILLS)} "
          f"plugin=1.2.4")


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        miniskydive_half(tmp)
        obsidian_half(tmp)
    print("BATCH37_POC_OK")


if __name__ == "__main__":
    main()
