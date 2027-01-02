"""Batch 38 whole-official POC: open-code-review + pansalegrand.

open-code-review v1.15.7 at pinned commit
1781368811e4f3f99ba2af81f01c6e144da7007b
(alibaba/open-code-review, Apache-2.0 verbatim LICENSE
"Apache License, Version 2.0, January 2004" read at
the pin; package.json name
@alibaba-group/open-code-review license Apache-2.0):
official set fetched whole at the pin (1530 files,
658 Go files, 409 Go test files), both official
skills frontmatter checked, and the official Node
launcher/version tests run for real -- no LLM
provider configured, no review run, no diff sent
anywhere, no comment posted. Division: shipped
agent_value judged_code_review_run stays sole
code-review admission authority and the approval
gate stays sole outbound authority -- repo-supplied
rules never trusted, auto-posting never taken;
queue class-2 pinned preset only, src zero import.

pansalegrand (PansaLegrand/open-source-skydive)
0.7.3-dev.14 at pinned commit
13652944c9f6f952f48d8b3a8271e5cabafc69a3 (Apache-2.0
verbatim LICENSE "Apache License, Version 2.0,
January 2004" plus NOTICE "Copyright 2026 Open
Source Skydive contributors" read at the pin):
official set fetched whole at the pin (462 files,
220 Rust files, 3 crates), package.json
name/version/license checked, and the official
Node gate/align benchmark tests run for real
(17 pass) -- no desktop action executed, no
screen/mic/account touched, unsigned developer
preview never distributed. Division: shipped
approval gate stays sole execution authority and
screen_value/interrupt judgement stays sole
frame/interrupt authority -- unapproved routine
action execution never taken; queue class-2 pinned
preset only, src zero import.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

OCR_PIN = "1781368811e4f3f99ba2af81f01c6e144da7007b"
PAN_PIN = "13652944c9f6f952f48d8b3a8271e5cabafc69a3"
SKILLS = ("open-code-review", "open-code-review-delegate")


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


def _files(repo: Path) -> list:
    return [p for p in repo.rglob("*")
            if p.is_file() and ".git" not in p.parts]


def ocr_half(tmp: Path) -> None:
    repo = _fetch(
        tmp, "open-code-review",
        "https://github.com/alibaba/open-code-review.git",
        OCR_PIN)
    licence = (repo / "LICENSE").read_text(encoding="utf-8")
    assert "Apache License" in licence
    assert "Version 2.0, January 2004" in licence
    pkg = json.loads((repo / "package.json").read_text(
        encoding="utf-8"))
    assert pkg["name"] == "@alibaba-group/open-code-review", pkg
    assert pkg["license"] == "Apache-2.0", pkg
    files = _files(repo)
    go = sorted(repo.rglob("*.go"))
    go_tests = [p for p in go if p.name.endswith("_test.go")]
    assert len(files) == 1530, len(files)
    assert len(go) == 658, len(go)
    assert len(go_tests) == 409, len(go_tests)
    for name in SKILLS:
        text = (repo / "skills" / name / "SKILL.md").read_text(
            encoding="utf-8")
        front = text.split("---", 2)[1]
        assert f"name: {name}" in front, name
        assert "license: Apache-2.0" in front, name
    out = subprocess.run(
        ["node", "--test", "bin/ocr.test.js",
         "scripts/version.test.js"],
        cwd=repo, check=True, capture_output=True,
        text=True, timeout=180).stdout
    assert "pass 2" in out, out
    assert "fail 0" in out, out
    print(f"OPEN_CODE_REVIEW_POC pin={OCR_PIN[:12]} "
          f"files={len(files)} go={len(go)} "
          f"go_tests={len(go_tests)} skills={len(SKILLS)} "
          f"node_tests=pass2")


def pan_half(tmp: Path) -> None:
    repo = _fetch(
        tmp, "open-source-skydive",
        "https://github.com/PansaLegrand/open-source-skydive.git",
        PAN_PIN)
    licence = (repo / "LICENSE").read_text(encoding="utf-8")
    assert "Apache License" in licence
    assert "Version 2.0, January 2004" in licence
    notice = (repo / "NOTICE").read_text(encoding="utf-8")
    assert "Copyright 2026 Open Source Skydive" in notice
    pkg = json.loads((repo / "package.json").read_text(
        encoding="utf-8"))
    assert pkg["name"] == "open-source-skydive", pkg
    assert pkg["version"] == "0.7.3-dev.14", pkg
    assert pkg["license"] == "Apache-2.0", pkg
    files = _files(repo)
    rs = sorted(repo.rglob("*.rs"))
    crates = sorted(p.name for p in (repo / "crates").iterdir()
                    if p.is_dir())
    assert len(files) == 462, len(files)
    assert len(rs) == 220, len(rs)
    assert crates == ["computer-use", "controller",
                      "realtime-session"], crates
    out = subprocess.run(
        ["node", "--test", "benchmarks/core/gate.test.mjs",
         "benchmarks/align.test.mjs"],
        cwd=repo, check=True, capture_output=True,
        text=True, timeout=180).stdout
    assert "pass 17" in out, out
    assert "fail 0" in out, out
    print(f"PANSALEGRAND_POC pin={PAN_PIN[:12]} "
          f"files={len(files)} rs={len(rs)} "
          f"crates={len(crates)} node_tests=pass17")


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        ocr_half(tmp)
        pan_half(tmp)
    print("BATCH38_POC_OK")


if __name__ == "__main__":
    main()
