#!/usr/bin/env python3
"""Five-pages host-switch readiness check (Hughes 2026-12-30 batch10).

Comparison prep only: the 定版 workbench is untouched and the host
page switch waits for Hughes's nod. This reports, from real source,
which of the five island mounts the host (ui2-clean/index.html)
actually calls today versus exported-but-uncalled in entry.ts.
Batch11: exported in source is not shipped -- a mount also has to
be present in the host bundle and the secondary-islands chunk, or
the host has nothing to call. Today only apps is in both bundles;
the other four exist only in entry.ts source, so the nod switch
must rebuild the islands bundle before wiring host calls.
--check always reports honestly; --require-all exits non-zero until
every mount is host-called, so nobody can claim the switch landed
before it did. No counts are pinned; call sites are read live.
"""
import argparse
import json
import sys
from pathlib import Path

PAGES = (
    ("apps", "连接应用", "mountAppsIsland"),
    ("skills", "技能", "mountSkillRunIsland"),
    ("tools", "工具", "mountToolsRunIsland"),
    ("channels", "聊天渠道", "mountChannelsIsland"),
    ("memory", "记忆·知识", "mountMemoryIsland"),
)


def scan(root):
    root = Path(root)
    host = (root / "ui2-clean/index.html").read_text(encoding="utf-8")
    entry = (root / "frontend/src/workbench/entry.ts").read_text(
        encoding="utf-8")
    secondary_path = root / "ui2-clean/assets/secondary-islands.js"
    secondary = (secondary_path.read_text(encoding="utf-8")
                 if secondary_path.exists() else "")
    return [{
        "page": page,
        "title": title,
        "mount": mount,
        "exported": mount in entry,
        "in_host_bundle": mount in host,
        "in_secondary_bundle": mount in secondary,
        "host_called": ("." + mount + "(") in host,
    } for page, title, mount in PAGES]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="report host call sites (honest, exit 0)")
    ap.add_argument("--require-all", action="store_true",
                    help="exit non-zero unless all five are host-called")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root", default=str(
        Path(__file__).resolve().parents[1]))
    args = ap.parse_args(argv)
    rows = scan(args.root)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        for r in rows:
            state = "宿主已调" if r["host_called"] else "等点头未调"
            bundle = ("在宿主 bundle" if r["in_host_bundle"]
                      and r["in_secondary_bundle"]
                      else "不在宿主 bundle")
            print(f"{r['title']} {r['mount']} exported="
                  f"{r['exported']} {bundle} {state}")
    if args.require_all:
        missing = [r["mount"] for r in rows
                   if not r["host_called"]
                   or not r["in_host_bundle"]
                   or not r["in_secondary_bundle"]]
        if missing:
            print("host switch not landed, uncalled: "
                  + ", ".join(missing), file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
