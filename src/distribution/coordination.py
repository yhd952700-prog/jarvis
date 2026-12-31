"""UBX-005 — 真实分布式协调原语（跨进程围栏 / 租约 / 选主）。

为什么存在这个文件
------------------
``src/distribution/lock.py`` 旧实现自称 Redlock，实际是**实例属性 dict**
（``_try_acquire_memory``）：两个 ``DistributedLock`` 实例可以同时 acquire 同一个
key，且 ``release()`` 完全不校验 ``lock_id``。``src/distribution/election.py``
同样把 leader 交给 dict 插入顺序裁决，``is_leader()`` 不看 TTL，
``renew_lease()`` 恒 ``False``，``_stop_renewal()`` 是 ``pass``。

本模块把它们换成**真**原语：

* :class:`FencingToken` —— 严格单调递增、可比较的 **整数**。绝不用 ``uuid4``。
* :class:`FileLockLease`（默认，零第三方依赖）—— **SQLite（DELETE journal，无 mmap）存状态 + OS 级
  文件锁串行化写者**。为什么不是裸 JSON sidecar，见 :class:`_SqliteStore`。
* :class:`RedisLease`（可选，真跨节点）—— ``SET NX PX`` + ``INCR`` 单调令牌 +
  **Lua compare-and-delete**。
* :class:`DistributedExecutorLease` —— :class:`~src.kernels.execution.fence.
  ExecutorLease` ABC 的适配器，让 ``ExecutorFence`` **不改一行**即可跑在真实
  协调后端上。

三条不可协商的纪律
------------------
1. **失败即闭（fail-closed）。** 任何 I/O 故障都翻译成
   :class:`CoordinationUnavailableError`；在
   :class:`DistributedExecutorLease` 边界上再翻译成
   :class:`ExecutorFenceBackendError`（``ExecutorFenceDenied`` 的子类），
   所以围栏永远不会因为一个裸 ``OSError`` 而放行未持租约的动作。
2. **绝不静默降级。** 后端不可用就抛，不回退到更弱的后端。
3. **写入必须能推进，读取必须不撕裂。** 写者在有并发读的情况下必须能完成
   写入；读者永远看不到半截状态，也永远不会因为读失败而被当成"租约空闲"。

关于主机 uptime（boot_gen）
--------------------------
本模块**刻意不使用**主机 uptime / boot_gen 判定存活性。``fence.py`` 的
``_read_boot_gen_ms()`` 读的是 ``GetTickCount64`` / ``CLOCK_BOOTTIME``，那是
**每台机器各自独立**的计数器：跨主机比较两个 boot_gen 没有任何意义。存活性
一律由**租约自身的到期时间 + 单调令牌 + 纪元**判定。
"""

from __future__ import annotations

import base64
import contextlib
import json
import os
import sqlite3
import tempfile
import threading
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import portalocker

from src.common.backoff_value import attempt_or_default, positive_jitter_delay
from src.common.expiry import epoch_expired
from src.common.mutex_value import mutex_name_stem, mutex_root_or_none, mutex_stem_or_none
from src.common.fence_value import (
    boot_gen_or_none, correlation_or_none, identity_or_none,
    last_token_or_sentinel, token_or_none)
from src.common.version_value import judged_counter_version
from src.common.grant_value import (
    lease_grant_id_or_none, lease_grant_ttl_or_none)
from src.common.cache_value import (
    redis_glob_literal, redis_ping_ok, redis_url_or_none,
    redacted_redis_url)
from src.common.lease_value import (
    MAX_REDIS_SCAN_KEYS, capabilities_or_none, connect_timeout_or_none,
    endpoint_list_or_none, epoch_seconds_or_none, era_or_none,
    fence_or_none, id_or_none, optional_text_or_none,
    redis_acquire_result_or_none, redis_capabilities_or_none,
    redis_counter_or_none, redis_flag_or_none, redis_holder_or_none,
    redis_text_or_none, ttl_seconds_or_none,
    MAX_ETCD_SCAN_KEYS, etcd_base_url_or_none, etcd_counter_or_none,
    etcd_endpoint_or_none, etcd_flag_or_none, etcd_key_or_none,
    etcd_kvs_or_none, etcd_reply_or_none, etcd_row_or_none,
    etcd_value_or_none, etcd_version_or_none)
from src.common.http_client import httpx_client

from src.kernels.execution.fence import (
    ExecutorFenceDenied,
    ExecutorLease,
    ExecutorLeaseView,
    ExecutorLimitExceeded,
    FencedExecutorError,
    ReplayDetectedError,
    StaleExecutorError,
)

from ..common.sqlite_no_mmap import apply_no_mmap
from src.common.query_text import like_escape

# --------------------------------------------------------------------------- #
# Coordinator observability hooks (best-effort; never break coordination)
# --------------------------------------------------------------------------- #
# Like the fence itself, coordination must never fail open or stall because an
# observability sink is unavailable. Metrics are lazy-imported and every emit is
# wrapped so a metrics error is invisible to the coordination path.
_COORD_METRICS = None


def _coord_metrics():
    global _COORD_METRICS
    if _COORD_METRICS is None:
        try:
            import src.observability.metrics as _m

            _COORD_METRICS = _m
        except Exception:  # pragma: no cover - metrics are optional
            _COORD_METRICS = False
    return _COORD_METRICS


def _emit_coord_metric(fn_name: str, *args) -> None:
    m = _coord_metrics()
    if m is False:
        return
    try:
        getattr(m, fn_name)(*args)
    except Exception:  # pragma: no cover - metrics must never raise
        pass


__all__ = [
    "CoordinationUnavailableError",
    "ExecutorFenceBackendError",
    "FencingToken",
    "LeaseView",
    "DistributedLease",
    "FileLockLease",
    "RedisLease",
    "EtcdLease",
    "DistributedExecutorLease",
    "get_distributed_lease",
    "parse_token",
    "process_holder_id",
    "BACKEND_ENV",
    "SUPPORTED_BACKENDS",
    "DEFAULT_BACKEND",
    "DEFAULT_LEASE_NAME",
]


#: 选择协调后端的环境变量。
BACKEND_ENV = "JARVIS_DISTRIBUTED_LEASE_BACKEND"
SUPPORTED_BACKENDS = ("file", "redis", "etcd")
DEFAULT_BACKEND = "file"
DEFAULT_LEASE_NAME = "default"

#: SQLite 忙等待（秒）。写者已由 OS 锁先行串行化，这只是兜底。
_SQLITE_BUSY_TIMEOUT = 15.0
#: OS 文件锁 / SQLite 瞬时冲突的重试预算。
_RETRY_ATTEMPTS = 200
_RETRY_BASE_SLEEP = 0.002
_RETRY_MAX_SLEEP = 0.05


class CoordinationUnavailableError(RuntimeError):
    """协调后端不可用（I/O 故障、锁不可得、后端不可达）。

    抛出它而不是"回退到本地/静默放行"是本模块存在的全部理由。
    """


class _LockContended(Exception):
    """内部信号：OS 级文件锁被别的进程持有。

    **这不是故障**，是正常竞争结果；调用方必须**重试**，绝不能把它当成
    "租约被别人持有"而返回 ``False``（那会让约 17% 的 release 假失败）。
    """


class ExecutorFenceBackendError(ExecutorFenceDenied):
    """协调后端本身失败了，因此围栏必须拒绝（fail-closed）。

    它是 ``ExecutorFenceDenied`` 的子类，所以调用方用
    ``except ExecutorFenceDenied`` 就能拦住；它**不是**裸 ``OSError``，因此
    不会被一个泛化的 ``except Exception`` 当成"可以继续"吞掉后放行未持租约的
    动作。
    """


# =============================================================================
# Fencing token —— 严格单调、可比较的整数
# =============================================================================


class FencingToken(int):
    """严格单调递增、可比较的围栏令牌。

    派生自 ``int``，因此 ``>`` / ``<`` / ``==`` 全部可用——这正是判定"谁的租约
    更新"所必需的。旧实现用 ``uuid.uuid4()`` 做 lock_id，随机值无法比较，所以
    根本无法实现围栏。令牌只增不减，且持久化后**崩溃也不回退**。
    """

    __slots__ = ()

    def __new__(cls, value: Any) -> "FencingToken":
        ivalue = int(value)
        if ivalue < 0:
            raise ValueError(f"fencing token must be >= 0, got {ivalue}")
        return super().__new__(cls, ivalue)

    @classmethod
    def first(cls) -> "FencingToken":
        return cls(1)

    def next(self) -> "FencingToken":
        return FencingToken(int(self) + 1)

    def __repr__(self) -> str:  # pragma: no cover - 仅为排查可读性
        return f"FencingToken({int(self)})"

    __str__ = __repr__


def parse_token(raw: Any) -> Optional[FencingToken]:
    """解析令牌；失败返回 ``None``（调用方据此**拒绝**，而不是"大概是本人"）。"""
    if type(raw) is FencingToken:
        return raw
    # Exact-type first (backend A14): evil str/int subclasses
    # crash str/strip hooks; garbage reads None, caller refuses.
    if type(raw) is int:
        raw = str(raw)
    if type(raw) is not str:
        return None
    try:
        return FencingToken(int(raw.strip()))
    except (TypeError, ValueError):
        return None


@dataclass
class LeaseView:
    """某个命名租约的当前状态快照。"""

    name: str
    holder: Optional[str]
    token: Optional[FencingToken]
    acquired_at: Optional[float]
    expires_at: Optional[float]
    released_at: Optional[float]
    epoch: int
    #: ``"held"`` | ``"expired"`` | ``"free"`` | ``"released"``
    state: str
    #: 持久化在后端的能力授权（跨进程可读）。
    granted_capabilities: Tuple[str, ...] = ()
    #: 获取时记录的全局纪元（跨进程可读）。``None`` = 未记录。
    era: Optional[int] = None


def _judged_owner(owner: Any) -> Optional[str]:
    """Lease holder identity: bounded single-line, no encoding sep."""
    judged = id_or_none(owner)
    if judged is None or "|" in judged:
        return None
    return judged


def _judged_backend_config(name, prefix, connect_timeout):
    """(name, prefix, timeout) judged, or ValueError (lease-check-c).

    Container name/prefix repr-rode into backend keys; NaN/string
    connect timeouts rode into the client. Neutral errors only.
    """
    judged_name = id_or_none(name)
    judged_prefix = id_or_none(prefix)
    judged_timeout = connect_timeout_or_none(connect_timeout)
    if judged_name is None or judged_prefix is None \
            or judged_timeout is None:
        raise ValueError("malformed lease backend config")
    return judged_name, judged_prefix, judged_timeout


def _judged_acquire(owner, ttl_sec, granted_capabilities, era, default_ttl):
    """(owner, ttl, caps, era) judged, or ValueError (lease-check)."""
    judged_owner = _judged_owner(owner)
    if judged_owner is None:
        raise ValueError("owner must be a non-empty string")
    ttl = ttl_seconds_or_none(default_ttl if ttl_sec is None else ttl_sec)
    if ttl is None:
        raise ValueError("ttl_sec must be a positive finite number")
    caps = capabilities_or_none(granted_capabilities)
    if caps is None:
        raise ValueError("granted_capabilities must be capability names")
    judged_era = era_or_none(era)
    if judged_era == -1:
        raise ValueError("era must be a non-negative integer")
    return judged_owner, ttl, caps, judged_era


_PROCESS_HOLDER: Optional[str] = None


def process_holder_id() -> str:
    """本进程的持有者身份（进程级单例 uuid）。

    **为什么 executor_id 不能直接当 holder**：executor_id 是逻辑身份，两个进程
    可以声称同一个 executor_id。若拿它当 holder，第二个进程会被当成"同一持有者
    续租"，从而拿到**完全相同**的令牌 —— 两个进程同时通过校验，围栏整个失效。
    holder 必须是**进程唯一**的。
    """
    global _PROCESS_HOLDER
    if _PROCESS_HOLDER is None:
        _PROCESS_HOLDER = uuid.uuid4().hex
    return _PROCESS_HOLDER


# =============================================================================
# 抽象契约
# =============================================================================


class _InjectedClientCloseMixin:
    """注入客户端 close 唯一权威（backend-five18 分片 B）。

    RedisLease / EtcdLease 此前各写一份逐字相同的 close：摘下
    客户端、清 connected、仅关自建客户端（注入的归调用方所有，
    绝不代关）、close 异常不抛。
    """

    _client: Any = None
    _injected_client: bool = False
    _connected: bool = False

    def _require_client(self, backend_label: str) -> Any:
        """已连接客户端判定唯一权威（backend-five24）。

        Redis _client_or_raise / etcd _kv 此前逐字复制，差异仅
        后端名文案（调用方绑定）。
        """
        if self._client is None:
            raise CoordinationUnavailableError(
                f"{backend_label} coordination backend is not connected; "
                "call connect() first"
            )
        return self._client

    def close(self) -> None:
        client, self._client = self._client, None
        self._connected = False
        if client is not None and not self._injected_client:
            try:
                client.close()
            except Exception:  # noqa: BLE001
                pass


class DistributedLease(ABC):
    """命名租约 + 单调围栏令牌。

    ``release`` **必须**校验 ``token``（lock.py:120 的直接反面）。任何后端故障
    都必须抛 :class:`CoordinationUnavailableError`。
    """

    name: str

    @abstractmethod
    def acquire(
        self,
        owner: str,
        ttl_sec: float = 30.0,
        granted_capabilities: Optional[Sequence[str]] = None,
        era: Optional[int] = None,
    ) -> Tuple[bool, Optional[FencingToken]]:
        """尝试获取租约。

        * ``(True, token)`` —— 持有。
        * ``(False, None)`` —— **被另一个持有者持有且未过期**（明确拒绝）。

        同一 ``owner`` + 同一 ``era`` 重复 acquire 视为续租（令牌不变）。
        **不同的 owner 接管必须铸一个严格更大的新令牌**，绝不能把现任的令牌
        交给另一个 owner。
        """

    @abstractmethod
    def validate(self, owner: str, token: FencingToken) -> bool:
        """``(owner, token)`` 是否仍是当前有效持有者。"""

    @abstractmethod
    def renew(self, owner: str, token: FencingToken, ttl_sec: float) -> Optional[FencingToken]:
        """续租。令牌不匹配 / 已过期 → ``None``；后端故障 → 抛。"""

    @abstractmethod
    def release(self, owner: str, token: FencingToken) -> bool:
        """释放。**必须**校验 token；不匹配返回 ``False`` 且不改动租约。"""

    @abstractmethod
    def current(self) -> LeaseView:
        """当前快照（不改状态；读失败必须抛，不能假装空闲）。"""

    @abstractmethod
    def current_epoch(self) -> int:
        """该租约的当前纪元（``force_new_era`` 会 +1）。"""

    @abstractmethod
    def force_new_era(self) -> int:
        """开启新纪元，一次性让旧租约失效。返回新纪元号。"""

    @abstractmethod
    def count_live(self, prefix: Optional[str] = None, now: Optional[float] = None) -> int:
        """**后端全局**地统计当前仍被持有的租约数（不是进程内视图）。"""

    @abstractmethod
    def close(self) -> None:
        """释放后端资源（幂等）。"""


def _safe_name(name: str) -> str:
    """把任意租约名映射成一个**跨平台合法**的文件名主干。

    租约名里带 ``:`` 是常态（``executor:<id>``、``audit:writer``），而 ``:``
    在 Windows/NTFS 上是**非法字符**：旧实现把它直接拼进路径，``os.open`` 立刻
    抛 ``PermissionError [Errno 13]``（不是"锁竞争"，重试多少次都没用）。这里
    统一替换成 ``_``，并附一段短哈希，使 ``a:b`` 与 ``a_b`` 不会撞名。
    """
    stem = mutex_name_stem(name)
    if stem is None:
        raise ValueError("lease name must be a non-empty string")
    return stem


def _backoff_sleep(attempt: int) -> None:
    # Judged (backoff-check): a huge attempt overflowed 1.5 ** attempt
    # before min() could cap it; garbage crashed the lock retry.
    judged = attempt_or_default(attempt, 0, lo=0, hi=_RETRY_ATTEMPTS)
    delay = min(_RETRY_MAX_SLEEP, _RETRY_BASE_SLEEP * (1.5 ** judged))
    time.sleep(positive_jitter_delay(delay, 0.5,
                                     cap=_RETRY_MAX_SLEEP))


def _is_transient(exc: BaseException) -> bool:
    """瞬时冲突（可重试）：OS 锁竞争 / SQLite locked / Windows 共享冲突。

    **必须区分"再试一次就好"与"这个进程根本没权限"**：Windows 上共享冲突是
    ``winerror`` 32/33（Python 同时把它映射成 ``errno`` 13），而真正的
    ACCESS_DENIED 是 ``winerror`` 5。旧判断看到 ``errno == 13`` 就重试，会把
    一次硬权限故障拖成 200 次退避重试（慢，但仍是失败即闭）。现在按
    ``winerror`` 精确分类。
    """
    if isinstance(exc, _LockContended):
        return True
    if isinstance(exc, sqlite3.OperationalError):
        return True
    if isinstance(exc, OSError):
        winerror = getattr(exc, "winerror", None)
        if winerror in (32, 33):
            # 32 = 文件被占用（共享冲突）；33 = 另一进程已锁住该区域
            return True
        if winerror is not None:
            # 含 5 = ACCESS_DENIED：不是"再试试就好"，必须立刻失败即闭。
            return False
        if getattr(exc, "errno", None) in (11, 35):
            # POSIX: EAGAIN / EWOULDBLOCK（flock 非阻塞拿不到锁）
            return True
    return False


def _with_retry(fn: Callable[[], Any], what: str) -> Any:
    """重试**瞬时**冲突；重试耗尽 → :class:`CoordinationUnavailableError`。

    关键点：竞争（retryable）与"被拒绝"（definitive）必须分开。旧实现把两者
    都返回 ``False``，调用方因此无法区分"再试一次就好"和"你不是持有者"。
    """
    last: Optional[BaseException] = None
    for attempt in range(_RETRY_ATTEMPTS):
        try:
            return fn()
        except BaseException as exc:  # noqa: BLE001 - 分类后再决定
            if not _is_transient(exc):
                raise
            last = exc
            _backoff_sleep(attempt)
    raise CoordinationUnavailableError(
        f"{what}: gave up after {_RETRY_ATTEMPTS} attempts "
        f"(last transient error: {type(last).__name__}: {last})"
    )


def _fail_closed(exc: BaseException, what: str) -> CoordinationUnavailableError:
    """把任意后端异常翻译成 :class:`CoordinationUnavailableError`。"""
    if isinstance(exc, CoordinationUnavailableError):
        return exc
    return CoordinationUnavailableError(f"{what}: {type(exc).__name__}: {exc}")


# =============================================================================
# 默认后端：本地文件（SQLite DELETE journal 存状态 + OS 文件锁串行化写者）
# =============================================================================


class _OsMutex:
    """受 OS 级排他锁保护的互斥区（portalocker 唯一 OS 文件锁原语权威）。

    拿不到锁抛 :class:`_LockContended`（**可重试**）；``os.open`` 本身的故障抛
    :class:`CoordinationUnavailableError`（**故障，不可重试**）——两者必须分开，
    绝不能让裸 ``PermissionError`` 逃逸。进程被 ``kill -9`` 时内核自动释放。
    """

    def __init__(self, directory: str, stem: str) -> None:
        judged_dir = mutex_root_or_none(directory)
        judged_stem = mutex_stem_or_none(stem)
        if judged_dir is None or judged_stem is None:
            raise ValueError("invalid OS mutex directory/stem")
        self._lock_path = os.path.join(str(judged_dir), f"{judged_stem}.lock")
        self._process_lock = threading.RLock()
        self._depth = 0

    @contextlib.contextmanager
    def locked(self):
        with self._process_lock:
            if self._depth > 0:
                # Same-thread reentry (RLock already held): a second
                # portalocker NB lock on a new fd would self-contend.
                self._depth += 1
                try:
                    yield
                finally:
                    self._depth -= 1
                return
            self._depth = 1
            try:
                with self._locked_once():
                    yield
            finally:
                self._depth = 0

    @contextlib.contextmanager
    def _locked_once(self):
        if True:
            # P0-1：os.open 必须在 try 内。
            try:
                fd = os.open(self._lock_path, os.O_RDWR | os.O_CREAT, 0o600)
            except OSError as exc:
                raise _fail_closed(exc, f"cannot open lock file {self._lock_path!r}") from exc
            try:
                try:
                    if os.fstat(fd).st_size == 0:
                        os.write(fd, b"0")
                except OSError as exc:
                    raise _fail_closed(exc, "cannot size the lock file") from exc
                try:
                    portalocker.lock(
                        fd, portalocker.LOCK_EX | portalocker.LOCK_NB
                    )
                except (portalocker.LockException, OSError) as exc:
                    raise _LockContended(str(exc)) from exc
                try:
                    yield
                finally:
                    try:
                        portalocker.unlock(fd)
                    except (portalocker.LockException, OSError) as exc:
                        raise _fail_closed(exc, "cannot release the OS lock") from exc
            finally:
                try:
                    os.close(fd)
                except OSError:
                    pass


class _SqliteStore:
    """按目录共享的 SQLite（DELETE journal，无 mmap）状态存储。

    **为什么不是裸 JSON sidecar + ``os.replace``**：那套设计在 POSIX 上成立，
    在 Windows 上不成立。Windows 的 ``os.replace`` 需要对目标文件持有 DELETE
    权限，而一个正在读该文件的 reader 句柄默认**不带** ``FILE_SHARE_DELETE``，
    于是写者的替换被拒绝（``PermissionError`` WinError 5）。实测：1 个读进程 →
    写者只完成 2 次写入；3 个读进程 → 写者 400 次写入里成功 0 次。而
    ``ExecutorFence._enforce`` 对**每一个动作**都会 ``current()`` + ``validate()``，
    也就是说热路径本身就是那个 reader —— 后端恰好在围栏最忙的时候失效。

    SQLite DELETE journal + OS 文件锁：写者串行化（busy_timeout 内等待），读者读到
    已提交的一致快照（不会读到半截状态）。SQLite 是标准库，不引入新依赖；
    DELETE 模式没有 -shm 映射，配额耗尽时不会像 WAL 那样被内核 SIGBUS 打死
    （charter decision 2）。
    """

    _SCHEMA = """
    CREATE TABLE IF NOT EXISTS leases (
        name                 TEXT PRIMARY KEY,
        holder               TEXT,
        token                INTEGER,
        acquired_at          REAL,
        expires_at           REAL,
        released_at          REAL,
        epoch                INTEGER NOT NULL DEFAULT 0,
        era                  INTEGER,
        granted_capabilities TEXT
    );
    CREATE TABLE IF NOT EXISTS meta (
        id           INTEGER PRIMARY KEY CHECK (id = 1),
        global_token INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS consumed (
        lease_name     TEXT NOT NULL,
        token          INTEGER NOT NULL,
        correlation_id TEXT NOT NULL,
        PRIMARY KEY (lease_name, token, correlation_id)
    );
    """

    def __init__(self, directory: str) -> None:
        self._dir = directory
        self._path = os.path.join(directory, "leases.db")
        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = None

    def _open_conn(self) -> sqlite3.Connection:
        """打开并初始化连接；**建库/切 journal mode 的瞬时冲突要重试**。

        实测：4 个进程同时首次打开同一个库时，``PRAGMA journal_mode=DELETE`` +
        ``CREATE TABLE`` 会因为另一个进程正持有排他锁而报
        ``OperationalError: attempt to write a readonly database``。它是瞬时的
        （对方一放手就好），但旧实现在 ``_get_conn`` 里一次性失败即闭 ⇒ 后端在
        并发冷启动时会**随机**不可用。这里按瞬时冲突重试。
        """
        last: Optional[BaseException] = None
        for attempt in range(_RETRY_ATTEMPTS):
            conn: Optional[sqlite3.Connection] = None
            try:
                conn = sqlite3.connect(
                    self._path,
                    timeout=_SQLITE_BUSY_TIMEOUT,
                    isolation_level=None,
                    check_same_thread=False,
                )
                apply_no_mmap(conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
                conn.execute(f"PRAGMA busy_timeout={int(_SQLITE_BUSY_TIMEOUT * 1000)}")
                conn.execute("PRAGMA synchronous=NORMAL")
                conn.executescript(self._SCHEMA)
                return conn
            except BaseException as exc:  # noqa: BLE001
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:  # noqa: BLE001
                        pass
                if not _is_transient(exc):
                    raise
                last = exc
                _backoff_sleep(attempt)
        assert last is not None
        raise last

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            with self._lock:
                if self._conn is None:
                    try:
                        self._conn = self._open_conn()
                    except (sqlite3.Error, OSError) as exc:
                        raise _fail_closed(
                            exc, f"cannot open lease store {self._path!r}"
                        ) from exc
        return self._conn

    def _execute(self, sql: str, params: Tuple = (), *, write: bool = False):
        """执行一条 SQL；任何后端故障翻译成 CoordinationUnavailableError。"""
        with self._lock:
            conn = self._get_conn()
            try:
                if write:
                    conn.execute("BEGIN IMMEDIATE")
                cur = conn.execute(sql, params)
                rows = cur.fetchall()
                if write:
                    conn.execute("COMMIT")
                return rows
            except BaseException as exc:  # noqa: BLE001
                if write:
                    try:
                        conn.execute("ROLLBACK")
                    except Exception:  # noqa: BLE001
                        pass
                raise _fail_closed(exc, "lease store command failed") from exc

    def close(self) -> None:
        with self._lock:
            conn, self._conn = self._conn, None
            if conn is not None:
                try:
                    conn.close()
                except Exception:  # noqa: BLE001
                    pass

    def read(self, name: str) -> Optional[Dict[str, Any]]:
        rows = self._execute(
            "SELECT holder, token, acquired_at, expires_at, released_at, epoch, era, "
            "granted_capabilities FROM leases WHERE name = ?",
            (name,),
        )
        if not rows:
            return None
        holder, token, acq, exp, rel, epoch, era, caps = rows[0]
        # lease-check-c: stored garbage never crashes the reader or
        # splits caps per character; garbage reads as sentinel None/-1
        # so views/consumers fail closed instead of trusting the row.
        try:
            parsed_caps = json.loads(caps) if caps else []
        except Exception:  # noqa: BLE001 - stored garbage
            parsed_caps = None
        judged_caps = (capabilities_or_none(parsed_caps)
                       if isinstance(parsed_caps, list) else None)
        return {
            "holder": holder,
            "token": fence_or_none(token),
            "acquired_at": acq,
            "expires_at": exp,
            "released_at": rel,
            "epoch": fence_or_none(epoch if epoch is not None else 0),
            "era": era_or_none(era),
            "granted_capabilities": judged_caps,
        }

    def count_live(self, prefix: Optional[str], now: float) -> int:
        if prefix:
            esc = like_escape(prefix)
            rows = self._execute(
                "SELECT COUNT(*) FROM leases WHERE name LIKE ? ESCAPE '\\' "
                "AND holder IS NOT NULL AND released_at IS NULL AND expires_at > ?",
                (esc + "%", now),
            )
        else:
            rows = self._execute(
                "SELECT COUNT(*) FROM leases WHERE holder IS NOT NULL "
                "AND released_at IS NULL AND expires_at > ?",
                (now,),
            )
        return int(rows[0][0]) if rows else 0

    def write(
        self,
        name: str,
        holder: Optional[str],
        token: Optional[int],
        acquired_at: Optional[float],
        expires_at: Optional[float],
        released_at: Optional[float],
        epoch: int,
        era: Optional[int],
        capabilities: Sequence[str],
    ) -> None:
        self._execute(
            "INSERT INTO leases (name, holder, token, acquired_at, expires_at, "
            "released_at, epoch, era, granted_capabilities) VALUES (?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(name) DO UPDATE SET holder=excluded.holder, token=excluded.token, "
            "acquired_at=excluded.acquired_at, expires_at=excluded.expires_at, "
            "released_at=excluded.released_at, epoch=excluded.epoch, era=excluded.era, "
            "granted_capabilities=excluded.granted_capabilities",
            (
                name,
                holder,
                token,
                acquired_at,
                expires_at,
                released_at,
                epoch,
                era,
                json.dumps(list(capabilities or ())),
            ),
            write=True,
        )

    def next_global_token(self) -> int:
        rows = self._execute("SELECT global_token FROM meta WHERE id = 1")
        seq = int(rows[0][0]) if rows else 0
        seq += 1
        self._execute(
            "INSERT INTO meta (id, global_token) VALUES (1, ?) "
            "ON CONFLICT(id) DO UPDATE SET global_token = excluded.global_token",
            (seq,),
            write=True,
        )
        return seq

    def bump_epoch(self, name: str) -> int:
        row = self.read(name)
        epoch = ((row["epoch"] or 0) + 1) if row else 1
        # 必须是 upsert：纪元租约从没被 acquire 过时会**没有行**，纯 UPDATE 影响
        # 0 行 → force_new_era() 静默无效（旧持有者照样通过 validate）。
        self._execute(
            "INSERT INTO leases (name, epoch) VALUES (?, ?) "
            "ON CONFLICT(name) DO UPDATE SET epoch = excluded.epoch",
            (name, epoch),
            write=True,
        )
        return epoch

    def consume(self, name: str, token: int, correlation_id: str) -> None:
        """标记 (lease, token, correlation_id) 已消费；重复消费 → ValueError。"""
        try:
            self._execute(
                "INSERT INTO consumed (lease_name, token, correlation_id) VALUES (?,?,?)",
                (name, int(token), correlation_id),
                write=True,
            )
        except CoordinationUnavailableError as exc:
            if "UNIQUE" in str(exc):
                raise ValueError("already consumed") from exc
            raise


_STORES: Dict[str, _SqliteStore] = {}
_STORES_GUARD = threading.Lock()


def _store_for(directory: str) -> _SqliteStore:
    key = os.path.abspath(directory)
    with _STORES_GUARD:
        store = _STORES.get(key)
        if store is None:
            store = _SqliteStore(directory)
            _STORES[key] = store
        return store


class FileLockLease(DistributedLease):
    """本地文件后端：**SQLite(WAL) 存状态 + OS 级文件锁串行化写者**。

    * **跨进程**：真。写者由 OS 锁串行化，``kill -9`` 时内核自动释放。
    * **并发读 + 写**：WAL 保证写者不被读者阻塞、读者看不到半截状态（裸 JSON
      sidecar 在 Windows 上做不到，见 :class:`_SqliteStore`）。
    * **令牌全局单调**：来自持久化在 ``meta`` 表里的计数器，崩溃不回退。
    * **零第三方依赖**：只用标准库 ``sqlite3``。

    局限（如实说明）：文件锁与 SQLite 只在**同一主机**内有效。跨主机请用
    :class:`RedisLease`。过期时间用 wall clock（同主机内无偏差问题）。
    """

    DEFAULT_DIRNAME = "jarvis-coordination"
    DEFAULT_TTL_SEC = 30.0

    def __init__(
        self,
        name: str = DEFAULT_LEASE_NAME,
        directory: Optional[str] = None,
        ttl_sec: float = DEFAULT_TTL_SEC,
    ) -> None:
        judged_name = id_or_none(name)
        judged_ttl = ttl_seconds_or_none(ttl_sec)
        # lease-check-c: judge directory/TTL before any fs side effect;
        # container directory crashed makedirs with a repr path.
        if directory is None or directory == "":
            judged_dir = os.path.join(
                tempfile.gettempdir(), self.DEFAULT_DIRNAME)
        elif isinstance(directory, (str, os.PathLike)):
            judged_dir = optional_text_or_none(os.fspath(directory))
        else:
            judged_dir = None
        if judged_name is None or judged_ttl is None or not judged_dir \
                or "\x00" in judged_dir:
            raise ValueError("malformed lease backend config")
        self.name = judged_name
        self._dir = judged_dir
        try:
            os.makedirs(self._dir, exist_ok=True)
        except OSError as exc:
            raise _fail_closed(exc, "cannot create lease directory") from exc
        self._mutex = _OsMutex(self._dir, _safe_name(judged_name))
        self._store = _store_for(self._dir)
        self._default_ttl = judged_ttl

    def _view_from(self, row: Optional[Dict[str, Any]]) -> LeaseView:
        # lease-check-c: stored garbage row reads free, never held,
        # never crashes, caps never split per character.
        if not isinstance(row, dict):
            return LeaseView(self.name, None, None, None, None, None, 0, "free")
        epoch = fence_or_none(row.get("epoch"))
        holder = _judged_owner(row.get("holder"))
        token = fence_or_none(row.get("token"))
        acquired = epoch_seconds_or_none(row.get("acquired_at"))
        expires = epoch_seconds_or_none(row.get("expires_at"))
        released = epoch_seconds_or_none(row.get("released_at"))
        era = era_or_none(row.get("era"))
        raw_caps = row.get("granted_capabilities")
        caps = (capabilities_or_none(raw_caps)
                if isinstance(raw_caps, (list, tuple)) else None)
        garbage = (
            epoch is None or era == -1 or caps is None
            or (row.get("holder") not in (None, "") and holder is None)
            or (row.get("token") is not None
                and (token is None or token < 1))
            or (row.get("acquired_at") is not None and acquired is None)
            or (row.get("expires_at") is not None and expires is None)
            or (row.get("released_at") is not None and released is None))
        if garbage or not holder or token is None:
            state = "released" if released is not None and not garbage \
                else "free"
            return LeaseView(
                self.name, None, None, None, None,
                released if not garbage else None, epoch or 0, state)
        live = expires is not None and not epoch_expired(expires)
        return LeaseView(
            self.name,
            holder,
            FencingToken(token),
            acquired,
            expires,
            released,
            epoch,
            "held" if live else "expired",
            caps or (),
            era,
        )

    # --- DistributedLease ---
    def acquire(
        self,
        owner: str,
        ttl_sec: float = 30.0,
        granted_capabilities: Optional[Sequence[str]] = None,
        era: Optional[int] = None,
    ) -> Tuple[bool, Optional[FencingToken]]:
        owner, ttl, caps, era = _judged_acquire(
            owner, ttl_sec, granted_capabilities, era, self._default_ttl)

        def _attempt() -> Tuple[bool, Optional[FencingToken]]:
            with self._mutex.locked():
                row = self._store.read(self.name)
                now = time.time()
                if row and row["holder"] and (
                        row["token"] is None or row["era"] == -1
                        or row["granted_capabilities"] is None):
                    # lease-check-c: live-looking garbage row fails
                    # closed; never steal it by minting a new token.
                    if row["expires_at"] is not None and not epoch_expired(
                            row["expires_at"], now=now):
                        return False, None
                if row and row["holder"] and row["token"] is not None:
                    expires_at = row["expires_at"]
                    live = expires_at is not None and not epoch_expired(
                        expires_at, now=now)
                    if live and row["holder"] == owner and row["era"] == era:
                        # 同一持有者 + 同一纪元：续租，令牌不变。
                        self._store.write(
                            self.name, owner, row["token"], row["acquired_at"],
                            now + ttl, None, row["epoch"], era, caps,
                        )
                        return True, FencingToken(row["token"])
                    if live:
                        # 他人持有（或本持有者换了纪元）且未过期 —— 明确拒绝。
                        # 注意：绝不把现任令牌交给另一个 owner。
                        return False, None
                # 空闲 / 已释放 / 已过期 / 同持有者换纪元
                # → 铸一个**严格更大**的全局新令牌。
                new_token = self._store.next_global_token()
                self._store.write(
                    self.name, owner, new_token, now, now + ttl, None,
                    (row["epoch"] or 0) if row else 0, era, caps,
                )
                return True, FencingToken(new_token)

        return _with_retry(_attempt, f"acquire lease {self.name!r}")

    def validate(self, owner: str, token: FencingToken) -> bool:
        want = parse_token(token)
        owner = _judged_owner(owner)
        if want is None or owner is None:
            return False
        row = _with_retry(lambda: self._store.read(self.name), f"read lease {self.name!r}")
        if row is None or row["holder"] != owner:
            return False
        if row["token"] is None or row["token"] != int(want):
            return False
        if row["expires_at"] is None or epoch_expired(row["expires_at"]):
            return False
        return True

    def renew(self, owner: str, token: FencingToken, ttl_sec: float) -> Optional[FencingToken]:
        want = parse_token(token)
        owner = _judged_owner(owner)
        ttl = ttl_seconds_or_none(ttl_sec)
        if want is None or owner is None or ttl is None:
            return None

        def _attempt() -> Optional[FencingToken]:
            with self._mutex.locked():
                row = self._store.read(self.name)
                if row is None or row["holder"] != owner:
                    return None
                if row["token"] is None or row["token"] != int(want):
                    return None
                if row["expires_at"] is None or epoch_expired(row["expires_at"]):
                    return None  # 已过期：必须重新 acquire 拿更大的令牌
                now = time.time()
                self._store.write(
                    self.name, owner, row["token"], row["acquired_at"], now + ttl,
                    None, row["epoch"], row["era"], row["granted_capabilities"],
                )
                return want

        return _with_retry(_attempt, f"renew lease {self.name!r}")

    def release(self, owner: str, token: FencingToken) -> bool:
        """释放 —— **校验令牌**（lock.py:120 的直接修复）。

        * 持有者不对 / 令牌不对 → ``False``（**明确拒绝**，不是"锁竞争"）。
        * 锁竞争 / 瞬时 I/O → 内部重试；重试耗尽才抛
          :class:`CoordinationUnavailableError`。

        旧实现把这两种情况都返回 ``False``，调用方无从区分。
        """
        want = parse_token(token)
        owner = _judged_owner(owner)
        if want is None or owner is None:
            return False

        def _attempt() -> bool:
            with self._mutex.locked():
                row = self._store.read(self.name)
                if row is None or row["holder"] != owner:
                    return False
                if row["token"] is None or row["token"] != int(want):
                    return False
                self._store.write(
                    self.name, None, None, row["acquired_at"], None, time.time(),
                    row["epoch"], row["era"], row["granted_capabilities"],
                )
                return True

        return _with_retry(_attempt, f"release lease {self.name!r}")

    def consume(self, executor_id: str, token: FencingToken, correlation_id: str) -> None:
        """replay 去重委托给 SQLite 的 UNIQUE 约束（跨进程成立）。

        ``_store.consume`` 在重复消费时抛 ``ValueError``（由桥接转成
        :class:`ReplayDetectedError`）；后端故障抛
        :class:`CoordinationUnavailableError`。
        """
        want = parse_token(token)
        if want is None:
            raise ReplayDetectedError(
                "cannot consume an invalid token")
        correlation_id = id_or_none(correlation_id)
        if correlation_id is None:
            raise ValueError("correlation_id is required for replay detection")
        self._store.consume(self.name, int(want), correlation_id)

    def current(self) -> LeaseView:
        row = _with_retry(lambda: self._store.read(self.name), f"read lease {self.name!r}")
        return self._view_from(row)

    def current_epoch(self) -> int:
        row = _with_retry(lambda: self._store.read(self.name), f"read lease {self.name!r}")
        return (row["epoch"] or 0) if row else 0

    def force_new_era(self) -> int:
        def _attempt() -> int:
            with self._mutex.locked():
                return self._store.bump_epoch(self.name)

        return _with_retry(_attempt, f"force a new era on {self.name!r}")

    def count_live(self, prefix: Optional[str] = None, now: Optional[float] = None) -> int:
        return _with_retry(
            lambda: self._store.count_live(prefix, time.time() if now is None else now),
            "count live leases",
        )

    def close(self) -> None:
        return None


# =============================================================================
# 可选后端：Redis（真跨节点）—— Lua 已用 fakeredis(+lupa) 真跑过；真 redis 未验证
# =============================================================================


class RedisLease(_InjectedClientCloseMixin, DistributedLease):
    """基于 Redis 的跨节点租约。

    * 持有标记：``SET <lease> "<owner>|<token>|<era>" PX <ttl_ms>``。过期**由
      Redis 侧判定**，因此不需要两台机器时钟一致。
    * 单调令牌：``INCR`` 一个**全局**键。
    * 释放/续租/校验：全部走 **Lua compare-and-delete / compare-and-set**。

    .. note::
       **replay 去重（P1-2 修复点）**：``consume`` 用 :attr:`_CONSUME_LUA`
       （``SET ... NX PX``）把 (executor, token, correlation_id) 的"已消费"状态
       **持久化在 Redis**，因此跨节点重放检测真正成立 —— 两个不同进程/主机只要
       共享同一份 Redis 状态，节点 A 消费后节点 B 必然也检测到重放。旧实现里
       ``DistributedExecutorLease`` 对没有 ``_store`` 的后端（Redis 就是）静默
       退回进程内 ``set``，跨节点重放检测彻底失效；现已强制每个后端实现
       ``consume``。

       **Lua 的验证状态（如实）**：4 段 Lua + ``consume`` 已用 ``fakeredis`` +
       ``lupa``（真 Lua 解释器）执行验证过 —— 见
       ``TestRedisLuaScriptsActuallyExecute``。``fakeredis`` / ``lupa`` 现已声明进
       ``pyproject.toml`` 的 ``[project.optional-dependencies].tests``，CI 用
       ``pip install -e .[tests]`` 即可让这组**真正执行**（不再 skip）；
       ``TestRealRedisEndToEnd``（真 ``redis-server``）在本仓库环境仍 skip，除非
       127.0.0.1:6379 有服务。换句话说：Lua **逻辑**已被 fakeredis 真跑验证，
       **真 Redis 上的行为**仍只在有服务时验证。``redis`` 是延迟导入的。
    """

    DEFAULT_URL = "redis://localhost:6379/0"
    DEFAULT_PREFIX = "jarvis:lease:"

    #: KEYS[1]=lease, KEYS[2]=global token; ARGV[1]=owner, ARGV[2]=ttl_ms,
    #: ARGV[3]=era ("" if none), ARGV[4]=capabilities json
    _ACQUIRE_LUA = """
if redis.replicate_commands then redis.replicate_commands() end
local cur = redis.call('GET', KEYS[1])
if cur then
  local i = string.find(cur, '|', 1, true)
  if not i then return {0, '', 'malformed'} end
  local holder = string.sub(cur, 1, i - 1)
  local rest = string.sub(cur, i + 1)
  local j = string.find(rest, '|', 1, true)
  if not j then return {0, '', 'malformed'} end
  local tok = string.sub(rest, 1, j - 1)
  local era = string.sub(rest, j + 1)
  if holder ~= ARGV[1] then
    return {0, '', ''}
  end
  if era ~= ARGV[3] then
    return {0, '', 'era-changed'}
  end
  redis.call('SET', KEYS[1], cur, 'PX', tonumber(ARGV[2]))
  return {1, tok, 'renewed'}
end
local tok = redis.call('INCR', KEYS[2])
redis.call('SET', KEYS[1], ARGV[1] .. '|' .. tostring(tok) .. '|' .. ARGV[3],
           'PX', tonumber(ARGV[2]))
redis.call('SET', KEYS[1] .. ':caps', ARGV[4], 'PX', tonumber(ARGV[2]))
return {1, tostring(tok), 'acquired'}
"""

    #: KEYS[1]=lease; ARGV[1]=owner, ARGV[2]=token
    _RELEASE_LUA = """
local cur = redis.call('GET', KEYS[1])
if not cur then return 0 end
local i = string.find(cur, '|', 1, true)
if not i then return 0 end
local holder = string.sub(cur, 1, i - 1)
local rest = string.sub(cur, i + 1)
local j = string.find(rest, '|', 1, true)
if not j then return 0 end
if holder ~= ARGV[1] or string.sub(rest, 1, j - 1) ~= ARGV[2] then return 0 end
redis.call('DEL', KEYS[1])
return 1
"""

    #: KEYS[1]=lease; ARGV[1]=owner, ARGV[2]=token, ARGV[3]=ttl_ms
    _RENEW_LUA = """
local cur = redis.call('GET', KEYS[1])
if not cur then return 0 end
local i = string.find(cur, '|', 1, true)
if not i then return 0 end
local holder = string.sub(cur, 1, i - 1)
local rest = string.sub(cur, i + 1)
local j = string.find(rest, '|', 1, true)
if not j then return 0 end
if holder ~= ARGV[1] or string.sub(rest, 1, j - 1) ~= ARGV[2] then return 0 end
redis.call('SET', KEYS[1], cur, 'PX', tonumber(ARGV[3]))
return 1
"""

    #: KEYS[1]=lease; ARGV[1]=owner, ARGV[2]=token
    _VALIDATE_LUA = """
local cur = redis.call('GET', KEYS[1])
if not cur then return 0 end
local i = string.find(cur, '|', 1, true)
if not i then return 0 end
local holder = string.sub(cur, 1, i - 1)
local rest = string.sub(cur, i + 1)
local j = string.find(rest, '|', 1, true)
if not j then return 0 end
if holder ~= ARGV[1] or string.sub(rest, 1, j - 1) ~= ARGV[2] then return 0 end
return 1
"""

    #: KEYS[1]=consumed-key; ARGV[1]=value, ARGV[2]=ttl_ms。
    #: 原子 "set-if-not-exists + PX 过期"：首次消费返回 1，重复消费返回 0。
    #: 这是跨节点 replay 去重**真正持久化在 Redis** 的关键（见 ``consume``）。
    _CONSUME_LUA = """
local r = redis.call('SET', KEYS[1], ARGV[1], 'NX', 'PX', tonumber(ARGV[2]))
if r then return 1 else return 0 end
"""

    #: consumed（已消费 correlation_id）记录的存活时间（ms）。
    #: 仓库既有 SqliteExecutorLease 是永久保留；Redis 版为不无限膨胀给一个长 TTL。
    #: 必须 ≥ 任何真实重放窗口；24h 足够，replay 检测语义不变。
    _CONSUME_TTL_MS = 24 * 60 * 60 * 1000

    def __init__(
        self,
        name: str = DEFAULT_LEASE_NAME,
        url: Optional[str] = None,
        client: Any = None,
        prefix: str = DEFAULT_PREFIX,
        connect_timeout: float = 2.0,
    ) -> None:
        judged_name, judged_prefix, judged_timeout = \
            _judged_backend_config(name, prefix, connect_timeout)
        # redis-check: only redis/rediss/unix URLs; garbage/file
        # URLs never reach from_url, errors never echo the DSN.
        judged_url = (redis_url_or_none(url)
                      if url not in (None, "") else self.DEFAULT_URL)
        if not judged_url:
            raise ValueError("malformed lease backend config")
        self.name = judged_name
        self._url = judged_url
        self._prefix = judged_prefix
        self._connect_timeout = judged_timeout
        self._lease_key = f"{judged_prefix}{judged_name}"
        self._caps_key = f"{judged_prefix}{judged_name}:caps"
        # 令牌计数器是**全局**的（不按 name 分），否则令牌不再全局单调。
        self._token_key = f"{judged_prefix}__global_token__"
        self._epoch_key = f"{judged_prefix}{judged_name}:epoch"
        self._client = client
        self._injected_client = client is not None
        self._connected = False

    def connect(self) -> None:
        if self._client is None:
            try:
                import redis  # 延迟导入：默认 file 路径不需要 redis-py
            except ImportError as exc:
                raise CoordinationUnavailableError(
                    "redis coordination backend needs redis-py: pip install 'redis>=5.0.0'"
                ) from exc
            self._client = redis.Redis.from_url(
                self._url, socket_connect_timeout=self._connect_timeout
            )
        try:
            pong = self._client.ping()
        except Exception as exc:  # noqa: BLE001
            raise CoordinationUnavailableError(
                "cannot reach Redis coordination backend "
                f"({redacted_redis_url(self._url)}): "
                f"{type(exc).__name__}"
            ) from exc
        if not redis_ping_ok(pong):
            raise CoordinationUnavailableError("Redis coordination backend ping failed")
        self._connected = True

    @property
    def _client_or_raise(self) -> Any:
        return self._require_client("Redis")

    def _run(self, script: str, keys: List[str], args: List[Any]):
        client = self._client_or_raise
        try:
            return client.eval(script, len(keys), *keys, *args)
        except Exception as exc:  # noqa: BLE001 - 后端不可达必须 fail-closed
            raise CoordinationUnavailableError(
                f"Redis coordination command failed: {type(exc).__name__}"
            ) from exc

    def _get(self, key: str):
        client = self._client_or_raise
        try:
            return client.get(key)
        except Exception as exc:  # noqa: BLE001
            raise CoordinationUnavailableError(
                f"Redis coordination read failed: {type(exc).__name__}"
            ) from exc

    @staticmethod
    def _check_owner(owner: str) -> None:
        # 编程/配置错误 → ValueError（响亮）。
        if not owner:
            raise ValueError("owner must be a non-empty string")
        if "|" in owner:
            raise ValueError("owner must not contain '|' (lease encoding separator)")

    def acquire(
        self,
        owner: str,
        ttl_sec: float = 30.0,
        granted_capabilities: Optional[Sequence[str]] = None,
        era: Optional[int] = None,
    ) -> Tuple[bool, Optional[FencingToken]]:
        owner, ttl, caps, era = _judged_acquire(
            owner, ttl_sec, granted_capabilities, era, 30.0)
        ttl_ms = max(1, int(ttl * 1000.0))
        result = self._run(
            self._ACQUIRE_LUA,
            [self._lease_key, self._token_key],
            [owner, ttl_ms, "" if era is None else str(era),
             json.dumps(list(caps))],
        )
        judged = redis_acquire_result_or_none(result)
        if judged is None:
            raise CoordinationUnavailableError(
                "Redis coordination acquire reply malformed")
        ok, token = judged
        return (True, FencingToken(token)) if ok else (False, None)

    def validate(self, owner: str, token: FencingToken) -> bool:
        want = parse_token(token)
        owner = _judged_owner(owner)
        if want is None or owner is None:
            return False
        result = self._run(self._VALIDATE_LUA, [self._lease_key], [owner, str(int(want))])
        judged = redis_flag_or_none(result)
        if judged is None:
            raise CoordinationUnavailableError(
                "Redis coordination validate reply malformed")
        return judged

    def renew(self, owner: str, token: FencingToken, ttl_sec: float) -> Optional[FencingToken]:
        want = parse_token(token)
        owner = _judged_owner(owner)
        ttl = ttl_seconds_or_none(ttl_sec)
        if want is None or owner is None or ttl is None:
            return None
        ttl_ms = max(1, int(ttl * 1000.0))
        result = self._run(self._RENEW_LUA, [self._lease_key], [owner, str(int(want)), ttl_ms])
        judged = redis_flag_or_none(result)
        if judged is None:
            raise CoordinationUnavailableError(
                "Redis coordination renew reply malformed")
        return want if judged else None

    def release(self, owner: str, token: FencingToken) -> bool:
        want = parse_token(token)
        owner = _judged_owner(owner)
        if want is None or owner is None:
            return False
        result = self._run(self._RELEASE_LUA, [self._lease_key], [owner, str(int(want))])
        judged = redis_flag_or_none(result)
        if judged is None:
            raise CoordinationUnavailableError(
                "Redis coordination release reply malformed")
        return judged

    def consume(self, executor_id: str, token: FencingToken, correlation_id: str) -> None:
        """跨节点 replay 去重：**持久化在 Redis**，两个节点共享同一份状态。

        用 :attr:`_CONSUME_LUA` 原子地 ``SET ... NX PX`` 占用这条
        ``(executor, token, correlation_id)``；"已占用" ⇒ 重放。

        * 重放 ⇒ 抛 :class:`ValueError`（由桥接转成 :class:`ReplayDetectedError`）。
        * 后端不可达 ⇒ :meth:`_run` 抛 :class:`CoordinationUnavailableError`
          （fail-closed，绝不静默放行重放）。

        .. note::
            这是修掉「Redis 后端 replay 检测退化成进程内内存 set」的关键。旧实现
            里 ``DistributedExecutorLease._consume_token`` 对**没有** ``_store`` 的
            后端（Redis 就是）静默回退到进程内 ``_consumed`` set，导致两个 Redis
            节点各记各的、跨节点重放检测彻底失效。现在每个后端都必须实现
            ``consume``（见 :meth:`FileLockLease.consume`）。
        """
        want = parse_token(token)
        if want is None:
            raise ReplayDetectedError(
                "cannot consume an invalid token")
        correlation_id = id_or_none(correlation_id)
        if correlation_id is None:
            raise ValueError("correlation_id is required for replay detection")
        key = f"{self._prefix}consumed:{self.name}:{int(want)}:{correlation_id}"
        try:
            result = self._run(self._CONSUME_LUA, [key], ["1", self._CONSUME_TTL_MS])
        except CoordinationUnavailableError:
            # 透传：桥接的 _guarded 会再包成 ExecutorFenceBackendError（deny）。
            raise
        judged = redis_flag_or_none(result)
        if judged is None:
            raise CoordinationUnavailableError(
                "Redis coordination consume reply malformed")
        if not judged:
            raise ValueError("already consumed")

    def current(self) -> LeaseView:
        # redis-check: stored rows are backend-controlled; garbage
        # epoch/era/caps/holder/pttl never crash or ride, a poison
        # row reads free (never held).
        raw = self._get(self._lease_key)
        epoch_raw = self._get(self._epoch_key)
        epoch = (0 if epoch_raw is None
                 else redis_counter_or_none(epoch_raw))
        caps_raw = self._get(self._caps_key)
        caps = (() if caps_raw is None
                else redis_capabilities_or_none(caps_raw))
        free = LeaseView(self.name, None, None, None, None, None,
                         epoch or 0, "free")
        if epoch is None or caps is None:
            return free
        text = redis_text_or_none(raw, 8192)
        if not text:
            return free
        parts = text.split("|", 2)
        if len(parts) < 3:
            return free
        holder = redis_holder_or_none(parts[0])
        token = redis_counter_or_none(parts[1], low=1)
        era = (None if parts[2] == ""
               else redis_counter_or_none(parts[2]))
        if holder is None or token is None or (
                parts[2] != "" and era is None):
            return free
        client = self._client_or_raise
        try:
            pttl = redis_counter_or_none(client.pttl(self._lease_key),
                                         low=-2)
        except Exception:  # noqa: BLE001
            pttl = None
        # pttl beyond a year is garbage, not a lease expiry.
        expires_at = (time.time() + pttl / 1000.0
                      if pttl is not None and 0 <= pttl <= 366 * 86400_000
                      else None)
        return LeaseView(
            self.name, holder, FencingToken(token), None, expires_at,
            None, epoch, "held", caps, era,
        )

    def current_epoch(self) -> int:
        raw = self._get(self._epoch_key)
        if raw is None:
            return 0
        judged = redis_counter_or_none(raw)
        if judged is None:
            raise CoordinationUnavailableError(
                "Redis coordination epoch malformed")
        return judged

    def force_new_era(self) -> int:
        client = self._client_or_raise
        try:
            raw = client.incr(self._epoch_key)
        except Exception as exc:  # noqa: BLE001
            raise CoordinationUnavailableError(
                f"Redis coordination epoch bump failed: {type(exc).__name__}"
            ) from exc
        judged = redis_counter_or_none(raw, low=1)
        if judged is None:
            raise CoordinationUnavailableError(
                "Redis coordination epoch bump reply malformed")
        return judged

    def count_live(self, prefix: Optional[str] = None, now: Optional[float] = None) -> int:
        """按前缀扫描仍存在的租约键。

        Redis 没有"按前缀计数"的原语，只能 SCAN + GET，因此是 O(N) 且**不是原子
        快照**。依赖它的 ``max_executors`` 上限请知悉这一点。
        """
        client = self._client_or_raise
        # redis-check: prefix is literal text, never a glob; the
        # scan is bounded and only exact prefixed keys count.
        if prefix is not None and id_or_none(prefix) is None:
            raise CoordinationUnavailableError(
                "Redis coordination scan prefix malformed")
        literal = f"{self._prefix}{prefix or ''}"
        pattern = redis_glob_literal(literal) + "*"
        try:
            live = 0
            scanned = 0
            for key in client.scan_iter(match=pattern, count=200):
                scanned += 1
                if scanned > MAX_REDIS_SCAN_KEYS:
                    raise CoordinationUnavailableError(
                        "Redis coordination scan too large")
                raw_key = redis_text_or_none(key, 8192)
                if raw_key is None or not raw_key.startswith(literal):
                    continue
                if raw_key.endswith(":caps") or raw_key.endswith(":epoch"):
                    continue
                if raw_key == self._token_key:
                    continue
                if raw_key.startswith(f"{self._prefix}consumed:"):
                    continue
                if client.get(key):
                    live += 1
            return live
        except CoordinationUnavailableError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise CoordinationUnavailableError(
                f"Redis coordination scan failed: {type(exc).__name__}"
            ) from exc

# =============================================================================
# 可选后端：Etcd（与 RedisLease 并列的第三个真实跨节点后端）
# =============================================================================

#: EtcdLease 需要的**最少** KV 操作面。生产用 :class:`_EtcdHttpAdapter` 直连
#: etcd v3 的 HTTP/JSON gateway（与服务端同一个客户端端口）；测试用内存假后端
#: （见 ``tests/distribution/test_coordination.py`` 的 ``_FakeEtcdClient``）实现
#: 同一面，因此"etcd 路径"可在**无 live etcd** 的环境下被真执行验证（与 fakeredis
#: 同理）。
#:
#: 关键不变量（与 RedisLease 完全一致）：
#: * 租约键的"存活"由 etcd 的**租约 TTL** 判定 —— 不需要两台机器时钟一致。
#: * ``consume`` 用 **compare-and-put（事务）** 把 ``(executor, token,
#:   correlation_id)`` 的"已消费"状态持久化进 etcd：首次 ``put-if-absent`` 成功，
#:   重复 put 被事务拒绝 ⇒ 跨节点重放检测真正成立。
#: * 后端不可达 ⇒ :class:`CoordinationUnavailableError`（fail-closed，绝不静默放行）。


class _EtcdContention(Exception):
    """内部信号：etcd 事务（cas）因并发竞争失败，需要重试。

    **不是**确定性拒绝（拒绝是 ``(False, None)`` / ``None`` / ``False``）；它只是
    "这一轮 CAS 没抢到，再试一次就好"。与 :class:`_LockContended` 同构。
    """


class _EtcdHttpAdapter:
    """etcd v3 HTTP/JSON gateway（``/v3/*``）上的极简 KV 适配器。

    **为什么不用 etcd3**：etcd3 0.12.0 自带 protoc 3.x 生成的 ``*_pb2.py``，在
    protobuf>=4（本仓 CI 解析到 6.33.6）上一 import 就抛 ``TypeError: Descriptors
    cannot be created directly``。官方给的三条出路都会伤到别处：降级 protobuf
    与 opentelemetry-proto 的运行期要求冲突；纯 Python 实现会让全进程的 protobuf
    变慢；etcd3 已停止维护、也没有重新生成的存根。而 etcd **服务器本身**在客户端
    端口（2379）同时提供 gRPC 与 HTTP/JSON gateway，走后者就完全不需要
    protobuf / grpcio / etcd3 这三个包。

    任何方法在后端不可用时都抛 :class:`CoordinationUnavailableError`（不抛裸
    ``ConnectionError``）；EtcdLease 由此把一切后端故障翻译成 fail-closed。
    键值在本地按 bytes 处理，base64 编码只在网关这一层发生。
    """

    def __init__(self, base_url: str, connect_timeout: float = 2.0) -> None:
        # etcd-check: file:/userinfo/garbage base URLs and NaN
        # timeouts never reach the httpx client.
        judged_url = etcd_base_url_or_none(base_url)
        judged_timeout = connect_timeout_or_none(connect_timeout)
        if judged_url is None or judged_timeout is None:
            raise ValueError("malformed etcd gateway config")
        self._base_url = judged_url + "/v3"
        self._connect_timeout = max(0.1, judged_timeout)
        # httpx 单出口长连接池（旧 requests.Session 等价：跟随重定向、
        # 连接复用）；httpx 已声明在 pyproject dependencies。
        self._client = None
        self._leases: Dict[int, Any] = {}

    def _require_client(self):
        # close 后重开：懒重建 httpx client，绝不在已关 client 上发请求。
        if self._client is None:
            self._client = httpx_client(
                timeout=self._connect_timeout, follow_redirects=True
            )
        return self._client

    # -- 编码 / 请求 helpers ------------------------------------------------
    @staticmethod
    def _key_bytes(key: Any) -> bytes:
        judged = etcd_key_or_none(key)
        if judged is None:
            raise CoordinationUnavailableError("etcd key malformed")
        return judged.encode("utf-8")

    @staticmethod
    def _value_bytes(value: Any) -> bytes:
        judged = etcd_value_or_none(value)
        if judged is None:
            raise CoordinationUnavailableError("etcd value malformed")
        return judged

    @staticmethod
    def _enc(data: bytes) -> str:
        return base64.b64encode(data).decode("ascii")

    @staticmethod
    def _prefix_end(prefix: bytes) -> bytes:
        """前缀扫描的 range_end：把最后一个非 0xFF 字节 +1（与 etcd 自身一致）。"""
        end = bytearray(prefix)
        while end:
            if end[-1] < 0xFF:
                end[-1] += 1
                return bytes(end)
            end.pop()
        return b"\x00"

    def _post(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            resp = self._require_client().post(
                self._base_url + path, json=payload, timeout=self._connect_timeout
            )
            status = resp.status_code
            if type(status) is not int or status >= 400:
                # etcd-check: response text/exception text never
                # echoes (secret can ride); type/status only.
                raise ConnectionError(
                    f"HTTP {status if type(status) is int else 'garbage'}")
            data = resp.json()
        except CoordinationUnavailableError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise CoordinationUnavailableError(
                f"etcd {path} failed: {type(exc).__name__}"
            ) from exc
        if type(data) is not dict:
            raise CoordinationUnavailableError(
                f"etcd {path} returned a non-object JSON body"
            )
        # etcd-check-c: an error envelope at HTTP 200 read as
        # empty range / fake put-delete-ping success.
        if etcd_reply_or_none(data) is None:
            raise CoordinationUnavailableError(
                f"etcd {path} returned an error envelope")
        return data

    def ping(self) -> bool:
        try:
            data = self._post(
                "/kv/range", {"key": self._enc(b"__jarvis_ping__")})
        except CoordinationUnavailableError:
            return False
        return etcd_reply_or_none(data) is not None

    def get(self, key: str) -> Optional[bytes]:
        judged_key = etcd_key_or_none(key)
        if judged_key is None:
            raise CoordinationUnavailableError("etcd key malformed")
        data = self._post("/kv/range",
                          {"key": self._enc(judged_key.encode())})
        kvs = etcd_kvs_or_none(data)
        if kvs is None or len(kvs) > 1 or (
                kvs and kvs[0][0] != judged_key):
            raise CoordinationUnavailableError(
                "etcd range returned invalid kvs")
        return kvs[0][1] if kvs else None

    def version(self, key: str) -> int:
        data = self._post("/kv/range",
                          {"key": self._enc(self._key_bytes(key))})
        # version-check-c: 垃圾响应形状/version 绝不 int() 强转
        # 崩或回吐原文；etcd-check-b: 别家键/多行读成本键
        # version，CAS 拿外国计数器判定。判定归 lease 权威。
        judged = etcd_version_or_none(data, key)
        if judged is None:
            raise CoordinationUnavailableError(
                "etcd range returned invalid version")
        return judged

    def grant_ttl(self, ttl_sec: float) -> int:
        # grant-check-b: garbage TTL/ID fail closed as backend
        # unavailable; never coerce into a live lease, never
        # crash raw on a garbage gateway response.
        judged_ttl = lease_grant_ttl_or_none(ttl_sec)
        if judged_ttl is None:
            raise CoordinationUnavailableError(
                "etcd lease grant TTL invalid")
        data = self._post("/lease/grant", {"TTL": judged_ttl})
        # etcd-check-c: error envelope / shadow id beside ID.
        if etcd_reply_or_none(
                data, shadow_exact=("ID", "TTL", "header")) is None:
            raise CoordinationUnavailableError(
                "etcd lease grant returned an error envelope")
        lease_id = lease_grant_id_or_none(data.get("ID"))
        if lease_id is None:
            raise CoordinationUnavailableError(
                "etcd lease grant returned no valid ID")
        self._leases[lease_id] = True
        return lease_id

    def put(self, key: str, value: bytes, lease_id: Optional[int] = None) -> None:
        payload: Dict[str, Any] = {
            "key": self._enc(self._key_bytes(key)),
            "value": self._enc(self._value_bytes(value)),
        }
        if lease_id is not None:
            judged_lease = lease_grant_id_or_none(lease_id)
            if judged_lease is None:
                raise CoordinationUnavailableError(
                    "etcd put lease id invalid")
            payload["lease"] = str(judged_lease)
        if etcd_reply_or_none(
                self._post("/kv/put", payload)) is None:
            raise CoordinationUnavailableError(
                "etcd put returned an error envelope")

    def delete(self, key: str) -> None:
        if etcd_reply_or_none(self._post(
                "/kv/deleterange",
                {"key": self._enc(self._key_bytes(key))})) is None:
            raise CoordinationUnavailableError(
                "etcd delete returned an error envelope")

    def _cas(
        self, key: str, expected_version: int, value: bytes,
        lease_id: Optional[int] = None,
    ) -> bool:
        """compare-on-version + success-put 事务；返回 etcd 的 ``succeeded``。"""
        # version-check-c: expected/lease 垃圾（True/1.9 截断成 1）
        # 绝不强转发送；succeeded 只认真 bool，假值串不读成功。
        judged_expected = judged_counter_version(expected_version)
        if judged_expected is None:
            raise CoordinationUnavailableError(
                "etcd cas expected version invalid")
        k = self._enc(self._key_bytes(key))
        put_req: Dict[str, Any] = {
            "key": k, "value": self._enc(self._value_bytes(value))}
        if lease_id is not None:
            judged_lease = lease_grant_id_or_none(lease_id)
            if judged_lease is None:
                raise CoordinationUnavailableError(
                    "etcd cas lease id invalid")
            put_req["lease"] = str(judged_lease)
        data = self._post("/kv/txn", {
            "compare": [{
                "key": k,
                "target": "VERSION",
                "result": "EQUAL",
                "version": str(judged_expected),
            }],
            "success": [{"request_put": put_req}],
        })
        # proto3 JSON omits false: a failed CAS arrives with no
        # "succeeded" key at all (real etcd), while garbage
        # shapes still fail closed below.
        # etcd-check-c: error envelope / shadow Succeeded.
        if etcd_reply_or_none(data, shadow_exact=(
                "succeeded", "header", "responses")) is None:
            raise CoordinationUnavailableError(
                "etcd txn returned an error envelope")
        succeeded = data.get("succeeded", False)
        if type(succeeded) is not bool:
            raise CoordinationUnavailableError(
                "etcd txn returned invalid succeeded")
        return succeeded

    def cas_version(
        self, key: str, expected_version: int, value: bytes,
        lease_id: Optional[int] = None,
    ) -> bool:
        return self._cas(key, expected_version, value, lease_id)

    def cas_absent(self, key: str, value: bytes, lease_id: Optional[int] = None) -> bool:
        return self._cas(key, 0, value, lease_id)

    def get_prefix(self, prefix: str) -> Dict[str, bytes]:
        judged_prefix = etcd_key_or_none(prefix)
        if judged_prefix is None:
            raise CoordinationUnavailableError("etcd key malformed")
        key = judged_prefix.encode("utf-8")
        data = self._post("/kv/range", {
            "key": self._enc(key),
            "range_end": self._enc(self._prefix_end(key)),
        })
        kvs = etcd_kvs_or_none(data)
        if kvs is None:
            raise CoordinationUnavailableError(
                "etcd range returned invalid kvs")
        # Only exact prefixed keys count; a gateway returning
        # out-of-prefix rows must not inflate count_live.
        return {k: v for k, v in kvs if k.startswith(judged_prefix)}

    def close(self) -> None:
        for lease_id in list(self._leases):
            judged_id = lease_grant_id_or_none(lease_id)
            if judged_id is None:
                continue
            try:
                self._post("/lease/revoke", {"ID": str(judged_id)})
            except CoordinationUnavailableError:
                pass  # 关停时的 best-effort：租约本来就会在 TTL 后自行过期
        self._leases.clear()
        client, self._client = self._client, None
        if client is not None:
            try:
                client.close()
            except Exception:  # noqa: BLE001
                pass


class EtcdLease(_InjectedClientCloseMixin, DistributedLease):
    """基于 etcd 的跨节点租约（与 RedisLease 并列的第三个真实后端）。

    * 持有标记：``<prefix><name>`` 的值 ``"<owner>|<token>|<era>|<caps_json>"``，
      绑定一个 etcd **租约**实现 TTL —— 过期由 etcd 侧判定，不需要两台机器时钟一致。
    * 单调令牌：一个**全局**计数器键，用 ``cas_version`` 事务原子自增。
    * replay 去重：``consume`` 用 ``cas_absent`` 事务把
      ``(executor, token, correlation_id)`` 持久化进 etcd（带 24h TTL），两个节点
      共享同一份 etcd 状态即可跨节点检测重放。

    与 RedisLease 完全相同的 fail-closed 纪律：后端不可达 ⇒
    :class:`CoordinationUnavailableError`，绝不静默降级或放行重放。

    .. note::
       etcd 走的是 ``etcd3`` 之外的路径：:class:`_EtcdHttpAdapter` 直接用
       httpx 单出口调 etcd v3 的 HTTP/JSON gateway，因此**不引入 protobuf /
       grpcio**，也就不存在 ``etcd3`` 那份旧 protoc 存根与 protobuf>=4 的冲突。
       ``get_distributed_lease(backend="etcd")`` 在 etcd 不可达时抛
       :class:`CoordinationUnavailableError`（而不是崩溃）。etcd 逻辑**已用内存
       假后端真跑验证**（见 ``tests/distribution/test_coordination.py`` 的
       ``TestEtcdLeaseWiring`` 等）；装了 live etcd 的环境里
       :class:`TestRealEtcdEndToEnd` 会再真跑一遍事务语义。
    """

    DEFAULT_ENDPOINTS = ("localhost:2379",)
    DEFAULT_PREFIX = "jarvis:lease:"

    #: 已消费 correlation_id 记录的存活时间（秒）。仓库既有实现是永久保留；
    #: etcd 版为不无限膨胀给一个长 TTL（必须 ≥ 任何真实重放窗口；24h 足够）。
    _CONSUME_TTL_SEC = 24 * 60 * 60

    def __init__(
        self,
        name: str = DEFAULT_LEASE_NAME,
        endpoints: Optional[Sequence[str]] = None,
        client: Any = None,
        prefix: str = DEFAULT_PREFIX,
        connect_timeout: float = 2.0,
    ) -> None:
        judged_name, judged_prefix, judged_timeout = \
            _judged_backend_config(name, prefix, connect_timeout)
        judged_endpoints = (endpoint_list_or_none(endpoints)
                            if endpoints else list(self.DEFAULT_ENDPOINTS))
        if judged_endpoints is None or any(
                etcd_endpoint_or_none(ep) is None
                for ep in judged_endpoints):
            raise ValueError("malformed lease backend config")
        self.name = judged_name
        self._endpoints = judged_endpoints
        self._prefix = judged_prefix
        self._connect_timeout = judged_timeout
        self._lease_key = f"{judged_prefix}{judged_name}"
        self._caps_key = f"{judged_prefix}{judged_name}:caps"
        self._epoch_key = f"{judged_prefix}{judged_name}:epoch"
        self._token_key = f"{judged_prefix}__global_token__"
        # 已是实现了极简 KV 面的对象（真实 _EtcdHttpAdapter 或测试假后端）。
        self._client = client
        self._injected_client = client is not None
        self._connected = False

    def connect(self) -> None:
        if self._client is None:
            host, port = etcd_endpoint_or_none(
                self._endpoints[0]) if self._endpoints else (
                "localhost", 2379)
            # 直连同一端口上的 HTTP/JSON gateway：不需要 etcd3 / protobuf / grpcio。
            self._client = _EtcdHttpAdapter(
                f"http://{host}:{port}", connect_timeout=self._connect_timeout
            )
        # 无论注入还是新建，都先 ping 确认后端可达（不可达 ⇒ fail-closed）。
        # etcd-check: only a real True ping connects ("false" is
        # garbage); exception text/endpoints never echo.
        try:
            pong = self._client.ping()
        except Exception as exc:  # noqa: BLE001
            raise CoordinationUnavailableError(
                "etcd coordination backend is unreachable: "
                f"{type(exc).__name__}") from exc
        if etcd_flag_or_none(pong) is not True:
            raise CoordinationUnavailableError(
                "etcd coordination backend is unreachable"
            )
        self._connected = True

    @property
    def _kv(self):
        return self._require_client("etcd")

    def _run(self, fn, what: str):
        try:
            return fn()
        except (CoordinationUnavailableError, ValueError, ReplayDetectedError, _EtcdContention):
            raise
        except Exception as exc:  # noqa: BLE001
            # etcd-check: exception text never echoes (secret ride).
            raise CoordinationUnavailableError(
                f"etcd coordination {what} failed: {type(exc).__name__}"
            ) from exc

    @staticmethod
    def _parse(raw: Any):
        # etcd-check: judged row (holder, token, era, caps) or
        # None; garbage stock never crashes int()/json.loads and
        # secret/bidi holder/caps never ride into LeaseView.
        return etcd_row_or_none(raw)

    def _cas_flag(self, result: Any) -> bool:
        judged = etcd_flag_or_none(result)
        if judged is None:
            raise CoordinationUnavailableError(
                "etcd coordination cas reply malformed")
        return judged

    def _grant(self, ttl: int) -> int:
        judged = lease_grant_id_or_none(self._kv.grant_ttl(ttl))
        if judged is None:
            raise CoordinationUnavailableError(
                "etcd coordination grant reply malformed")
        return judged

    def _version(self, key: str) -> int:
        judged = judged_counter_version(self._kv.version(key))
        if judged is None:
            raise CoordinationUnavailableError(
                "etcd coordination version reply malformed")
        return judged

    def _counter(self, raw: Any) -> int:
        judged = 0 if raw is None else etcd_counter_or_none(raw)
        if judged is None:
            raise CoordinationUnavailableError(
                "etcd coordination counter malformed")
        return judged

    def _next_global_token(self) -> int:
        for attempt in range(_RETRY_ATTEMPTS):
            ver = self._version(self._token_key)
            expected = self._counter(self._kv.get(self._token_key))
            if expected >= 2 ** 63 - 1:
                raise CoordinationUnavailableError(
                    "etcd: global token exhausted")
            if self._cas_flag(self._kv.cas_version(
                    self._token_key, ver, str(expected + 1).encode())):
                return expected + 1
            _backoff_sleep(attempt)
        raise CoordinationUnavailableError(
            "etcd: cannot allocate a global token (contention)"
        )

    def acquire(
        self,
        owner: str,
        ttl_sec: float = 30.0,
        granted_capabilities: Optional[Sequence[str]] = None,
        era: Optional[int] = None,
    ) -> Tuple[bool, Optional[FencingToken]]:
        owner, judged_ttl, judged_caps, era = _judged_acquire(
            owner, ttl_sec, granted_capabilities, era, 30.0)
        ttl = max(1, int(judged_ttl))
        era_s = "" if era is None else str(era)
        caps = json.dumps(list(judged_caps))

        for attempt in range(_RETRY_ATTEMPTS):
            def _attempt() -> Optional[Tuple[bool, Optional[FencingToken]]]:
                lease_id = self._grant(ttl)
                cur = self._kv.get(self._lease_key)
                ver = self._version(self._lease_key)
                if cur is not None:
                    parsed = self._parse(cur)
                    if parsed is None:
                        return (False, None)
                    holder, tok, cur_era, cur_caps = parsed
                    if holder == owner and cur_era == era:
                        newval = (f"{owner}|{tok}|{era_s}|"
                                  f"{json.dumps(list(cur_caps))}")
                        if self._cas_flag(self._kv.cas_version(
                                self._lease_key, ver,
                                newval.encode(), lease_id)):
                            return (True, FencingToken(tok))
                        raise _EtcdContention()  # 竞争，外层重试
                    return (False, None)
                token = self._next_global_token()
                newval = f"{owner}|{token}|{era_s}|{caps}"
                if self._cas_flag(self._kv.cas_version(
                        self._lease_key, ver, newval.encode(), lease_id)):
                    return (True, FencingToken(token))
                raise _EtcdContention()

            try:
                result = self._run(_attempt, "acquire")
            except _EtcdContention:
                _backoff_sleep(attempt)
                continue
            if result is not None:
                return result
            _backoff_sleep(attempt)
        raise CoordinationUnavailableError(
            "etcd: acquire gave up after contention budget"
        )

    def validate(self, owner: str, token: FencingToken) -> bool:
        want = parse_token(token)
        owner = _judged_owner(owner)
        if want is None or owner is None:
            return False
        cur = self._run(lambda: self._kv.get(self._lease_key), "validate")
        if cur is None:
            return False
        parsed = self._parse(cur)
        if parsed is None:
            return False
        holder, tok, _era, _caps = parsed
        return holder == owner and tok == int(want)

    def renew(
        self, owner: str, token: FencingToken, ttl_sec: float
    ) -> Optional[FencingToken]:
        want = parse_token(token)
        owner = _judged_owner(owner)
        judged_ttl = ttl_seconds_or_none(ttl_sec)
        if want is None or owner is None or judged_ttl is None:
            return None
        ttl = max(1, int(judged_ttl))

        for attempt in range(_RETRY_ATTEMPTS):
            def _attempt() -> Optional[FencingToken]:
                cur = self._kv.get(self._lease_key)
                ver = self._version(self._lease_key)
                if cur is None:
                    return None  # 确定性拒绝：无租约
                parsed = self._parse(cur)
                if parsed is None:
                    return None
                holder, tok, _era, _caps = parsed
                if holder != owner or tok != int(want):
                    return None  # 确定性拒绝：owner/token 不匹配
                lease_id = self._grant(ttl)
                if self._cas_flag(self._kv.cas_version(
                        self._lease_key, ver,
                        cur if type(cur) is bytes else cur.encode(),
                        lease_id)):
                    return want
                raise _EtcdContention()  # 竞争，外层重试

            try:
                result = self._run(_attempt, "renew")
            except _EtcdContention:
                _backoff_sleep(attempt)
                continue
            return result  # FencingToken 或 None（确定性拒绝）
        raise CoordinationUnavailableError("etcd: renew gave up after contention budget")

    def release(self, owner: str, token: FencingToken) -> bool:
        want = parse_token(token)
        owner = _judged_owner(owner)
        if want is None or owner is None:
            return False

        def _attempt() -> bool:
            cur = self._kv.get(self._lease_key)
            if cur is None:
                return False
            parsed = self._parse(cur)
            if parsed is None:
                return False
            holder, tok, _era, _caps = parsed
            if holder != owner or tok != int(want):
                return False
            self._kv.delete(self._lease_key)
            return True

        return bool(self._run(_attempt, "release"))

    def consume(self, executor_id: str, token: FencingToken, correlation_id: str) -> None:
        """跨节点 replay 去重：持久化进 etcd，两个节点共享同一份状态。

        用 ``cas_absent`` 事务原子地占用这条 ``(executor, token, correlation_id)``；
        "已占用" ⇒ 重放。后端不可达 ⇒ :class:`CoordinationUnavailableError`
        （fail-closed，绝不静默放行重放）。
        """
        want = parse_token(token)
        if want is None:
            raise ReplayDetectedError(
                "cannot consume an invalid token")
        correlation_id = id_or_none(correlation_id)
        if correlation_id is None:
            raise ValueError("correlation_id is required for replay detection")
        key = f"{self._prefix}consumed:{self.name}:{int(want)}:{correlation_id}"

        def _attempt() -> None:
            lease_id = self._grant(self._CONSUME_TTL_SEC)
            ok = self._cas_flag(self._kv.cas_absent(key, b"1", lease_id))
            if not ok:
                raise ValueError("already consumed")

        self._run(_attempt, "consume")

    def current(self) -> LeaseView:
        raw = self._run(lambda: self._kv.get(self._lease_key), "current")
        try:
            epoch = self.current_epoch()
        except CoordinationUnavailableError:
            # Garbage epoch stock: poison row reads free (redis
            # parity), never held, never a bare crash.
            return LeaseView(self.name, None, None, None, None, None,
                             0, "free", (), None)
        free = LeaseView(self.name, None, None, None, None, None,
                         epoch, "free", (), None)
        parsed = self._parse(raw) if raw is not None else None
        if parsed is None:
            return free
        holder, tok, era, caps = parsed
        return LeaseView(
            self.name, holder, FencingToken(tok), None, None, None,
            epoch, "held", caps, era,
        )

    def current_epoch(self) -> int:
        raw = self._run(lambda: self._kv.get(self._epoch_key),
                        "current_epoch")
        return self._counter(raw)

    def force_new_era(self) -> int:
        def _attempt_all() -> int:
            for attempt in range(_RETRY_ATTEMPTS):
                ver = self._version(self._epoch_key)
                expected = self._counter(self._kv.get(self._epoch_key))
                if expected >= 2 ** 63 - 1:
                    raise CoordinationUnavailableError(
                        "etcd: epoch exhausted")
                if self._cas_flag(self._kv.cas_version(
                        self._epoch_key, ver,
                        str(expected + 1).encode())):
                    return expected + 1
                _backoff_sleep(attempt)
            raise CoordinationUnavailableError(
                "etcd: force_new_era gave up after contention budget"
            )

        return int(self._run(_attempt_all, "force_new_era"))

    def count_live(self, prefix: Optional[str] = None, now: Optional[float] = None) -> int:
        # etcd-check: prefix is judged literal text, the scan is
        # bounded, and only exact prefixed keys count.
        if prefix is not None and (
                etcd_key_or_none(prefix) is None):
            raise CoordinationUnavailableError(
                "etcd coordination scan prefix malformed")
        pattern = f"{self._prefix}{prefix or ''}"

        def _attempt() -> int:
            items = self._kv.get_prefix(pattern)
            if type(items) is not dict \
                    or len(items) > MAX_ETCD_SCAN_KEYS:
                raise CoordinationUnavailableError(
                    "etcd coordination scan malformed")
            live = 0
            for key in items:
                if etcd_key_or_none(key) is None \
                        or not key.startswith(pattern):
                    continue
                # Shadow spellings of the bookkeeping keys
                # (:CAPS/:EPOCH/__GLOBAL_TOKEN__/CONSUMED:)
                # counted as live leases (etcd-check-b).
                folded = key.casefold()
                if folded.endswith((":caps", ":epoch")):
                    continue
                if folded == self._token_key.casefold():
                    continue
                if folded.startswith(
                        f"{self._prefix}consumed:".casefold()):
                    continue
                live += 1
            return live

        return int(self._run(_attempt, "count_live"))

# =============================================================================
# 工厂 —— 绝不静默降级
# =============================================================================


def get_distributed_lease(
    name: str = DEFAULT_LEASE_NAME,
    backend: Optional[str] = None,
    config: Optional[Dict[str, Any]] = None,
    client: Any = None,
    etcd_endpoints: Optional[Sequence[str]] = None,
) -> DistributedLease:
    """构造租约后端。**失败即抛**，绝不回退到更弱的后端。

    :param backend: ``"file"``（默认）或 ``"redis"``；``None`` 时读
        :data:`BACKEND_ENV`。
    """
    # lease-check-c: garbage config/backend refuses neutrally,
    # never crashes on .strip/.get or echoes the garbage value.
    if config is None:
        config = {}
    if not isinstance(config, dict):
        raise ValueError("malformed lease backend config")
    raw_value = backend if backend not in (None, "") else (
        os.environ.get(BACKEND_ENV) or DEFAULT_BACKEND)
    judged_raw = id_or_none(raw_value)
    raw = judged_raw.strip().lower() if judged_raw else ""

    if raw == "file":
        return FileLockLease(
            name,
            directory=config.get("directory"),
            ttl_sec=config.get("ttl_sec", FileLockLease.DEFAULT_TTL_SEC),
        )

    if raw == "redis":
        lease = RedisLease(
            name,
            url=config.get("url"),
            client=client,
            prefix=config.get("prefix", RedisLease.DEFAULT_PREFIX),
            connect_timeout=config.get("connect_timeout", 2.0),
        )
        lease.connect()  # 连不上 → CoordinationUnavailableError（不降级）
        return lease

    if raw == "etcd":
        lease = EtcdLease(
            name,
            endpoints=etcd_endpoints or config.get("endpoints"),
            client=client,
            prefix=config.get("prefix", EtcdLease.DEFAULT_PREFIX),
            connect_timeout=config.get("connect_timeout", 2.0),
        )
        lease.connect()  # 连不上 etcd → CoordinationUnavailableError（不降级）
        return lease

    raise ValueError(
        f"Unsupported coordination backend. Supported: {list(SUPPORTED_BACKENDS)}"
    )


# =============================================================================
# 桥接：让 ExecutorFence 不改一行就跑在真实协调后端上
# =============================================================================


class DistributedExecutorLease(ExecutorLease):
    """:class:`~src.kernels.execution.fence.ExecutorLease` 的协调后端实现。

    每个 executor_id 对应一个命名租约（``executor:<id>``）。**租约的 holder 是
    进程唯一的** uuid（:func:`process_holder_id`），**不是** executor_id —— 否则
    两个声称同一 executor_id 的进程会被当成"同一持有者续租"而拿到**同一个**令牌，
    围栏彻底失效。

    能力授权（``granted_capabilities``）与获取时的纪元（``era``）**持久化在后端**，
    因此任何进程都能校验一个"不是自己获取"的令牌；``current().state`` 也能区分
    "unknown"（无租约）与"stale"（有租约但不属于本进程/已过期）。

    ``count_active()`` 走后端的**全局**计数，不是进程内视图，所以
    ``max_executors`` 的 N+1 上限跨进程成立。

    关于 boot_gen：只记录、不参与存活性判定（见模块 docstring）。
    """

    DEFAULT_ERA_NAME = "executor-fence-era"
    LEASE_PREFIX = "executor:"
    #: 准入租约（名字刻意**不带** LEASE_PREFIX，免得被 count_live 数进去）。
    ADMISSION_NAME = "admission:executor-fence"

    def __init__(
        self,
        lease_factory: Optional[Callable[[str], DistributedLease]] = None,
        heartbeat_timeout: float = 60.0,
        era_name: str = DEFAULT_ERA_NAME,
        max_executors: Optional[int] = None,
        admission_ttl: float = 10.0,
    ) -> None:
        if lease_factory is None:

            def lease_factory(nm: str) -> DistributedLease:
                return get_distributed_lease(nm)

        judged_heartbeat = ttl_seconds_or_none(heartbeat_timeout)
        judged_admission = ttl_seconds_or_none(admission_ttl)
        judged_era = identity_or_none(era_name)
        if judged_heartbeat is None or judged_admission is None \
                or judged_era is None or not callable(lease_factory):
            raise ValueError("malformed distributed executor fence config")
        era_name = judged_era
        self._factory = lease_factory
        self._heartbeat_timeout = judged_heartbeat
        # P0-3(b)：N+1 上限要么**跨进程成立**，要么明确声明是进程内口径。这里选
        # 前者：把 count+acquire 包进一个全局准入临界区，使它成为原子操作。
        from src.common.limit_value import clamped_limit
        self._max_executors = (
            clamped_limit(max_executors, default=1, high=10000)
            if max_executors is not None else None
        )
        self._admission_ttl = judged_admission
        self._admission_thread_lock = threading.RLock()
        self._admission: Optional[DistributedLease] = None
        self._holder = process_holder_id()
        self._era_lease: DistributedLease = self._factory(era_name)
        self._leases: Dict[str, DistributedLease] = {}
        self._meta: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.RLock()
        self._heartbeat_failures = 0

    # --- 准入（N+1 上限的原子性）---
    @property
    def max_executors(self) -> Optional[int]:
        """本桥接**实际强制**的并发执行者上限（``None`` = 不限）。"""
        return self._max_executors

    @contextlib.contextmanager
    def _admission_section(self):
        """把"数一次 + 获取一次"变成原子的全局临界区。

        ``ExecutorFence.acquire_for`` 的上限逻辑是 **先 count_active() 后
        lease.acquire()**，两步之间没有锁 ⇒ 4 个进程同时看到 0，于是全部放行
        （实测：max_executors=2 却放行了 3~4 个）。这里用一个**专门的准入租约**
        把这两步串起来：跨进程靠租约（持有者进程被 kill 时靠 TTL 自动释放），
        进程内靠 RLock。
        """
        if self._max_executors is None:
            yield
            return
        with self._admission_thread_lock:
            if self._admission is None:
                self._admission = self._factory(self.ADMISSION_NAME)
            lease = self._admission
            token = None
            for attempt in range(_RETRY_ATTEMPTS):
                ok, token = lease.acquire(self._holder, self._admission_ttl)
                if ok and token is not None:
                    break
                # A refused admission acquire (another holder transiently holds
                # the admission lease) is contention: count it, then back off.
                _emit_coord_metric("record_coordinator_admission_contention")
                _backoff_sleep(attempt)
            else:
                raise CoordinationUnavailableError(
                    "cannot enter the executor admission section "
                    f"(lease {self.ADMISSION_NAME!r} is not obtainable)"
                )
            try:
                yield
            finally:
                try:
                    lease.release(self._holder, token)
                except Exception:  # noqa: BLE001 - 释放失败不能盖掉主流程
                    pass

    @contextlib.contextmanager
    def _admission_check(self, executor_id: str, before: LeaseView):
        """准入临界区 + 上限判定（``max_executors is None`` 时是空操作）。"""
        if self._max_executors is None:
            yield
            return
        with self._admission_section():
            mine_is_live = (
                before.state == "held" and before.holder == self._holder
            )
            if not mine_is_live:
                live = self._count_live_executors()
                if live >= self._max_executors:
                    raise ExecutorLimitExceeded(
                        f"concurrent executor cap {self._max_executors} reached "
                        f"(live={live})"
                    )
            yield

    def _count_live_executors(self) -> int:
        probe = self._factory(f"{self.LEASE_PREFIX}__count__")
        return probe.count_live(prefix=self.LEASE_PREFIX)

    # --- 内部 ---
    def _lease_for(self, executor_id: str) -> DistributedLease:
        with self._lock:
            lease = self._leases.get(executor_id)
            if lease is None:
                lease = self._factory(f"{self.LEASE_PREFIX}{executor_id}")
                self._leases[executor_id] = lease
            return lease

    def _era(self) -> int:
        return self._era_lease.current_epoch()

    def _guarded(self, what: str, fn: Callable[[], Any]) -> Any:
        """P0-1：后端任何异常都必须以 ``ExecutorFenceDenied`` 子类冒出去。"""
        try:
            return fn()
        except ExecutorFenceDenied:
            raise
        except BaseException as exc:  # noqa: BLE001 - 含 OSError / sqlite3.Error
            raise ExecutorFenceBackendError(
                f"{what}: coordination backend failed ({type(exc).__name__}: {exc})"
            ) from exc

    def _acquire(
        self,
        executor_id: str,
        owner: str,
        ttl_sec: float,
        granted_capabilities,
        boot_gen,
        my_last_token,
    ) -> int:
        executor_id = identity_or_none(executor_id)
        owner = identity_or_none(owner) if owner is not None else executor_id
        caps = capabilities_or_none(granted_capabilities)
        boot = boot_gen_or_none(boot_gen)
        last_judged = last_token_or_sentinel(my_last_token)
        if executor_id is None or owner is None or caps is None \
                or boot == -1 or last_judged == -2 \
                or ttl_seconds_or_none(ttl_sec) is None:
            raise ValueError("malformed executor fence acquire")
        granted_capabilities = caps
        boot_gen = boot
        my_last_token = last_judged
        lease = self._lease_for(executor_id)
        before = lease.current()
        era = self._era()
        # 我上次持有的令牌 < 现任令牌 ⇒ 我被人夺权了。这是围栏的核心信号。
        # my_last_token 为 None 时按 -1 处理（与 SqliteExecutorLease 完全一致：
        # "我说不出上次的令牌" ⇒ 任何仍活着的租约都比我新 ⇒ 拒绝，绝不把现任
        # 令牌交给一个拿不出身份证明的进程）。
        #
        # 注意检查必须在 acquire **之前**：否则一旦 acquire 成功再抛异常，就会
        # 留下一条"我持有但其实我已经被拒绝"的租约。
        remembered = (self._meta.get(executor_id) or {}).get("token")
        raw_last = my_last_token if my_last_token is not None else remembered
        last = last_token_or_sentinel(raw_last)
        if last is None:
            last = -1
        elif last == -2:
            raise ValueError("malformed last token")
        if before.state == "held" and before.token is not None and int(before.token) > last:
            raise FencedExecutorError(
                f"executor {executor_id!r} was fenced: token {int(before.token)} "
                f"> my last {last}"
            )
        with self._admission_check(executor_id, before):
            ok, token = lease.acquire(
                self._holder, ttl_sec, list(granted_capabilities), era
            )
        if not ok or token is None:
            raise StaleExecutorError(
                f"lease for executor {executor_id!r} is held by another live process "
                f"(holder={before.holder!r}) until {before.expires_at}"
            )
        token = FencingToken(token)
        with self._lock:
            self._meta[executor_id] = {
                "owner": owner,
                "capabilities": tuple(granted_capabilities),
                # boot_gen 只做记录；绝不参与存活性判定（跨主机无意义）。
                "boot_gen": boot_gen,
                "token": int(token),
                "era": era,
            }
        return int(token)

    # --- ExecutorLease ABC ---
    def acquire(
        self, executor_id, owner, ttl_sec, granted_capabilities,
        boot_gen=None, my_last_token=None,
    ):
        return self._guarded(
            "executor fence acquire",
            lambda: self._acquire(
                executor_id, owner, ttl_sec, granted_capabilities, boot_gen, my_last_token
            ),
        )

    def acquire_within(
        self, executor_id, owner, ttl_sec, granted_capabilities,
        boot_gen=None, my_last_token=None,
    ):
        # 没有外部事务可加入（后端自带原子性），语义与 acquire 相同。
        return self.acquire(
            executor_id, owner, ttl_sec, granted_capabilities, boot_gen, my_last_token
        )

    def validate(self, executor_id, token, capabilities=None):
        return self._guarded(
            "executor fence validate",
            lambda: self._validate(executor_id, token, capabilities),
        )

    def _validate(self, executor_id, token, capabilities) -> bool:
        executor_id = identity_or_none(executor_id)
        if executor_id is None or token_or_none(token) is None:
            return False
        want = parse_token(token)
        if want is None:
            return False
        want_caps = None
        if capabilities is not None:
            want_caps = capabilities_or_none(capabilities)
            if want_caps is None:
                return False
        view = self._lease_for(executor_id).current()
        if view.state != "held":
            return False
        if view.holder != self._holder:
            # 另一个进程正持有这个 executor_id —— 同一时刻只允许一个。
            return False
        if view.token is None or int(view.token) != int(want):
            return False
        if view.era != self._era():
            return False  # 纪元被 force_new_era 推进
        if want_caps is not None:
            granted = capabilities_or_none(view.granted_capabilities)
            if granted is None or not set(want_caps).issubset(set(granted)):
                return False
        return True

    def is_stale(self, executor_id, token):
        return not self.validate(executor_id, token)

    def heartbeat(self, executor_id, token):
        """续租。**失败必须可见**。

        旧实现无论成功失败都返回 ``None``，并吞掉 ``renew()`` 抛出的
        ``StaleExecutorError``，调用方无法察觉心跳已经失效。
        """
        executor_id = identity_or_none(executor_id)
        want = parse_token(token) if token_or_none(token) is not None else None
        if executor_id is None or want is None:
            self._heartbeat_failures += 1
            raise StaleExecutorError(f"heartbeat with an invalid token for {executor_id!r}")
        new = self._guarded(
            "executor fence heartbeat",
            lambda: self._lease_for(executor_id).renew(
                self._holder, want, self._heartbeat_timeout
            ),
        )
        if new is None:
            self._heartbeat_failures += 1
            raise StaleExecutorError(
                f"heartbeat failed: no live lease for executor {executor_id!r}"
            )
        return int(new)

    def renew(self, executor_id, token, ttl_sec):
        executor_id = identity_or_none(executor_id)
        want = parse_token(token) if token_or_none(token) is not None else None
        if executor_id is None or want is None \
                or ttl_seconds_or_none(ttl_sec) is None:
            raise StaleExecutorError(f"cannot renew: invalid token for {executor_id!r}")
        new = self._guarded(
            "executor fence renew",
            lambda: self._lease_for(executor_id).renew(self._holder, want, ttl_sec),
        )
        if new is None:
            _emit_coord_metric("record_fence_renew_failure")
            raise StaleExecutorError(f"cannot renew: no live lease for {executor_id!r}")
        with self._lock:
            meta = self._meta.get(executor_id)
            if meta is not None:
                meta["token"] = int(new)
        return int(new)

    def release(self, executor_id, token):
        executor_id = identity_or_none(executor_id)
        want = parse_token(token) if token_or_none(token) is not None else None
        if executor_id is None or want is None:
            return False
        released = self._guarded(
            "executor fence release",
            lambda: self._lease_for(executor_id).release(self._holder, want),
        )
        if released is True:
            with self._lock:
                self._meta.pop(executor_id, None)
        return released is True

    def consume_token(self, executor_id, token, correlation_id):
        # P0-1：consume 也在围栏边界内 —— 后端在这里挂掉同样必须是"拒绝"，
        # 否则一个裸 CoordinationUnavailableError 会穿过 enforce 落到调用方的
        # ``except Exception`` 上，动作被当成已授权执行。
        return self._guarded(
            "executor fence consume",
            lambda: self._consume_token(executor_id, token, correlation_id),
        )

    def _consume_token(self, executor_id, token, correlation_id):
        executor_id = identity_or_none(executor_id)
        correlation_id = correlation_or_none(correlation_id)
        want = parse_token(token) if token_or_none(token) is not None else None
        if executor_id is None or correlation_id is None or want is None:
            raise ReplayDetectedError(
                "cannot consume an invalid token")
        lease = self._lease_for(executor_id)
        # 每个后端都必须自己实现跨节点/跨进程的 replay 去重（见
        # RedisLease.consume / FileLockLease.consume）。不再退回进程内
        # _consume_local —— 那会让"分布式"后端在 replay 检测上退化为单机内存，
        # 等于没防（P1-2 修复点）。
        consume = getattr(lease, "consume", None)
        if consume is None:
            raise CoordinationUnavailableError(
                f"coordination backend {type(lease).__name__} does not implement "
                "consume() (replay detection unavailable)"
            )
        try:
            consume(executor_id, int(want), correlation_id)
        except ValueError as exc:
            raise ReplayDetectedError(
                f"replay of (executor={executor_id}, token={int(want)}, "
                f"corr={correlation_id})"
            ) from exc

    def force_new_era(self):
        return self._guarded("executor fence force_new_era", self._era_lease.force_new_era)

    def current(self, executor_id):
        if identity_or_none(executor_id) is None:
            return ExecutorLeaseView(
                None, None, None, None, None, None, None, None, (), None,
                "unknown")
        return self._guarded("executor fence current", lambda: self._current(executor_id))

    def _current(self, executor_id) -> ExecutorLeaseView:
        view = self._lease_for(executor_id).current()
        with self._lock:
            meta = self._meta.get(executor_id) or {}
        if view.state in ("free", "released"):
            return ExecutorLeaseView(
                None, None, None, None, None, None, None, None, (), view.released_at, "unknown"
            )
        state = "held" if view.state == "held" else "stale"
        if view.holder != self._holder:
            state = "stale"
        elif view.era is not None and view.era != self._era():
            state = "stale"
        caps = capabilities_or_none(view.granted_capabilities) or \
            capabilities_or_none(meta.get("capabilities")) or ()
        return ExecutorLeaseView(
            executor_id,
            view.token,
            view.era,
            meta.get("owner"),
            view.acquired_at,
            view.expires_at,
            view.acquired_at,
            meta.get("boot_gen"),
            caps,
            view.released_at,
            state,
        )

    def count_active(self, now=None):
        """**后端全局**计数（跨进程成立），不是进程内视图。"""
        probe = self._factory(f"{self.LEASE_PREFIX}__count__")
        return self._guarded(
            "executor fence count_active",
            lambda: probe.count_live(prefix=self.LEASE_PREFIX, now=now),
        )

    def known_executor(self, executor_id):
        if identity_or_none(executor_id) is None:
            return False
        return self._guarded(
            "executor fence known_executor",
            lambda: self._lease_for(executor_id).current().holder is not None,
        )

    @property
    def heartbeat_failures(self) -> int:
        """心跳失败次数（让"心跳悄悄失效"可见）。"""
        return self._heartbeat_failures


def new_executor_id() -> str:
    """生成一个稳定的 executor 身份（uuid，绝不用 PID）。"""
    return uuid.uuid4().hex
