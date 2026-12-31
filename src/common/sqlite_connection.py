"""SQLite 连接纪律单权威（路线H下游，2026-12-31）。

此前 81 文件裸连接、FK pragma 仅 6 文件、
busy_timeout 仅 27 文件，纪律靠各 store 自觉。本模块是新连接的
唯一入口：复用既有 ``connect_no_mmap``（journal DELETE/mmap 0/
busy_timeout/synchronous 判定不重造），在此之上统一
``foreign_keys=ON`` 并读回校验，失败关连接大声报错不静默降级。
存量裸连接由 tests/test_h_connection_discipline.py 普查棘轮锁定，
只许减少不许新增，逐批迁入本入口。
"""

from __future__ import annotations

import sqlite3
from typing import Any

from src.common.sqlite_no_mmap import connect_no_mmap

__all__ = ["connect_sqlite"]


def connect_sqlite(path: str, *, row_factory: bool = False,
                   **kwargs: Any) -> sqlite3.Connection:
    """Open a disciplined SQLite connection (no-mmap + FK on)."""
    conn = connect_no_mmap(path, **kwargs)
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        row = conn.execute("PRAGMA foreign_keys").fetchone()
        if not row or int(row[0]) != 1:
            raise RuntimeError("foreign_keys pragma did not take effect")
    except BaseException:
        conn.close()
        raise
    if row_factory:
        conn.row_factory = sqlite3.Row
    return conn
