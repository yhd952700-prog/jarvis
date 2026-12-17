#!/usr/bin/env python3
"""legacy 协作空间(spaces.db) -> 权威 company_spaces 回填（幂等）。

用法:
  python3 scripts/backfill_legacy_spaces.py [--dry-run]
      [--legacy-db PATH] [--company-db PATH]

默认路径走与运行时相同的 resolve_store_path。legacy 库只读不改；
重跑不重复建公司/成员/任务（legacy_space_map + 对账跳过）。
回滚: 映射与新公司保留在权威库无损；JARVIS_SPACE_CONVERGE=0
可临时回旧 /v1/spaces 读写路径，legacy 数据原样还在。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.company_space.store import CompanySpaceStore, _default_db_path
from src.spaces.adapter import migrate_legacy_spaces
from src.spaces.store import _default_db_path as _legacy_default


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--legacy-db", default=None)
    ap.add_argument("--company-db", default=None)
    args = ap.parse_args()
    auth = CompanySpaceStore(args.company_db or _default_db_path())
    try:
        report = migrate_legacy_spaces(
            auth, args.legacy_db or _legacy_default(),
            dry_run=args.dry_run)
    finally:
        auth.close()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
