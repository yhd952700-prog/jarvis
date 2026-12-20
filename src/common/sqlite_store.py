"""SQLite store 生命周期唯一权威（backend-five14 分片 C）。

此前五处 store 各写一份逐字相同的 ``close``（持锁关连接、置
None），task_ledger / workflow.store 各写一份逐字相同的 ``_tx``
（BEGIN IMMEDIATE、提交、异常回滚重抛），四处 path 型 store 各写
一份逐字相同的 ``_connect``/``_conn``（timeout=5.0 + Row 工厂）。
本模块是三组判定的唯一实现，store 类继承 mixin，不再复制。

刻意不并：spaces/store 的 ``_connect`` 属 Space 面（分片 B）；
connection_center 的 ``_conn`` 属连接/凭据面，均不在本片范围。
连接的打开形状（no-mmap 等）仍归 ``sqlite_no_mmap``，本模块只管
生命周期与 path 型短连接，不改任何 pragma 口径。
"""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional, Union

__all__ = [
    "SQLITE_MAGIC",
    "SqliteCloseMixin",
    "SqlitePathConnectMixin",
    "SqliteTxMixin",
    "ensure_column",
    "is_sqlite_file",
    "open_sqlite_schema",
]

#: SQLite 文件头魔数唯一权威（backend-five23）：backup / upgrade
#: dataguard / desktop diagnostics / desktop repair 此前各写一份。
SQLITE_MAGIC = b"SQLite format 3\x00"


def is_sqlite_file(path) -> bool:
    """按文件头判 SQLite（不看扩展名）；读不到回 False。"""
    try:
        with open(path, "rb") as handle:
            return handle.read(16) == SQLITE_MAGIC
    except OSError:
        return False


def open_sqlite_schema(db_path: str, schema: str):
    """长连接 schema store 初始化唯一判定（backend-five23）：
    ai.distill / ai.distill_finetune 两 store 此前逐字复制
    （建目录+锁+Row 连接+executescript+commit）。返回 (lock, conn)，
    调用方绑定自己的 _db_path/默认路径口径。"""
    import os
    import threading

    directory = os.path.dirname(os.path.abspath(db_path))
    if directory:
        os.makedirs(directory, exist_ok=True)
    lock = threading.Lock()
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    with lock:
        conn.executescript(schema)
        conn.commit()
    return lock, conn


def ensure_column(conn, table: str, column: str, ddl: str) -> None:
    """旧库补列迁移唯一判定（backend-five24）。

    calendar_ledger calendar/ledger 两 store 此前各写一份
    PRAGMA table_info + ALTER TABLE：列已存在不动，缺失才补
    （旧行取 ddl 默认值）。table/column/ddl 只许内部字面量，
    不接受外部输入拼接。
    """
    cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


class SqliteCloseMixin:
    """持 ``_lock`` + ``_conn`` 的长连接 store：幂等关闭。"""

    _lock: threading.RLock
    _conn: Optional[sqlite3.Connection]

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                try:
                    self._conn.close()
                finally:
                    self._conn = None


class SqliteTxMixin(SqliteCloseMixin):
    """懒连接 store 的写事务：BEGIN IMMEDIATE，异常回滚后重抛。"""

    def _connection(self) -> sqlite3.Connection:
        raise NotImplementedError

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = self._connection()
            try:
                conn.execute("BEGIN IMMEDIATE")
                yield conn
                conn.commit()
            except Exception:
                try:
                    conn.rollback()
                except sqlite3.Error:  # 连接已坏时尽力而为
                    pass
                raise


class SqlitePathConnectMixin:
    """持 ``path`` 的短连接 store：每次新建 Row 工厂连接。"""

    path: Union[str, Path]

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=5.0)
        conn.row_factory = sqlite3.Row
        return conn

    # connect_apps 历史名；与 _connect 同一实现，不留第二份。
    _conn = _connect
