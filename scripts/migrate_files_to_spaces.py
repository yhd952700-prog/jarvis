#!/usr/bin/env python3
"""旧账号文件区 -> Space 文件区非破坏迁移。

用法:
    python scripts/migrate_files_to_spaces.py            # dry-run 只报计划
    python scripts/migrate_files_to_spaces.py --apply    # 复制 + 写映射
    python scripts/migrate_files_to_spaces.py --rollback OWNER SPACE_ID
    python scripts/migrate_files_to_spaces.py --rollback-public SPACE_ID

口径（见 src/gateway/file_space.py）:
* 只复制不移动，旧 ``accounts/<owner>`` 与公共区原样保留，不删数据、
  不改历史 ID；映射写 company_space DB 的 ``file_space_map``，
  重启保留；重跑幂等（只补缺失，绝不覆盖新区已有文件）。
* owner 多 Space 只迁主 Space（员工绑定优先，其次最早 membership），
  私有文件不复制进多个 Space；无 Space 的 owner 不迁并报告。
* 公共区全库恰一个 Space 时复制进其 shared；多 Space 归属歧义跳过。
* 回滚: 新区文件回拷旧区（不覆盖）后删映射行，新区文件保留不删，
  旧路径重新成为权威。回滚后重跑 --apply 可再次迁移。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.company_space import company_space_store_if_exists  # noqa: E402
from src.gateway import file_space  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true",
                        help="执行迁移（默认 dry-run 只报计划）")
    parser.add_argument("--no-public", action="store_true",
                        help="不迁移工作区公共区")
    parser.add_argument("--rollback", nargs=2, metavar=("OWNER", "SPACE_ID"),
                        help="回滚某 owner 的私有区映射")
    parser.add_argument("--rollback-public", metavar="SPACE_ID",
                        help="回滚公共区->shared 映射")
    parser.add_argument("--workspace", default=None,
                        help="工作区根（默认 JARVIS_WORKSPACE_ROOT/默认根）")
    args = parser.parse_args()

    if args.workspace:
        workspace = args.workspace
    else:
        from src.ai.workspace import workspace_root

        workspace = workspace_root()
    store = company_space_store_if_exists()
    if store is None:
        print(json.dumps(
            {"error": "no company_space database; create a company/space "
                      "first, nothing migrated"}, ensure_ascii=False))
        return 1
    if args.rollback:
        owner, space_id = args.rollback
        report = file_space.rollback_file_space(
            workspace, owner, space_id, "private", store=store)
    elif args.rollback_public:
        report = file_space.rollback_file_space(
            workspace, "", args.rollback_public, "shared", store=store)
    else:
        report = file_space.migrate_legacy_accounts(
            workspace, store=store, dry_run=not args.apply,
            include_public=not args.no_public)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
