"""Mechanically merge the five F-line upstream compliance records.

Reads each upstream port package under ``src/integrations/<house>/``
(hermes, openclaw, openmausbot, paperclip, rakazo) and concatenates
its THIRD_PARTY_NOTICES.md, SBOM-<house>.json, LICENSE.txt and
NOTICE.txt (when present) verbatim into the root-level master list
``docs/compliance/FIVE-UPSTREAM-COMPLIANCE.md``, with a source path
and md5 header per embedded file so drift is detectable.

This is a mechanical merge only: no wording is edited, summarised or
dropped. The generated installer inventories beside it
(THIRD-PARTY-NOTICES.txt, sbom-cyclonedx.json) are NOT touched.
OpenMausBot ``enterprise/`` was never checked out or read and does
not appear here.

Usage: python3 scripts/build_five_upstream_compliance.py [--check]
``--check`` exits non-zero when the committed file is stale.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "compliance" / "FIVE-UPSTREAM-COMPLIANCE.md"

# (package dir, display name) -- the five F-line upstream houses.
HOUSES = [
    ("hermes", "Hermes Agent (NousResearch/hermes-agent)"),
    ("openclaw", "OpenClaw"),
    ("openmausbot", "OpenMausBot (milind-soni/OpenMausBot)"),
    ("paperclip", "Paperclip"),
    ("rakazo", "Rakazo"),
]


def _embed(path: Path, fence: str) -> str:
    raw = path.read_bytes()
    digest = hashlib.md5(raw, usedforsecurity=False).hexdigest()
    rel = path.relative_to(ROOT).as_posix()
    text = raw.decode("utf-8")
    if not text.endswith("\n"):
        text += "\n"
    return (
        f"#### `{rel}` (md5 `{digest}`, {len(raw)} bytes, verbatim)\n\n"
        f"````{fence}\n{text}````\n"
    )


def build() -> str:
    parts = [
        "# JARVIS 五家上游合规总清单（F 线移植）\n",
        "本文件由 `scripts/build_five_upstream_compliance.py` 机械合并"
        "生成：五家上游移植包（hermes / openclaw / openmausbot / "
        "paperclip / rakazo，位于 `src/integrations/<house>/`）各自的 "
        "THIRD_PARTY_NOTICES.md、SBOM-<house>.json、LICENSE.txt 与 "
        "NOTICE.txt（如有）原文逐字嵌入，每份附源路径与 md5，"
        "不改写、不摘要、不删减。源文件变更后重跑脚本同步；"
        "`--check` 可验漂移。\n",
        "同目录的 THIRD-PARTY-NOTICES.txt 与 sbom-cyclonedx.json 是"
        "安装包生成清单（Python 依赖与运行时组件），与本清单互补，"
        "本脚本不触碰它们。OpenMausBot 的 `enterprise/` 目录从未"
        "检出或读取，不在本清单内。\n",
        "## 索引\n",
    ]
    for house, display in HOUSES:
        parts.append(f"- {display} — `src/integrations/{house}/`\n")
    for house, display in HOUSES:
        pkg = ROOT / "src" / "integrations" / house
        parts.append(f"\n## {display}\n")
        parts.append(f"移植包：`src/integrations/{house}/`\n")
        candidates = [
            (pkg / "THIRD_PARTY_NOTICES.md", "markdown"),
            (pkg / f"SBOM-{house}.json", "json"),
            (pkg / "LICENSE.txt", "text"),
            (pkg / "NOTICE.txt", "text"),
        ]
        for path, fence in candidates:
            if path.is_file():
                parts.append("\n" + _embed(path, fence))
            elif path.name in ("THIRD_PARTY_NOTICES.md", f"SBOM-{house}.json"):
                raise SystemExit(f"missing required compliance file: {path}")
    return "".join(parts)


def main() -> int:
    content = build()
    if "--check" in sys.argv[1:]:
        current = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        if current != content:
            print(f"STALE: {OUT} does not match the five source packages")
            return 1
        print(f"OK: {OUT} is in sync with the five source packages")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(content, encoding="utf-8")
    print(f"wrote {OUT} ({len(content.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
