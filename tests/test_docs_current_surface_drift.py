"""Current-facing docs must not instruct using deleted frontend trees.

Historical/dated audit and changelog documents may mention console/ and
console-src/ as history; the documents a new user actually follows
(README, RUN, QUICKSTART, END-USER-GUIDE, TUTORIAL, FRONTEND-CANON
current sections) must describe the ui2 sole frontend that exists.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]

CURRENT_DOCS = [
    "README.md",
    "TUTORIAL.md",
    "docs/RUN.md",
    "docs/QUICKSTART-RUN.md",
    "docs/END-USER-GUIDE.md",
    "docs/BRAND-CANON.md",
    "docs/mobile-access.md",
]

# Instructions/claims that point at trees or flags deleted 2026-12-24
# (console/, console-src/) or never present in start_jarvis.py (--vite).
FORBIDDEN = [
    "console-src",
    "apps\\console",
    "apps/console",  # 已删除树：禁止现行文档引用（verify_no_os_console 同行标记）
    "--vite",
    "cd console",
    "补齐 `console`",
    "已构建的 `console/`",
    "还没有 `console/`",
    "5173",
]


def _tracked_files() -> set[str]:
    try:
        out = subprocess.check_output(
            ["git", "ls-files", "-z"], cwd=ROOT, timeout=60
        ).decode()
        files = {p for p in out.split("\0") if p}
        if files:
            return files
    except Exception:
        pass
    return {
        str(p.relative_to(ROOT))
        for p in ROOT.rglob("*")
        if p.is_file() and ".git" not in p.parts
    }


def test_current_docs_do_not_instruct_deleted_frontend() -> None:
    offenders = []
    for rel in CURRENT_DOCS:
        for line in (ROOT / rel).read_text(encoding="utf-8").splitlines():
            # A line that explicitly records the deletion is history, not
            # an instruction to use the deleted tree.
            if "删除" in line or "退役" in line:
                continue
            for needle in FORBIDDEN:
                if needle in line:
                    offenders.append(f"{rel}: {needle}")
    assert not offenders, "deleted-frontend instructions remain: " + "; ".join(offenders)


def test_current_docs_relative_links_resolve() -> None:
    tracked = _tracked_files()
    broken = []
    for rel in CURRENT_DOCS + ["docs/README.md"]:
        text = (ROOT / rel).read_text(encoding="utf-8")
        for url in re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", text):
            url = url.strip("<>")
            if url.startswith(("http", "mailto:", "#", "data:", "file:")):
                continue
            path = unquote(url.split("#")[0])
            if not path:
                continue
            target = Path(rel).parent.joinpath(path)
            # normalise ../ without touching the filesystem
            parts: list[str] = []
            for part in target.parts:
                if part == "..":
                    if parts:
                        parts.pop()
                elif part != ".":
                    parts.append(part)
            norm = "/".join(parts)
            if norm not in tracked and not any(
                f.startswith(norm + "/") for f in tracked
            ):
                broken.append(f"{rel} -> {url}")
    assert not broken, "broken relative links: " + "; ".join(broken)


def test_readme_version_matches_pyproject() -> None:
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.M)
    assert match, "pyproject version not found"
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"`{match.group(1)}`" in readme, (
        f"README does not state current version {match.group(1)}"
    )
