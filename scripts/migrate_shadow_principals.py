#!/usr/bin/env python3
"""影子 principal 存量迁移（默认 dry-run 只报计划）。

用法:
  python3 scripts/migrate_shadow_principals.py [--apply] [--no-backup]
      [--identity-location PATH] [--identity-backend file|sqlite]
      [--company-db PATH] [--legacy-db PATH]

把 "human:alice" / " alice " 等影子拼写存量行迁到规范名 "alice":
身份库（先验 HMAC 旧标签再重签，验不过跳过）、company_space
owner/membership/file_map、legacy spaces owner/members/assignee。
规范行与影子行并存的身份冲突、role: 保留名、file_map 冲突一律
跳过并在报告 conflicts 里明示。--apply 写前逐文件备份
<path>.pre-shadow-migrate-<ts>.bak。默认路径走与运行时相同的解析。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.company_space.store import _default_db_path as _company_default  # noqa: E402
from src.kernels.identity._persistence import resolve_human_identity_store  # noqa: E402
from src.kernels.identity.shadow_migrate import migrate_shadow_principals  # noqa: E402
from src.spaces.store import _default_db_path as _legacy_default  # noqa: E402


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true",
                    help="执行迁移（默认 dry-run 只报计划）")
    ap.add_argument("--no-backup", action="store_true",
                    help="--apply 时不做写前备份（不推荐）")
    ap.add_argument("--identity-location", default=None)
    ap.add_argument("--identity-backend", default=None,
                    choices=["file", "sqlite"])
    ap.add_argument("--company-db", default=None)
    ap.add_argument("--legacy-db", default=None)
    args = ap.parse_args(argv)
    identity_location, identity_backend = \
        args.identity_location, args.identity_backend
    if identity_location is None:
        store = resolve_human_identity_store()
        identity_location, identity_backend = \
            store.location, identity_backend or store.backend_name
    report = migrate_shadow_principals(
        identity_location=identity_location,
        identity_backend=identity_backend,
        company_db=args.company_db or _company_default(),
        legacy_db=args.legacy_db or _legacy_default(),
        apply=args.apply, backup=not args.no_backup)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
