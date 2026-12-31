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

import os
import sqlite3
import stat
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional, Union

from src.common.sqlite_connection import connect_sqlite
from src.common.database_value import (
    column_ddl_or_raise,
    connection_or_raise,
    db_path_or_none,
    db_path_or_raise,
    identifier_or_raise,
    schema_text_or_raise,
)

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
    """按文件头判 SQLite（不看扩展名）；读不到回 False。

    database-check: 垃圾形状（容器/None/int fd）读 False 不崩、
    不把 int 当文件描述符读。
    """
    judged = db_path_or_none(path)
    if judged is None:
        return False
    # sqlite-check: only regular files; opening a FIFO/device hung.
    try:
        if not stat.S_ISREG(os.stat(judged).st_mode):
            return False
        with open(judged, "rb") as handle:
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

    # database-check: 路径/schema 先判定，坏 schema 关连接不漏。
    judged_path = db_path_or_raise(db_path)
    judged_schema = schema_text_or_raise(schema)
    if judged_path != ":memory:":
        directory = os.path.dirname(os.path.abspath(judged_path))
        if directory:
            os.makedirs(directory, exist_ok=True)
    lock = threading.Lock()
    conn = connect_sqlite(str(judged_path), check_same_thread=False, timeout=5.0)
    conn.row_factory = sqlite3.Row
    try:
        with lock:
            conn.executescript(judged_schema)
            conn.commit()
    except BaseException:
        conn.close()
        raise
    return lock, conn


def ensure_column(conn, table: str, column: str, ddl: str) -> None:
    """旧库补列迁移唯一判定（backend-five24）。

    calendar_ledger calendar/ledger 两 store 此前各写一份
    PRAGMA table_info + ALTER TABLE：列已存在不动，缺失才补
    （旧行取 ddl 默认值）。table/column/ddl 只许内部字面量，
    不接受外部输入拼接。
    """
    # database-check: 标识符/DDL 先判定才进拼接；列名大小写
    # 不敏感判存（旧库 A 列、补 a 列曾裸崩 duplicate）。
    judged_table = identifier_or_raise(table)
    judged_column = identifier_or_raise(column)
    judged_ddl = column_ddl_or_raise(ddl)
    connection_or_raise(conn)
    # sqlite-check: garbage PRAGMA rows / missing table judged
    # neutrally instead of IndexError / raw OperationalError.
    cols = []
    for row in conn.execute(f"PRAGMA table_info({judged_table})"):
        # sqlite3.Row rows are sequence-like, not tuple/list.
        if isinstance(row, (str, bytes, dict)) \
                or not hasattr(row, "__len__") \
                or not hasattr(row, "__getitem__") \
                or len(row) < 2 or not isinstance(row[1], str):
            raise ValueError("database table shape is invalid")
        cols.append(row[1].lower())
    if not cols:
        raise ValueError("database table does not exist")
    if judged_column.lower() not in cols:
        conn.execute(
            f"ALTER TABLE {judged_table} "
            f"ADD COLUMN {judged_column} {judged_ddl}")


class SqliteCloseMixin:
    """持 ``_lock`` + ``_conn`` 的长连接 store：幂等关闭。"""

    _lock: threading.RLock
    _conn: Optional[sqlite3.Connection]

    def close(self) -> None:
        # database-check: 缺锁/垃圾 _conn 不崩，恒清引用。
        lock = getattr(self, "_lock", None)
        if lock is None:
            lock = threading.RLock()
            self._lock = lock
        with lock:
            conn = getattr(self, "_conn", None)
            self._conn = None
            close = getattr(conn, "close", None)
            if callable(close):
                close()


class SqliteTxMixin(SqliteCloseMixin):
    """懒连接 store 的写事务：BEGIN IMMEDIATE，异常回滚后重抛。"""

    def _connection(self) -> sqlite3.Connection:
        raise NotImplementedError

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        # sqlite-check: missing lock created like close(); garbage
        # lock/connection judged; nested tx refused before BEGIN so
        # the outer transaction survives; BaseException rolls back.
        lock = getattr(self, "_lock", None)
        if lock is None:
            lock = threading.RLock()
            self._lock = lock
        if not callable(getattr(lock, "acquire", None)) \
                or not callable(getattr(lock, "release", None)):
            raise ValueError("database lock is invalid")
        with lock:
            conn = connection_or_raise(self._connection())
            if getattr(conn, "in_transaction", False) is True:
                raise ValueError("database transaction already open")
            try:
                conn.execute("BEGIN IMMEDIATE")
                yield conn
                conn.commit()
            except BaseException:
                try:
                    conn.rollback()
                except Exception:  # 连接已坏时尽力而为
                    pass
                raise


class SqlitePathConnectMixin:
    """持 ``path`` 的短连接 store：每次新建 Row 工厂连接。"""

    path: Union[str, Path]

    def _connect(self) -> sqlite3.Connection:
        # sqlite-check: unset path judged, not AttributeError.
        conn = connect_sqlite(str(db_path_or_raise(getattr(self, "path", None))), timeout=5.0)
        conn.row_factory = sqlite3.Row
        return conn

    # connect_apps 历史名；与 _connect 同一实现，不留第二份。
    _conn = _connect
