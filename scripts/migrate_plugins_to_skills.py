"""旧插件 → V7 技能包迁移 CLI（S3-3）。

用法：
  python scripts/migrate_plugins_to_skills.py inventory [--plugins plugins]
      [--out inventory.json]
  python scripts/migrate_plugins_to_skills.py convert <name>... --out <dir>
  python scripts/migrate_plugins_to_skills.py convert --all-migratable --out <dir>

盘点是纯 AST 静态分析（不执行插件代码）；转换只对分类为 migratable
的插件进行，迁不动的会明确报错并给原因，绝不静默跳过。
转换产物是普通 V7 技能包目录，可直接放进技能库本地目录
（<data>/skill_catalog/）或用 install_from_path 安装。
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from src.gateway.plugin_migration import convert_plugin, inventory  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugins", default="plugins", help="旧插件目录")
    sub = parser.add_subparsers(dest="cmd", required=True)
    inv = sub.add_parser("inventory", help="全量盘点并输出迁移清单 JSON")
    inv.add_argument("--out", default="", help="清单输出路径（默认 stdout）")
    conv = sub.add_parser("convert", help="转换指定插件为 V7 技能包")
    conv.add_argument("names", nargs="*", help="插件名")
    conv.add_argument("--all-migratable", action="store_true",
                      help="转换全部分类为 migratable 的插件")
    conv.add_argument("--out", required=True, help="技能包输出根目录")
    args = parser.parse_args()

    rows = inventory(args.plugins)
    if args.cmd == "inventory":
        text = json.dumps(rows, ensure_ascii=False, indent=2)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(text)
            print(f"盘点 {len(rows)} 个插件，清单已写入 {args.out}")
        else:
            print(text)
        return 0

    names = list(args.names)
    if args.all_migratable:
        names = [r["plugin"] for r in rows if r["status"] == "migratable"]
    if not names:
        print("没有指定要转换的插件。", file=sys.stderr)
        return 2
    failed = 0
    for name in names:
        try:
            result = convert_plugin(args.plugins, name, args.out)
            print(f"OK {name} -> {result['package_dir']}")
        except (ValueError, KeyError) as exc:
            failed += 1
            print(f"SKIP {name}: {exc}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
