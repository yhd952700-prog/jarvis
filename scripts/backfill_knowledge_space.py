#!/usr/bin/env python3
"""Knowledge Space 归属回填（幂等，默认 dry-run）。

把企业知识库 / 长期记忆中 ``space_id=''``（global_legacy）的存量行，
按「owner 恰好拥有一家公司（一公司一 Space）」的唯一映射回填；
歧义（多家公司）/未知 owner 一律保持 ``''`` 并计数，绝不猜归属。
同时把向量镜像 chunk 的 ``metadata.space_id`` 同步为企业库权威值
（enterprise_kb 为准，向量为派生副本）。

用法：
    python scripts/backfill_knowledge_space.py            # dry-run 只报数
    python scripts/backfill_knowledge_space.py --apply    # 先备份再写

幂等：已填行不动，重复运行 filled=0。``--apply`` 前对每个将写的
SQLite 文件做带时间戳的整文件备份（同目录 ``*.bak-knowledge-space-*``）。
Qdrant 向量后端已退役（B-12）：检测到
``JARVIS_VECTOR_BACKEND=qdrant`` 时明确告警存量 Qdrant 数据未同步、
需重镜像进本地库，不假装已同步。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def unique_owned_space(owner: str, companies) -> Optional[str]:
    """owner 恰好拥有一家公司时返回其 Space，否则 None（不猜）。"""
    owned = [
        str(company.get("space_id") or "").strip()
        for company in companies
        if str(company.get("owner") or "") == owner
        and str(company.get("space_id") or "").strip()
    ]
    unique = sorted(set(owned))
    return unique[0] if len(unique) == 1 else None


def make_resolver() -> Callable[[str], Optional[str]]:
    from src.company_space import get_company_space_store

    store = get_company_space_store()
    cache: Dict[str, Optional[str]] = {}

    def resolve(owner: str) -> Optional[str]:
        if owner not in cache:
            cache[owner] = unique_owned_space(
                owner, store.list_companies(owner)
            )
        return cache[owner]

    return resolve


def _backup(path: Path) -> Optional[Path]:
    if not path.exists():
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    target = path.with_name(f"{path.name}.bak-knowledge-space-{stamp}")
    shutil.copy2(path, target)
    return target


def _sync_vector_mirror(
    enterprise_db: Path, vector_db: Path, *, apply: bool
) -> Dict[str, int]:
    """企业库 space_id -> 向量镜像 metadata.space_id（派生副本同步）。

    连接只走单入口（database-ac7affb01753，census 最后一个
    operator-writer 裸连接迁入）：企业库是只读权威源，走只读入口；
    向量镜像 dry-run 只读入口（不切 journal、不落盘），``--apply``
    才走写入口（no-mmap/FK/busy_timeout 纪律）。
    """
    if not enterprise_db.exists() or not vector_db.exists():
        return {"scanned": 0, "updated": 0}
    from src.common.sqlite_connection import (
        connect_sqlite,
        connect_sqlite_readonly,
    )

    enterprise = connect_sqlite_readonly(enterprise_db, row_factory=True)
    try:
        spaces = {
            str(row["id"]): str(row["space_id"] or "")
            for row in enterprise.execute(
                "SELECT id, space_id FROM kb_documents WHERE space_id <> ''"
            )
        }
    finally:
        enterprise.close()
    if not spaces:
        return {"scanned": 0, "updated": 0}
    vector = (
        connect_sqlite(str(vector_db), row_factory=True)
        if apply
        else connect_sqlite_readonly(vector_db, row_factory=True)
    )
    scanned = 0
    updated = 0
    try:
        rows = vector.execute(
            "SELECT doc_id, metadata FROM knowledge_vectors"
        ).fetchall()
        for row in rows:
            try:
                metadata = json.loads(row["metadata"] or "{}")
            except (TypeError, ValueError):
                continue
            if not isinstance(metadata, dict):
                continue
            document_id = str(
                metadata.get("enterprise_document_id") or ""
            ).strip()
            if document_id not in spaces:
                continue
            scanned += 1
            if str(metadata.get("space_id") or "") == spaces[document_id]:
                continue
            updated += 1
            if apply:
                metadata["space_id"] = spaces[document_id]
                vector.execute(
                    "UPDATE knowledge_vectors SET metadata = ? WHERE doc_id = ?",
                    (json.dumps(metadata, ensure_ascii=False), row["doc_id"]),
                )
        if apply:
            vector.commit()
    finally:
        vector.close()
    return {"scanned": scanned, "updated": updated}


def backfill_all(
    *,
    apply: bool = False,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
) -> Dict[str, Any]:
    from src.ai.knowledge.store import (
        backfill_space_ids,
        connect,
        ensure_enterprise_schema,
        ensure_memory_schema,
        knowledge_db_path,
        memory_db_path,
    )
    from src.knowledge.vector_store import default_db_path

    resolve = resolver or make_resolver()
    enterprise_db = Path(knowledge_db_path())
    memory_db = Path(memory_db_path())
    vector_db = Path(default_db_path())
    report: Dict[str, Any] = {"apply": apply, "backups": []}

    if apply:
        for path in (enterprise_db, memory_db, vector_db):
            backup = _backup(path)
            if backup is not None:
                report["backups"].append(str(backup))

    connection = connect(str(enterprise_db))
    try:
        ensure_enterprise_schema(connection)
        report["kb_documents"] = backfill_space_ids(
            connection, "kb_documents", resolve
        )
        report["kb_categories"] = backfill_space_ids(
            connection, "kb_categories", resolve
        )
        if apply:
            connection.commit()
        else:
            connection.rollback()
    finally:
        connection.close()

    connection = connect(str(memory_db))
    try:
        ensure_memory_schema(connection)
        report["lt_memories"] = backfill_space_ids(
            connection, "lt_memories", resolve
        )
        if apply:
            connection.commit()
        else:
            connection.rollback()
    finally:
        connection.close()

    if (os.environ.get("JARVIS_VECTOR_BACKEND") or "").strip().lower() == "qdrant":
        report["vector_mirror"] = {
            "scanned": 0,
            "updated": 0,
            "warning": "Qdrant 后端已退役（B-12）：存量 Qdrant 数据未同步，需重镜像企业文档进本地向量库",
        }
    else:
        report["vector_mirror"] = _sync_vector_mirror(
            enterprise_db, vector_db, apply=apply
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="实际写入（默认 dry-run 只报数）；写入前自动备份",
    )
    args = parser.parse_args()
    report = backfill_all(apply=args.apply)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not args.apply:
        print("dry-run：未写入。确认后加 --apply 执行（先备份）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
