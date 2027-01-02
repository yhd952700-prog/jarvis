"""Atomic whole-file replacement.

A plain ``open(path, "w")`` truncates the target before the new bytes are
durable: a power cut (or an exception mid-write) leaves a half-written file.
For the hash-chained stores in this project that is worse than a failed write
-- the store then cannot be loaded at all, or loads as a silently truncated
chain.

The sequence implemented here is the standard one:

1. write the new bytes to a temporary file in the SAME directory,
2. ``flush`` + ``fsync`` so the bytes are on disk before anything points at
   them,
3. ``os.replace`` -- an atomic rename that readers either see the old file or
   the new file, never a partial one,
4. best-effort ``fsync`` of the directory so the rename itself survives a
   power cut (POSIX; ignored on Windows, which does not support opening a
   directory handle this way).
"""

from __future__ import annotations

from contextlib import contextmanager
import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, Iterator


from .atomic_value import (
    atomic_bytes_or_none,
    host_path,
    atomic_path_or_none,
    atomic_text_or_none,
    encoding_or_none,
    error_type_or_default,
    exc_errno_or_none,
    exc_text_or_empty,
    is_orphan_temp_name,
    json_payload_text_or_none,
    label_or_default,
    lock_or_none,
    principal_or_none,
    strict_json_loads,
)
from .lock_value import lock_root_or_none, single_line_or_none, timeout_seconds_or_none
from .path_value import (
    exact_bool,
    literal_glob_pattern_or_none,
    path_text_or_none,
)
from .retry_value import read_attempts_or_default

#: ``os.replace`` 在 Windows 上会因目标文件正被别的句柄打开而失败
#: （WinError 5 / sharing violation）。这是**瞬态**冲突，短重试即可跨过；
#: 重试耗尽后仍然抛出，绝不把"没写进去"伪装成成功。
_REPLACE_ATTEMPTS = 8
_REPLACE_RETRY_DELAY = 0.05

# Ensured-directory cache (database-a05b79bc5eea): the log
# handler takes exclusive_file_lock per emitted record and
# every acquisition paid os.makedirs (stat chain) for a
# directory that already exists -- several ms per history
# read across the request's log lines. Remember directories
# this process already ensured; a later open failure evicts
# the entry and retries with a real makedirs, so a directory
# deleted mid-run is recreated exactly as before. Bounded.
_ENSURED_DIRS: set = set()
_ENSURED_DIRS_MAX = 256


def ensure_directory(directory: str) -> None:
    """os.makedirs(exist_ok=True) with a per-process memo."""
    if not directory or directory in _ENSURED_DIRS:
        return
    os.makedirs(directory, exist_ok=True)
    if len(_ENSURED_DIRS) >= _ENSURED_DIRS_MAX:
        _ENSURED_DIRS.clear()
    _ENSURED_DIRS.add(directory)


def forget_directory(directory: str) -> None:
    _ENSURED_DIRS.discard(directory)


# Lock-handle cache (database-a05b79bc5eea): the log handler
# takes exclusive_file_lock per emitted record; open+fdopen+
# close per record sat on the request path (event-loop
# logging middleware included). Cache one handle per lock
# path in-process, serialised by a per-path threading lock
# (flock alone cannot exclude threads sharing one fd), and
# verify the path still names the cached inode per
# acquisition so a deleted/recreated lock file reopens.
# Nested same-thread acquisition still times out: the
# threading lock is non-reentrant and shares the deadline.
_LOCK_HANDLES: dict = {}
_LOCK_HANDLES_MAX = 64
_LOCK_HANDLES_GUARD = threading.Lock()


def _open_lock_handle(lock_path: str, directory: str):
    ensure_directory(directory)
    try:
        fd = os.open(
            lock_path,
            os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
    except OSError:
        # Ensured-dir memo may be stale (directory deleted
        # after first ensure): evict, recreate, retry once.
        forget_directory(directory)
        ensure_directory(directory)
        fd = os.open(
            lock_path,
            os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
    return os.fdopen(fd, "a+b")


def _cached_lock_handle(lock_path: str, directory: str):
    """(thread_lock, handle, cached) for lock_path."""
    key = os.path.abspath(lock_path)
    with _LOCK_HANDLES_GUARD:
        entry = _LOCK_HANDLES.get(key)
        if entry is not None:
            # Staleness (lock file deleted/replaced) is
            # rechecked by the caller after it holds the
            # thread lock, never here: closing the handle
            # while another thread holds the lock would pull
            # it from under the holder.
            return entry[0], entry[1], True
        handle = _open_lock_handle(lock_path, directory)
        if len(_LOCK_HANDLES) >= _LOCK_HANDLES_MAX:
            return threading.Lock(), handle, False
        thread_lock = threading.Lock()
        _LOCK_HANDLES[key] = (thread_lock, handle)
        return thread_lock, handle, True


_REPLACE_RETRY_CAP = 0.5

#: 跨实例写锁的默认等待上限（秒）。超时抛 ``TimeoutError``，不静默续写。
DEFAULT_LOCK_TIMEOUT_SECONDS = 15.0

#: 读取时的短重试：Windows 上另一个进程正在 ``os.replace`` 时，打开目标
#: 文件可能瞬时返回共享冲突（Errno 13）。只重试，不改变"读不到就报错"。
_READ_ATTEMPTS = 8
_READ_RETRY_DELAY = 0.02
#: 整份读入上限：状态/账本文件远小于此；篡改巨文件不 OOM。
_MAX_READ_BYTES = 64 * 1024 * 1024
_MAX_STATE_BYTES = 16 * 1024 * 1024


class StorageWriteError(OSError):
    """数据目录不可写（磁盘满 / 只读 / 权限 / 被占用）的中文可行动错误。

    继承 ``OSError`` 以兼容既有的 ``except OSError`` 分支；``str(exc)`` 本身
    就是给人看的中文说明，不含英文堆栈。
    """


#: ``GetVolumeInformationW`` 的 FILE_READ_ONLY_VOLUME 标志位。
_FILE_READ_ONLY_VOLUME = 0x00080000


def volume_is_read_only(directory: str | os.PathLike[str]) -> bool:
    """判断 ``directory`` 所在卷是否为只读卷（写保护）。

    为什么要提前判断：在 Windows 的写保护卷上，为**新建**文件调用
    ``CreateFileW`` 可能长时间阻塞（实测 diskpart 只读 VHD 上 ``mkstemp``
    超 20s 不返回），而不是立刻报错。先做一次廉价查询，把"卡死"变成
    "明确的中文错误"。
    """
    judged = atomic_path_or_none(directory)
    if judged is None:
        return False
    absolute = os.path.abspath(str(judged))
    if os.name != "nt":  # pragma: no cover - POSIX path
        try:
            statvfs = os.statvfs(absolute)
            return bool(statvfs.f_flag & getattr(os, "ST_RDONLY", 1))
        except OSError:
            return False
    try:
        import ctypes

        drive = os.path.splitdrive(absolute)[0]
        if not drive:
            return False
        root = drive + "\\"
        flags = ctypes.c_ulong(0)
        ok = ctypes.windll.kernel32.GetVolumeInformationW(
            ctypes.c_wchar_p(root),
            None,
            0,
            None,
            None,
            ctypes.byref(flags),
            None,
            0,
        )
        return bool(ok) and bool(flags.value & _FILE_READ_ONLY_VOLUME)
    except Exception:  # noqa: BLE001 - 探测失败时按可写处理，交给真正写入报错
        return False


def is_database_busy(exc: BaseException) -> bool:
    """是否属于 SQLite 的「数据库正忙」锁冲突（瞬时故障，可原地重试）。

    与磁盘满/只读/权限不足严格区分：锁冲突**不需要**用户清理磁盘或改权限，
    把这四种原因混成一句「写入失败」会把人引到错误的修复方向。
    """
    text = exc_text_or_empty(exc).lower()
    return (
        "database is locked" in text
        or "database is busy" in text
        or "database table is locked" in text
    )


def describe_storage_failure(
    exc: BaseException, target: str | os.PathLike[str]
) -> str:
    """把底层 ``OSError`` / SQLite 故障翻译成一句中文可行动提示（含目标路径）。"""
    judged = atomic_path_or_none(target)
    if judged is None:
        raise ValueError("invalid storage target")
    path = str(judged)
    errno_value = exc_errno_or_none(exc, "errno")
    winerror = exc_errno_or_none(exc, "winerror")
    if is_database_busy(exc):
        # 锁冲突是并发写入的瞬时状态：不暴露英文原文，也不提磁盘/权限，
        # 否则用户会去清盘或改 ACL，反而扩大故障面。
        return (
            f"暂时无法写入「{path}」：数据库正忙，请稍后重试"
            "（无需清理磁盘或修改目录权限；如正在备份/导入，等它结束后再试即可）。"
        )
    disk_full = errno_value in (28, 112, 122) or winerror in (39, 112)
    read_only = winerror == 19 or errno_value == 30  # ERROR_WRITE_PROTECT / EROFS
    if disk_full:
        reason = "磁盘已满"
        action = "请清理该磁盘的可用空间（建议至少保留 100MB）后重试"
    elif read_only:
        reason = "所在磁盘为只读"
        action = "请解除磁盘写保护，或把数据目录改到可写磁盘后重试"
    elif isinstance(exc, PermissionError) or winerror == 5 or errno_value == 13:
        reason = "目录不可写（权限不足或被其他程序占用）"
        action = "请检查目录权限，并关闭正在占用该目录的程序后重试"
    else:
        # 底层只给 "unable to open database file"/"disk I/O error" 这类模糊
        # 信息时，把最常见原因直接写出来，保证用户知道下一步做什么。
        reason = "写入失败（常见原因：磁盘已满、数据目录只读或文件被占用）"
        action = "请先检查磁盘可用空间与目录权限，并关闭占用该目录的程序后重试"
    return (
        f"无法写入「{path}」：{reason}。{action}。"
        "已成功写入的历史数据不受影响"
        + (f"（原始错误：{exc_text_or_empty(exc)}）。"
           if exc_text_or_empty(exc) else "。")
    )


_STORAGE_HINTS = (
    "disk is full",
    "database or disk is full",
    "disk i/o error",
    "unable to open database file",
    "readonly database",
    "read-only database",
    "attempt to write a readonly database",
    "no space left",
    "write protected",
    "database is locked",
)


def is_storage_failure(exc: BaseException) -> bool:
    """是否属于磁盘满/只读/被占用这类"存储环境故障"。

    用于启动期降级日志：这类错误给中文可行动提示即可，不应打印英文堆栈。
    """
    if isinstance(exc, StorageWriteError):
        return True
    errno_value = exc_errno_or_none(exc, "errno")
    winerror = exc_errno_or_none(exc, "winerror")
    if errno_value in (28, 30, 112) or winerror in (5, 19, 39, 112):
        return True
    text = exc_text_or_empty(exc).lower()
    return any(hint in text for hint in _STORAGE_HINTS)


def ensure_writable_directory(
    directory: str | os.PathLike[str], *, purpose: str = "数据目录"
) -> None:
    """只读卷上立即失败，避免后续临时文件创建阻塞。"""
    judged = atomic_path_or_none(directory)
    if judged is None:
        raise ValueError("invalid directory")
    if volume_is_read_only(judged):
        raise StorageWriteError(
            f"无法写入{label_or_default(purpose, '数据目录')}「{judged}」：所在磁盘为只读。"
            "请解除磁盘写保护，或把数据目录改到可写磁盘后重试。"
            "已成功写入的历史数据不受影响。"
        )


def _open_regular_read(target: Path):
    """Open a regular file for reading; never hang on a fifo/device.

    Plain ``open`` on a fifo blocks until a writer appears, so a
    tampered state path hung the bounded readers forever. Open
    non-blocking, verify regular via fstat, then read normally.
    """
    fd = os.open(str(target),
                 os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    try:
        import stat as _stat

        if not _stat.S_ISREG(os.fstat(fd).st_mode):
            raise StorageWriteError(
                f"无法读取「{target}」：不是普通文件，拒绝读取。")
    except BaseException:
        os.close(fd)
        raise
    return os.fdopen(fd, "rb")


def read_text_with_retry(
    path: str | os.PathLike[str], encoding: str = "utf-8"
) -> str:
    """读取整个文件，跨过 replace 造成的瞬时共享冲突。

    ``FileNotFoundError`` 原样抛出（调用方用它判断"还没有文件"）；其它
    ``OSError`` 短暂重试后仍失败则抛出，绝不返回半截内容。
    """
    judged = atomic_path_or_none(path)
    judged_encoding = encoding_or_none(encoding)
    if judged is None or judged_encoding is None:
        raise ValueError("invalid read path/encoding")
    last: OSError | None = None
    for attempt in range(_READ_ATTEMPTS):
        try:
            with _open_regular_read(judged) as handle:
                raw = _read_up_to(handle, _MAX_READ_BYTES + 1)
            if len(raw) > _MAX_READ_BYTES:
                raise StorageWriteError(
                    f"无法读取「{judged}」：文件过大，拒绝整份读入。")
            try:
                return raw.decode(judged_encoding)
            except UnicodeDecodeError:
                # Neutral: the raw codec error is not actionable
                # and its type leaked past OSError handlers.
                raise ValueError("invalid text encoding") from None
        except FileNotFoundError:
            raise
        except StorageWriteError:
            raise  # oversize/non-regular is deterministic; never retry
        except OSError as exc:
            last = exc
            if attempt + 1 >= _READ_ATTEMPTS:
                break
            time.sleep(min(_READ_RETRY_DELAY * (attempt + 1), 0.2))
    assert last is not None
    raise last


def _replace_with_retry(tmp: Path, target: Path) -> None:
    """``os.replace`` with a bounded retry for transient Windows sharing errors."""
    last: OSError | None = None
    for attempt in range(_REPLACE_ATTEMPTS):
        try:
            os.replace(tmp, target)
            return
        except OSError as exc:
            last = exc
            if attempt + 1 >= _REPLACE_ATTEMPTS:
                break
            time.sleep(min(_REPLACE_RETRY_DELAY * (attempt + 1), _REPLACE_RETRY_CAP))
    if last is not None:
        raise last


@contextmanager
def exclusive_file_lock(
    lock_path: str | os.PathLike[str],
    timeout: float = DEFAULT_LOCK_TIMEOUT_SECONDS,
    *,
    description: str = "文件",
) -> Iterator[None]:
    """跨进程排他锁（portalocker 唯一 OS 文件锁原语权威）。

    ``threading.Lock`` 只覆盖同一进程内的线程；多个 worker / 多个网关进程
    同时做「读全量 → 改 → 整份覆盖」时，后写者仍会覆盖先写者。这里用操作
    系统级文件锁真正串行化写事务。锁文件本身可长期存在（内容无意义），
    进程退出时由内核释放，不会留下僵尸锁。

    Windows region lock 需要一个可锁的字节，空文件先写占位字节；锁冲突
    不是错误，而是在 ``timeout`` 内轮询重试。
    """
    judged_path = lock_root_or_none(lock_path)
    judged_timeout = timeout_seconds_or_none(timeout)
    if judged_path is None or judged_timeout is None:
        raise ValueError("invalid file lock path/timeout")
    # Lazy: portalocker's package root pulls portalocker.redis ->
    # redis.asyncio (~1.3s importtime); gateway startup imports this
    # module via src.brand but never locks at import time.
    # portalocker picks its backend from os.name at import; a
    # faked os.name (DPAPI tests on POSIX) must not make it import
    # the Windows locking module on a POSIX host.
    # Import under the real host name.
    _host_os_name = "nt" if sys.platform == "win32" else "posix"
    _saved_os_name = os.name
    try:
        os.name = _host_os_name
        import portalocker
    finally:
        os.name = _saved_os_name
    timeout = judged_timeout
    description = single_line_or_none(description, 64) or "文件"
    lock_path = os.fspath(judged_path)
    directory = os.path.dirname(os.path.abspath(lock_path))
    try:
        # 符号链接锁路径会把占位字节写进链接目标；O_NOFOLLOW 拒绝
        # (in _open_lock_handle).
        thread_lock, handle, cached = _cached_lock_handle(
            lock_path, directory)
    except OSError as exc:
        raise StorageWriteError(describe_storage_failure(exc, lock_path)) from exc
    acquired = False
    thread_acquired = False
    try:
        # In-process serialisation on the shared handle, same
        # deadline as the OS lock below (nested same-thread
        # acquisition times out exactly as the separate-fd
        # flock did).
        if not thread_lock.acquire(timeout=timeout):
            raise TimeoutError(
                f"{description}写锁等待超时（{timeout:.0f}s）：{lock_path}")
        thread_acquired = True
        if cached:
            # Recheck the cached handle still names the lock
            # path (deleted/replaced while waiting): reopen
            # under the thread lock so no holder loses its
            # handle mid-yield.
            try:
                _path_stat = os.stat(os.path.abspath(lock_path))
                _fd_stat = os.fstat(handle.fileno())
                _stale = (_path_stat.st_ino, _path_stat.st_dev) != \
                    (_fd_stat.st_ino, _fd_stat.st_dev)
            except OSError:
                _stale = True
            if _stale:
                try:
                    handle.close()
                except Exception:
                    pass
                handle = _open_lock_handle(lock_path, directory)
                with _LOCK_HANDLES_GUARD:
                    _LOCK_HANDLES[os.path.abspath(lock_path)] = \
                        (thread_lock, handle)
        # Windows 的 region lock 也阻止**读**被锁的字节：不能在持锁期间用
        # ``read(1)`` 判断文件是否为空（另一个进程持锁时这里会直接抛
        # PermissionError）。用 fstat 看大小，必要时抢占写入一个占位字节；
        # 抢不到说明别的进程已持锁，直接进入等锁循环即可。
        try:
            if os.fstat(handle.fileno()).st_size == 0:
                handle.write(b"0")
                handle.flush()
        except OSError:
            pass
        deadline = time.monotonic() + timeout
        while True:
            try:
                portalocker.lock(
                    handle, portalocker.LOCK_EX | portalocker.LOCK_NB
                )
                acquired = True
                break
            except (portalocker.LockException, OSError) as exc:
                if time.monotonic() >= deadline:
                    raise TimeoutError(
                        f"{description}写锁等待超时（{timeout:.0f}s）：{lock_path}"
                    ) from exc
                time.sleep(0.02)
        yield
    finally:
        if acquired:
            try:
                portalocker.unlock(handle)
            except (portalocker.LockException, OSError):
                pass
        if thread_acquired:
            thread_lock.release()
        if not cached:
            handle.close()


def fsync_directory(directory: Path) -> None:
    """Best-effort durability for the rename itself."""
    # A directory is not a file path: trailing-slash and root
    # spellings are legit here and were silently skipped.
    judged = path_text_or_none(directory)
    if judged is None:
        return
    try:
        fd = os.open(judged, os.O_RDONLY)
    except OSError:
        # Windows cannot open a directory this way; the rename is still announced
        # by the filesystem metadata and this is a best-effort hardening step.
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def _cleanup_orphan_temps(target: Path) -> None:
    """清理上一次崩溃留下的 ``<name>.<random>.tmp`` 孤儿。

    强杀（SIGKILL / TerminateProcess）不会执行 ``except`` 里的 unlink，于是
    临时文件会残留。它不影响主文件读取（主文件永远只有旧版或新版），但会
    累积；在下一次成功写入后顺手清掉。Windows 上仍被其他进程打开的临时
    文件删不掉（PermissionError），天然不会误删活跃写入；POSIX 上 unlink
    对打开中的文件也成功，因此只清理超过 5 分钟的旧孤儿。
    """
    pattern = literal_glob_pattern_or_none(target.name, ".*.tmp")
    if pattern is None:
        return
    try:
        candidates = []
        for candidate in target.parent.glob(pattern):
            candidates.append(candidate)
            if len(candidates) >= 1000:
                break
    except OSError:
        return
    min_age = 0.0 if os.name == "nt" else 300.0
    now = time.time()
    for candidate in candidates:
        if not is_orphan_temp_name(target.name, candidate.name):
            continue
        try:
            info = candidate.lstat()
            import stat as _stat

            if not _stat.S_ISREG(info.st_mode):
                continue
            if min_age and now - info.st_mtime < min_age:
                continue
            candidate.unlink()
        except OSError:
            continue


def atomic_write_bytes(path: str | os.PathLike[str], data: bytes) -> None:
    """Replace ``path`` with ``data`` atomically.

    存储层故障（磁盘满 / 只读盘 / 无权限 / 被占用）统一转成
    :class:`StorageWriteError`，``str(exc)`` 即中文可行动提示；主文件保持
    上一版完整内容，不会出现半写文件。
    """
    judged = atomic_path_or_none(path)
    judged_data = atomic_bytes_or_none(data)
    if judged is None or judged_data is None:
        raise ValueError("invalid atomic write path/data")
    target = judged
    data = judged_data
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise StorageWriteError(describe_storage_failure(exc, target.parent)) from exc
    # 只读卷上 mkstemp 可能长时间阻塞，必须先快速失败。
    ensure_writable_directory(target.parent)

    try:
        fd, tmp_name = tempfile.mkstemp(
            prefix=target.name + ".", suffix=".tmp", dir=str(target.parent)
        )
    except OSError as exc:
        raise StorageWriteError(describe_storage_failure(exc, target)) from exc
    tmp = host_path(tmp_name)
    try:
        # 既有普通文件权限保留（mkstemp 默认 0600 会悄悄收紧
        # 0644/0755）；新文件保持 0600。符号链接目标被整体替换，
        # 不跟随写入链接指向的文件。
        try:
            if target.exists() and not target.is_symlink() \
                    and target.is_file():
                os.chmod(tmp, target.stat().st_mode & 0o777)
        except OSError:
            pass
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        _replace_with_retry(tmp, target)
    except BaseException as exc:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        if isinstance(exc, OSError) and not isinstance(exc, StorageWriteError):
            raise StorageWriteError(describe_storage_failure(exc, target)) from exc
        raise
    fsync_directory(target.parent)
    _cleanup_orphan_temps(target)


def atomic_write_text(path: str | os.PathLike[str], text: str, encoding: str = "utf-8") -> None:
    """Replace ``path`` with ``text`` atomically."""
    judged_text = atomic_text_or_none(text)
    judged_encoding = encoding_or_none(encoding)
    if judged_text is None or judged_encoding is None:
        raise ValueError("invalid atomic write text/encoding")
    try:
        raw = judged_text.encode(judged_encoding)
    except UnicodeEncodeError:
        raise ValueError("invalid atomic write text/encoding") from None
    atomic_write_bytes(path, raw)


def atomic_write_json(
    path: str | os.PathLike[str],
    payload: Any,
    *,
    trailing_newline: bool = False,
) -> None:
    """JSON 原子落盘唯一权威（backend-five11 分片D 收敛）。

    此前 kernels.plugin / mcp_client.store / upgrade.orchestrator /
    gateway.skill_runtime 各写一份临时文件+fsync+replace（plugin 那份
    还缺 fsync 与建目录）。统一走 atomic_write_bytes：建目录、fsync、
    目录 fsync、存储故障转 StorageWriteError（OSError 子类，既有
    ``except OSError`` 分支不变）。格式口径不变：ensure_ascii=False、
    indent=2；mcp_client 的尾随换行由参数保留。
    """
    text = json_payload_text_or_none(
        payload, indent=2, trailing_newline=trailing_newline)
    if text is None:
        raise ValueError("invalid JSON payload")
    atomic_write_text(path, text)


def save_ledger_state(store_path: Any, state: Dict[str, Any],
                      path: Any = None) -> None:
    """Ledger ``_save`` sole authority (ci-other-cluster-a14).

    Nine ai/data_ops ledgers each copied the same two lines
    (resolve own ``_store_path`` then ``atomic_write_json``);
    any copy drifting (path handling, write shape) makes the
    same state persist differently per ledger.  Callers pass
    their own ``_store_path`` callable (looked up at call time,
    so module-level patching still works) and keep a one-line
    delegate; the write itself lives only here.
    """
    atomic_write_json(store_path(path), state)


def _read_up_to(handle, limit: int) -> bytes:
    """Read at most ``limit`` bytes without preallocating ``limit``.

    ``BufferedReader.read(n)`` allocates an n-byte buffer up front,
    so ``read(64MiB + 1)`` on a 100-byte state file transiently
    allocated the full 64MiB cap on every bounded read (ci40266:
    streamed backup export peak pinned at ~67MB by the goals /
    employees bounded reads, defeating the streaming design).
    Chunked reads keep the same bound and the same bytes; peak is
    the actual content plus one chunk.
    """
    if limit <= 0:
        return b""
    chunks: list[bytes] = []
    remaining = limit
    while remaining > 0:
        chunk = handle.read(min(256 * 1024, remaining))
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def read_bounded_bytes(
    path: str | os.PathLike[str], max_bytes: int = _MAX_READ_BYTES
) -> bytes:
    """Bounded whole-file bytes read (single authority, backend A32).

    ``Path.read_bytes()`` materialises the whole file before any
    size judgement runs, so one oversize input OOMs the caller even
    when a MAX_BYTES check sits right after it. Read at most
    ``max_bytes + 1`` through the regular-file gate; oversize or
    non-regular raises ``StorageWriteError`` (an ``OSError``),
    missing raises ``FileNotFoundError`` unchanged.
    """
    target = host_path(os.fspath(path))
    last: OSError | None = None
    for attempt in range(_READ_ATTEMPTS):
        try:
            with _open_regular_read(target) as handle:
                raw = _read_up_to(handle, max_bytes + 1)
            if len(raw) > max_bytes:
                raise StorageWriteError(
                    f"无法读取「{target}」：文件过大，拒绝整份读入。")
            return raw
        except FileNotFoundError:
            raise
        except StorageWriteError:
            raise  # oversize/non-regular is deterministic; never retry
        except OSError as exc:
            last = exc
            if attempt + 1 >= _READ_ATTEMPTS:
                break
            time.sleep(min(_READ_RETRY_DELAY * (attempt + 1), 0.2))
    assert last is not None
    raise last


def read_prefix_bytes(path: str | os.PathLike[str], max_bytes: int) -> bytes:
    """Bounded prefix read (single authority, backend A33).

    ``Path.read_bytes()[:n]`` materialises the whole file just to
    keep a head slice. Read at most ``max_bytes`` through the
    regular-file gate; a longer file is not an error, the prefix
    is the answer. Missing raises ``FileNotFoundError`` unchanged.
    """
    with _open_regular_read(host_path(os.fspath(path))) as handle:
        return _read_up_to(handle, max_bytes)


def read_tail_bytes(path: str | os.PathLike[str], max_bytes: int) -> bytes:
    """Bounded tail read (single authority, backend A34).

    Log-tail readers used ``Path.read_bytes()`` then kept the last
    lines, materialising a multi-GB log to show 80 lines. Seek to
    ``size - max_bytes`` through the regular-file gate and read at
    most ``max_bytes``; a shorter file reads whole. Missing raises
    ``FileNotFoundError`` unchanged.
    """
    with _open_regular_read(host_path(os.fspath(path))) as handle:
        handle.seek(0, os.SEEK_END)
        size = handle.tell()
        handle.seek(max(0, size - max_bytes))
        return _read_up_to(handle, max_bytes)


def read_bounded_text(
    path: str | os.PathLike[str],
    max_bytes: int = _MAX_READ_BYTES,
    encoding: str = "utf-8",
    errors: str = "strict",
) -> str:
    """Bounded whole-file text read (single authority, backend A39).

    ``Path.read_text()`` materialises the whole file before any size
    judgement runs -- and a stat-first cap in front of it is only a
    TOCTOU check, not a read bound: the file can grow (or be swapped
    for a non-regular file) between stat and read. Read through
    ``read_bounded_bytes`` with the caller's existing cap (oversize /
    non-regular raises ``StorageWriteError``, an ``OSError`` existing
    handlers already catch; missing raises ``FileNotFoundError``).
    Decode keeps ``Path.read_text`` semantics: strict raises
    ``UnicodeDecodeError`` unchanged, ``errors`` passes through.
    """
    return read_bounded_bytes(path, max_bytes).decode(encoding, errors)


def _read_bounded_text(target: Path, max_bytes: int, encoding: str = "utf-8") -> str:
    """Bounded whole-file read with the replace-race short retry."""
    raw = read_bounded_bytes(target, max_bytes)
    try:
        return raw.decode(encoding)
    except UnicodeDecodeError:
        raise ValueError("invalid text encoding") from None


def load_json_file(
    path: str | os.PathLike[str],
    max_bytes: int = _MAX_READ_BYTES,
    encoding: str = "utf-8",
) -> Any:
    """Bounded whole-file JSON load (single authority, backend A30).

    ``json.load(open(...))`` materialises the whole file before any
    judgement runs, so a tampered/corrupt multi-GB store OOMs the
    gateway on startup. Read through the bounded reader first
    (oversize/non-regular raises ``StorageWriteError``, an
    ``OSError`` existing handlers already catch), then parse with
    stdlib semantics identical to ``json.load``.
    """
    import json as _json

    return _json.loads(_read_bounded_text(host_path(os.fspath(path)), max_bytes, encoding))


def _default_state(default_factory: Any) -> Dict[str, Any]:
    if not callable(default_factory):
        return {}
    try:
        made = default_factory()
    except Exception:  # noqa: BLE001 - garbage factory reads empty
        return {}
    return dict(made) if type(made) is dict else {}


def load_json_state(
    path: str | os.PathLike[str],
    default_factory: Callable[[], Dict[str, Any]],
) -> Dict[str, Any]:
    """读 JSON 状态文件并与默认状态合并（唯一权威，backend-five10 D）。

    此前 gateway a2a/a2b/a3m/a3s 各写一份逐字相同的 load_state。
    不存在/损坏/非 dict 时返回默认空状态（不编数据）；存在时以默认
    为底、文件内容覆盖（新字段自动补齐）。
    """
    judged = atomic_path_or_none(path)
    if judged is None:
        return _default_state(default_factory)
    try:
        ok, raw = strict_json_loads(
            _read_bounded_text(judged, _MAX_STATE_BYTES))
    except (OSError, ValueError):
        return _default_state(default_factory)
    if not ok or type(raw) is not dict:
        return _default_state(default_factory)
    merged = _default_state(default_factory)
    merged.update(raw)
    return merged


def _principals_shape_ok(data: Any) -> bool:
    """Exact principals-store shape, shared by load and save.

    Save previously wrote garbage rows / secret extra keys that
    the next load then rejected, bricking the store.
    """
    if type(data) is not dict \
            or not set(data) <= {"version", "principals"}:
        return False
    version = data.get("version", 1)
    principals = data.get("principals")
    return type(principals) is dict \
        and len(principals) <= 100_000 \
        and type(version) is int and 1 <= version <= 999 \
        and all(principal_or_none(name) == name
                and type(row) is dict
                for name, row in principals.items())


def load_principals_store(
    path: str | os.PathLike[str],
    *,
    label: str,
    error_type: Callable[[str], Exception],
) -> Dict[str, Any]:
    """principals 记录库 fail-closed 读唯一权威（backend-five24）。

    gateway.totp 与 voice.voiceprint 此前逐字复制：文件不存在回
    空库，损坏/格式不对抛调用方绑定的错误类型（绝不回空库冒充
    无记录——那会把已注册凭据静默抹掉）。与 load_json_state 的
    损坏回默认口径刻意分离。
    """
    judged_error = error_type_or_default(error_type)
    judged_label = label_or_default(label)
    target = atomic_path_or_none(path)
    if target is None:
        raise judged_error(f"{judged_label}记录文件格式不对，拒绝读写")
    if not os.path.lexists(target):
        return {"version": 1, "principals": {}}
    if not target.is_file():
        # Directory/fifo/dangling symlink is a broken deployment,
        # not an empty store: reading empty would silently
        # unregister every principal.
        raise judged_error(f"{judged_label}记录文件格式不对，拒绝读写")
    try:
        ok, data = strict_json_loads(
            _read_bounded_text(target, _MAX_STATE_BYTES))
    except (OSError, ValueError) as exc:
        raise judged_error(
            f"{judged_label}记录文件损坏，拒绝读写") from exc
    if not ok:
        raise judged_error(f"{judged_label}记录文件损坏，拒绝读写")
    if not _principals_shape_ok(data):
        raise judged_error(f"{judged_label}记录文件格式不对，拒绝读写")
    return data


def save_principals_store(
    path: str | os.PathLike[str],
    data: Dict[str, Any],
    *,
    error_type: Callable[[str], Exception] | None = None,
    error_label: str = "",
) -> None:
    """principals 记录库落盘唯一权威（backend-five25，补 five24 读侧）。

    gateway.totp 与 voice.voiceprint 此前逐字复制：建目录、原子写、
    收紧权限。``error_type`` 给定时 OSError 转调用方绑定错误
    （totp 的 TotpStoreError 口径），不给时原样上抛（voiceprint 口径）。
    """
    from src.common.fs_permissions import chmod_owner_only

    target = atomic_path_or_none(path)
    text = json_payload_text_or_none(data, indent=None) \
        if _principals_shape_ok(data) else None
    if target is None or text is None:
        if error_type is None:
            raise ValueError("invalid principals store")
        raise error_type_or_default(error_type)(
            f"无法保存{label_or_default(error_label)}记录：数据形状不对")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(str(target), text)
        chmod_owner_only(str(target))
    except OSError as exc:
        if error_type is None:
            raise
        raise error_type_or_default(error_type)(
            f"无法保存{label_or_default(error_label)}记录："
            f"{exc_text_or_empty(exc)}") from exc


def get_principal_record(
    path: str | os.PathLike[str],
    principal: str,
    empty: Dict[str, Any],
    *,
    label: str,
    error_type: Callable[[str], Exception],
) -> Dict[str, Any]:
    """读一条 principals 记录（不存在返回空记录合并副本）。"""
    from src.common.json_codec import merge_known_fields

    judged = principal_or_none(principal)
    if judged is None:
        raise ValueError("invalid principal")
    data = load_principals_store(path, label=label, error_type=error_type)
    return merge_known_fields(
        data["principals"].get(judged),
        dict(empty) if type(empty) is dict else {})


def put_principal_record(
    path: str | os.PathLike[str],
    principal: str,
    record: Dict[str, Any],
    *,
    label: str,
    error_type: Callable[[str], Exception],
    save_error_type: Callable[[str], Exception] | None = None,
    save_error_label: str = "",
) -> None:
    """写一条 principals 记录（读-改-写，损坏库 fail-closed 不覆盖）。"""
    judged = principal_or_none(principal)
    if judged is None or type(record) is not dict \
            or json_payload_text_or_none(record, indent=None) is None:
        raise ValueError("invalid principal/record")
    data = load_principals_store(path, label=label, error_type=error_type)
    data["principals"][judged] = record
    save_principals_store(
        path, data, error_type=save_error_type, error_label=save_error_label)


def delete_principal_record(
    path: str | os.PathLike[str],
    principal: str,
    *,
    label: str,
    error_type: Callable[[str], Exception],
    save_error_type: Callable[[str], Exception] | None = None,
    save_error_label: str = "",
) -> bool:
    """删一条 principals 记录；原本不存在回 False 且不落盘。"""
    judged = principal_or_none(principal)
    if judged is None:
        raise ValueError("invalid principal")
    data = load_principals_store(path, label=label, error_type=error_type)
    if judged not in data["principals"]:
        return False
    del data["principals"][judged]
    save_principals_store(
        path, data, error_type=save_error_type, error_label=save_error_label)
    return True


@contextmanager
def json_ledger_write_txn(
    path: str | os.PathLike[str],
    *,
    lock: Any,
    description: str,
) -> Iterator[None]:
    """整份 JSON 账本 read-modify-write 的唯一写事务口径。

    原子写只保证文件不写坏（读者见旧版或新版），进程内
    ``threading.Lock`` 只串行化同进程线程；两个进程并发
    「读全量 → 改 → 整份覆盖」时后写者仍静默覆盖先写者
    （2026-12-25 双进程实测：外部请求 profile、RSS 失败计数
    均丢更新）。调用方必须把 ``_load`` 放在本事务**内**、
    ``_save`` 也在内，整段 RMW 才被跨进程串行化；只锁写
    一步（旧 ``save_json_state`` 式）救不了读后被覆盖。
    锁文件 ``<path>.lock`` 长期存在、内容无意义，进程退出
    由内核释放；等待超时抛 ``TimeoutError`` 不静默续写。
    """
    judged = atomic_path_or_none(path)
    judged_lock = lock_or_none(lock)
    if judged is None or judged_lock is None:
        raise ValueError("invalid ledger path/lock")
    with judged_lock:
        with exclusive_file_lock(f"{judged}.lock", description=description):
            yield


def save_json_state(
    path: str | os.PathLike[str],
    state: Dict[str, Any],
    *,
    lock: Any,
    description: str,
) -> None:
    """JSON 状态落盘唯一权威：进程内锁 + 跨进程文件锁 + 原子写。"""
    text = json_payload_text_or_none(state, indent=2, sort_keys=True) \
        if type(state) is dict else None
    if text is None:
        raise ValueError("invalid JSON state")
    with json_ledger_write_txn(path, lock=lock, description=description):
        atomic_write_text(path, text)


class JsonDocumentStoreMixin:
    """版本化 JSON 文档 store 唯一权威（backend-five19 分片 B）。

    gateway.skill_store / skill_bindings 此前逐字复制
    _empty/_load/_write_document（仅文档键、空值类型、中文标签与
    异常类不同）。子类以类属性绑定：``_document_key``、
    ``_document_empty_value``（list/dict 工厂）、``_document_label``、
    ``_document_shape``、``_document_error``，并提供 ``VERSION`` 与
    ``path``。口径只此一处：文件不存在回空文档；形状不可识别立即
    抛错；瞬时占用/半截文件短重试（3 次）后抛错——绝不返回空库
    假装没数据（与 load_json_state 的 fail-open 空状态口径不同，
    刻意分离）。写入走 atomic_write_json 唯一权威。
    """

    VERSION: int
    path: str
    _document_key: str = ""
    _document_empty_value: Callable[[], Any] = dict
    _document_label: str = ""
    _document_shape: str = ""
    _document_error: type = RuntimeError
    _document_read_attempts: int = 3

    def _judged_document(self):
        error = error_type_or_default(self._document_error)
        target = atomic_path_or_none(self.path)
        key = label_or_default(self._document_key)
        empty_factory = self._document_empty_value
        if target is None or not key or type(self.VERSION) is not int \
                or not 1 <= self.VERSION <= 999 \
                or not (empty_factory is list or empty_factory is dict):
            raise error("文档 store 形状不可识别，拒绝读写。")
        return (target, key, label_or_default(self._document_label),
                label_or_default(self._document_shape), error)

    def _empty_document(self) -> Dict[str, Any]:
        _target, key, _label, _shape, _error = self._judged_document()
        return {"version": self.VERSION, key: self._document_empty_value()}

    def _load_document(self, *, strict: bool = True) -> Dict[str, Any]:
        """读取整份文档；读不懂就抛错，绝不返回"空库"假装没数据。"""
        _ = exact_bool(strict)
        target, key, label, shape, error = self._judged_document()
        if not os.path.lexists(target):
            return self._empty_document()
        if not target.is_file():
            raise error(
                f"{label}格式不可识别：{target}"
                f"（期望 {shape} 结构）。")
        last_error: BaseException | None = None
        # retry-check-b: tampered attempts crashed range() / skipped read.
        for _ in range(read_attempts_or_default(self._document_read_attempts)):
            try:
                ok, raw = strict_json_loads(
                    _read_bounded_text(target, _MAX_STATE_BYTES))
                version = raw.get("version", self.VERSION) \
                    if type(raw) is dict else None
                if not ok or type(raw) is not dict \
                        or type(raw.get(key)) is not type(
                            self._document_empty_value()) \
                        or type(version) is not int \
                        or not 1 <= version <= 999:
                    raise error(
                        f"{label}格式不可识别：{target}"
                        f"（期望 {shape} 结构）。")
                return raw
            except error:
                raise
            except (OSError, ValueError) as exc:
                last_error = exc
                continue
        raise error(
            f"{label}读取失败：{target}"
            f"（{exc_text_or_empty(last_error)}）。"
            "本次操作未执行。"
        )

    def _write_document(self, document: Dict[str, Any]) -> None:
        from src._time import utc_now_iso_z

        target, _key, label, _shape, error = self._judged_document()
        if type(document) is not dict:
            raise error(f"{label}写入失败：文档形状不对。本次修改没有落盘。")
        document = dict(document)
        document["version"] = self.VERSION
        document["updated_at"] = utc_now_iso_z()
        if json_payload_text_or_none(document, indent=2) is None:
            raise error(f"{label}写入失败：文档形状不对。本次修改没有落盘。")
        try:
            atomic_write_json(target, document)
        except OSError as exc:
            raise error(
                f"{label}写入失败：{target}（{exc_text_or_empty(exc)}）。"
                "本次修改没有落盘。"
            ) from exc
