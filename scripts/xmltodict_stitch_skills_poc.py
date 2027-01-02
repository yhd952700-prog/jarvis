"""Batch 41 whole-official POC: xmltodict + stitch-skills.

xmltodict 1.1.1 (martinblech/xmltodict, MIT verbatim
wheel licenses/LICENSE "Copyright (C) 2012 Martin
Blech and individual contributors." + "Permission is
hereby granted, free of charge"; py3 wheel sha256
pinned below): official package installed
hash-verified into a temp target and run whole
(parse with attributes/repeated elements, unparse
round-trip, force_list, malformed XML rejected).
Division: shipped xml_parse (hardened lxml) stays
sole shipped XML parsing authority -- xmltodict is a
queue class-2 pinned preset only, not bundled, no
second XML authority, src zero import.

stitch-skills at pinned commit
5f0a59a4b58fd4e1eac60b95447bfb8005412902
(google-labs-code/stitch-skills, Apache-2.0 verbatim
LICENSE "Apache License" + "Version 2.0, January
2004" read at the pin; plugins stitch-design/
stitch-build/stitch-utilities 1.0.0): official set
fetched whole at the pin (111 files, 16 skills with
frontmatter name, 3 plugin manifests, marketplace
manifest). Hosted Stitch MCP service and API key
never taken (paid/account item, Hughes approval).
Division: shipped Jarvis skill catalogue stays sole
shipped skill authority and the approval gate stays
sole outbound/execution authority -- queue class-2
pinned preset only, no bulk skill import, no MCP
call, src zero import.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

XMLTODICT_WHEEL = (
    "xmltodict-1.1.1-py3-none-any.whl",
    "6bf5d7f787c3faa3d6925421162bc403bc8bc8294a915cbf"
    "710b23f3b7beed96",
    ("Copyright (C) 2012 Martin Blech",
     "Permission is hereby granted, free of charge"),
)
STITCH_PIN = "5f0a59a4b58fd4e1eac60b95447bfb8005412902"
PLUGINS = ("stitch-design", "stitch-build",
           "stitch-utilities")

FIXTURE = r"""
import xmltodict

doc = xmltodict.parse(
    '<root id="7"><item>a</item><item>b</item>'
    '<name>jarvis</name></root>')
assert doc["root"]["@id"] == "7", doc
assert doc["root"]["item"] == ["a", "b"], doc
assert doc["root"]["name"] == "jarvis", doc
forced = xmltodict.parse(
    "<root><item>only</item></root>",
    force_list=("item",))
assert forced["root"]["item"] == ["only"], forced
xml = xmltodict.unparse(doc)
again = xmltodict.parse(xml)
assert again == doc, (xml, again)
try:
    xmltodict.parse("<root><unclosed></root>")
except Exception:
    pass
else:
    raise AssertionError("malformed XML accepted")
print("XMLTODICT_POC version=1.1.1 parse=ok "
      "attr=@id items=2 unparse=roundtrip "
      "force_list=ok malformed=rejected")
"""


def xmltodict_half(tmp: Path) -> None:
    filename, sha256, licence_marks = XMLTODICT_WHEEL
    with urllib.request.urlopen(
            "https://pypi.org/pypi/xmltodict/1.1.1/json",
            timeout=60) as resp:
        meta = json.load(resp)
    urls = [u for u in meta["urls"]
            if u["filename"] == filename]
    assert len(urls) == 1, urls
    assert urls[0]["digests"]["sha256"] == sha256
    wheel = tmp / filename
    urllib.request.urlretrieve(urls[0]["url"], wheel)
    h = hashlib.sha256()
    with open(wheel, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    digest = h.hexdigest()
    assert digest == sha256, digest
    with zipfile.ZipFile(wheel) as zf:
        licence_names = [n for n in zf.namelist()
                         if n.endswith("licenses/LICENSE")]
        assert len(licence_names) == 1, licence_names
        licence = zf.read(licence_names[0]).decode("utf-8")
    for mark in licence_marks:
        assert mark in licence, mark
    target = tmp / "pylib"
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q",
         "--target", str(target), str(wheel)],
        check=True, timeout=900)
    fixture = tmp / "fixture.py"
    fixture.write_text(FIXTURE, encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=str(target))
    out = subprocess.run(
        [sys.executable, str(fixture)], env=env,
        check=True, capture_output=True, text=True,
        timeout=180).stdout
    assert "XMLTODICT_POC version=1.1.1" in out, out
    print(out.strip(), flush=True)


def stitch_half(tmp: Path) -> None:
    repo = tmp / "stitch-skills"
    repo.mkdir()
    for cmd in (["git", "init", "-q", str(repo)],
                ["git", "-C", str(repo), "remote", "add",
                 "origin",
                 "https://github.com/google-labs-code/"
                 "stitch-skills.git"],
                ["git", "-C", str(repo), "fetch", "-q",
                 "--depth", "1", "origin", STITCH_PIN],
                ["git", "-C", str(repo), "checkout", "-q",
                 "FETCH_HEAD"]):
        subprocess.run(cmd, check=True, timeout=900)
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
        timeout=60).stdout.strip()
    assert head == STITCH_PIN, head
    licence = (repo / "LICENSE").read_text(encoding="utf-8")
    assert "Apache License" in licence
    assert "Version 2.0, January 2004" in licence
    files = [p for p in repo.rglob("*")
             if p.is_file() and ".git" not in p.parts]
    assert len(files) == 111, len(files)
    skills = sorted(repo.glob("plugins/*/skills/*/SKILL.md"))
    assert len(skills) == 16, len(skills)
    for path in skills:
        text = path.read_text(encoding="utf-8")
        front = text.split("---", 2)[1]
        assert "name:" in front, path
        assert "description:" in front, path
    for name in PLUGINS:
        plugin = json.loads(
            (repo / "plugins" / name / "plugin.json")
            .read_text(encoding="utf-8"))
        assert plugin["name"] == name, plugin
        assert plugin["version"] == "1.0.0", plugin
        assert plugin["license"] == "Apache-2.0", plugin
    market = json.loads(
        (repo / ".agents" / "plugins" / "marketplace.json")
        .read_text(encoding="utf-8"))
    assert market["name"] == "stitch-skills", market
    assert [p["name"] for p in market["plugins"]] == \
        list(PLUGINS), market
    print(f"STITCH_SKILLS_POC pin={STITCH_PIN[:12]} "
          f"files={len(files)} skills={len(skills)} "
          f"plugins={len(PLUGINS)} version=1.0.0")


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        xmltodict_half(tmp)
        stitch_half(tmp)
    print("BATCH41_POC_OK xmltodict+stitch-skills",
          flush=True)


if __name__ == "__main__":
    main()
