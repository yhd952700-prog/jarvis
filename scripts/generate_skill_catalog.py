#!/usr/bin/env python3
"""Regenerate frontend skill catalog from skills/*/SKILL.md frontmatter.

Sole authority: skills/ source files. The generated
frontend/src/workbench/skill-catalog.ts is a derived offline listing;
never hand-edit it. Run after adding/removing skills:

  python3 scripts/generate_skill_catalog.py          # rewrite catalog
  python3 scripts/generate_skill_catalog.py --check  # fail if stale
"""
import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "frontend/src/workbench/skill-catalog.ts"
HEADER = (
    "// Generated catalog of bundled skills/ SKILL.md: name, category, "
    "short description, Chinese name, Chinese one-liner.\n"
    "// Regenerate: python3 scripts/generate_skill_catalog.py (guard: --check).\n"
    "export const SKILL_CATALOG: [string,string,string,string,string][] = "
)
ZH_MAP = ROOT / "scripts/skill-catalog-zh.json"


def _unquote(value: str) -> str:
    value = value.strip()
    if value.startswith('"'):
        try:
            return str(json.loads(value))
        except json.JSONDecodeError:
            return value.strip('"')
    return value.strip("'")


def _frontmatter(text: str) -> dict:
    match = re.match(r"---\n(.*?)\n---", text, re.S)
    fields = {}
    if match:
        for line in match.group(1).splitlines():
            item = re.match(r"(name|category|description):\s*(.*)", line)
            if item and item.group(1) not in fields:
                fields[item.group(1)] = _unquote(item.group(2))
    return fields


def _fallback_description(text: str) -> str:
    body = re.sub(r"^---\n.*?\n---", "", text, count=1, flags=re.S)
    for para in body.split("\n\n"):
        para = " ".join(para.split())
        if para and not para.startswith("#"):
            return para
    return ""


def build_catalog(root: pathlib.Path = ROOT) -> list:
    zh = json.loads((root / "scripts/skill-catalog-zh.json").read_text(
        encoding="utf-8"))
    entries = []
    for skill_md in sorted((root / "skills").glob("*/SKILL.md")):
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        fields = _frontmatter(text)
        description = " ".join(fields.get("description", "").split())
        if description in ("", ">-", ">", "|-", "|"):
            description = _fallback_description(text)
        name = skill_md.parent.name
        if name not in zh:
            raise SystemExit(
                f"missing Chinese copy for skill {name!r}: add it to "
                "scripts/skill-catalog-zh.json (zh name + one-liner)")
        entries.append([
            name,
            fields.get("category") or "general",
            description[:100],
            zh[name][0],
            zh[name][1],
        ])
    return entries


def render(entries: list) -> str:
    return HEADER + json.dumps(entries, ensure_ascii=False) + ";\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if the catalog is stale")
    args = parser.parse_args()
    rendered = render(build_catalog())
    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        if current != rendered:
            print("skill catalog stale; run: "
                  "python3 scripts/generate_skill_catalog.py",
                  file=sys.stderr)
            return 1
        print(f"skill catalog in sync ({len(build_catalog())} skills)")
        return 0
    OUT.write_text(rendered, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(build_catalog())} skills)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
