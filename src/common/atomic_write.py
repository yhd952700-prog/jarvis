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
import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, Iterator

import portalocker

from .lock_value import lock_root_or_none, single_line_or_none, timeout_seconds_or_none
from .path_value import literal_glob_pattern_or_none
from .retry_value import read_attempts_or_default

#: ``os.replace`` 在 Windows 上会因目标文件正被别的句柄打开而失败
#: （WinError 5 / sharing violation）。这是**瞬态**冲突，短重试即可跨过；
#: 重试耗尽后仍然抛出，绝不把"没写进去"伪装成成功。
_REPLACE_ATTEMPTS = 8
_REPLACE_RETRY_DELAY = 0.05
_REPLACE_RETRY_CAP = 0.5

#: 跨实例写锁的默认等待上限（秒）。超时抛 ``TimeoutError``，不静默续写。
DEFAULT_LOCK_TIMEOUT_SECONDS = 15.0

#: 读取时的短重试：Windows 上另一个进程正在 ``os.replace`` 时，打开目标
#: 文件可能瞬时返回共享冲突（Errno 13）。只重试，不改变"读不到就报错"。
_READ_ATTEMPTS = 8
_READ_RETRY_DELAY = 0.02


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
    try:
        absolute = os.path.abspath(os.fspath(directory))
    except (TypeError, ValueError):
        return False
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
    text = str(exc).lower()
    return (
        "database is locked" in text
        or "database is busy" in text
        or "database table is locked" in text
    )


def describe_storage_failure(
    exc: BaseException, target: str | os.PathLike[str]
) -> str:
    """把底层 ``OSError`` / SQLite 故障翻译成一句中文可行动提示（含目标路径）。"""
    path = os.fspath(target)
    errno_value = getattr(exc, "errno", None)
    winerror = getattr(exc, "winerror", None)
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
        f"已成功写入的历史数据不受影响（原始错误：{exc}）。"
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
    errno_value = getattr(exc, "errno", None)
    winerror = getattr(exc, "winerror", None)
    if errno_value in (28, 30, 112) or winerror in (5, 19, 39, 112):
        return True
    text = str(exc).lower()
    return any(hint in text for hint in _STORAGE_HINTS)


def ensure_writable_directory(
    directory: str | os.PathLike[str], *, purpose: str = "数据目录"
) -> None:
    """只读卷上立即失败，避免后续临时文件创建阻塞。"""
    if volume_is_read_only(directory):
        raise StorageWriteError(
            f"无法写入{purpose}「{os.fspath(directory)}」：所在磁盘为只读。"
            "请解除磁盘写保护，或把数据目录改到可写磁盘后重试。"
            "已成功写入的历史数据不受影响。"
        )


def read_text_with_retry(
    path: str | os.PathLike[str], encoding: str = "utf-8"
) -> str:
    """读取整个文件，跨过 replace 造成的瞬时共享冲突。

    ``FileNotFoundError`` 原样抛出（调用方用它判断"还没有文件"）；其它
    ``OSError`` 短暂重试后仍失败则抛出，绝不返回半截内容。
    """
    last: OSError | None = None
    for attempt in range(_READ_ATTEMPTS):
        try:
            with open(path, "r", encoding=encoding) as handle:
                return handle.read()
        except FileNotFoundError:
            raise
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
    timeout = judged_timeout
    description = single_line_or_none(description, 64) or "文件"
    lock_path = os.fspath(judged_path)
    directory = os.path.dirname(os.path.abspath(lock_path))
    try:
        if directory:
            os.makedirs(directory, exist_ok=True)
        handle = open(lock_path, "a+b")
    except OSError as exc:
        raise StorageWriteError(describe_storage_failure(exc, lock_path)) from exc
    acquired = False
    try:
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
        handle.close()


def fsync_directory(directory: Path) -> None:
    """Best-effort durability for the rename itself."""
    try:
        fd = os.open(str(directory), os.O_RDONLY)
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
        candidates = list(target.parent.glob(pattern))
    except OSError:
        return
    min_age = 0.0 if os.name == "nt" else 300.0
    now = time.time()
    for candidate in candidates:
        try:
            if min_age and now - candidate.stat().st_mtime < min_age:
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
    target = Path(path)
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
    tmp = Path(tmp_name)
    try:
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
    atomic_write_bytes(path, text.encode(encoding))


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
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if trailing_newline:
        text += "\n"
    atomic_write_text(path, text)


def load_json_state(
    path: str | os.PathLike[str],
    default_factory: Callable[[], Dict[str, Any]],
) -> Dict[str, Any]:
    """读 JSON 状态文件并与默认状态合并（唯一权威，backend-five10 D）。

    此前 gateway a2a/a2b/a3m/a3s 各写一份逐字相同的 load_state。
    不存在/损坏/非 dict 时返回默认空状态（不编数据）；存在时以默认
    为底、文件内容覆盖（新字段自动补齐）。
    """
    try:
        raw = json.loads(read_text_with_retry(path))
    except (OSError, ValueError):
        return default_factory()
    if not isinstance(raw, dict):
        return default_factory()
    merged = default_factory()
    merged.update(raw)
    return merged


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
    target = Path(path)
    if not target.is_file():
        return {"version": 1, "principals": {}}
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise error_type(f"{label}记录文件损坏，拒绝读写：{exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("principals"), dict):
        raise error_type(f"{label}记录文件格式不对，拒绝读写")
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

    target = Path(path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(str(target), json.dumps(data, ensure_ascii=False))
        chmod_owner_only(str(target))
    except OSError as exc:
        if error_type is None:
            raise
        raise error_type(f"无法保存{error_label}记录：{exc}") from exc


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

    data = load_principals_store(path, label=label, error_type=error_type)
    return merge_known_fields(data["principals"].get(principal), empty)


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
    data = load_principals_store(path, label=label, error_type=error_type)
    data["principals"][principal] = record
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
    data = load_principals_store(path, label=label, error_type=error_type)
    if principal not in data["principals"]:
        return False
    del data["principals"][principal]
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
    with lock:
        with exclusive_file_lock(f"{path}.lock", description=description):
            yield


def save_json_state(
    path: str | os.PathLike[str],
    state: Dict[str, Any],
    *,
    lock: Any,
    description: str,
) -> None:
    """JSON 状态落盘唯一权威：进程内锁 + 跨进程文件锁 + 原子写。"""
    with json_ledger_write_txn(path, lock=lock, description=description):
        atomic_write_text(
            path,
            json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True),
        )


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

    def _empty_document(self) -> Dict[str, Any]:
        return {"version": self.VERSION,
                self._document_key: self._document_empty_value()}

    def _load_document(self, *, strict: bool = True) -> Dict[str, Any]:
        """读取整份文档；读不懂就抛错，绝不返回"空库"假装没数据。"""
        if not os.path.exists(self.path):
            return self._empty_document()
        last_error: BaseException | None = None
        # retry-check-b: tampered attempts crashed range() / skipped read.
        for _ in range(read_attempts_or_default(self._document_read_attempts)):
            try:
                with open(self.path, "r", encoding="utf-8") as handle:
                    raw = json.load(handle)
                if not isinstance(raw, dict) or not isinstance(
                    raw.get(self._document_key),
                    type(self._document_empty_value()),
                ):
                    raise self._document_error(
                        f"{self._document_label}格式不可识别：{self.path}"
                        f"（期望 {self._document_shape} 结构）。"
                    )
                return raw
            except (OSError, json.JSONDecodeError) as exc:
                last_error = exc
                continue
        raise self._document_error(
            f"{self._document_label}读取失败：{self.path}（{last_error}）。"
            "本次操作未执行。"
        )

    def _write_document(self, document: Dict[str, Any]) -> None:
        from src._time import utc_now_iso_z

        document["version"] = self.VERSION
        document["updated_at"] = utc_now_iso_z()
        try:
            atomic_write_json(self.path, document)
        except OSError as exc:
            raise self._document_error(
                f"{self._document_label}写入失败：{self.path}（{exc}）。"
                "本次修改没有落盘。"
            ) from exc
