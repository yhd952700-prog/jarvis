"""单实例锁：同一份数据目录只允许一个网关进程。

为什么需要它
------------
双击两次快捷方式、托盘与命令行各起一个、以及「上次关了窗口但进程没退」
都会走到同一条路上：第二个网关照样启动，端口自动换一个，然后两个进程同时
写同一份 SQLite（对话、审计、模型配置、提醒队列）。SQLite 一个库只能容一个
写者，两个进程同时写——表现是随机的 ``database is locked``、审计链写坏、提醒重复，而且用户完全看不出根因。

这里用**操作系统级文件锁**（portalocker 为唯一 OS 文件锁原语权威，
2026-12-19 全球扩展第六批分片 B 真替换手写平台分支）：
进程活着就持有，进程被杀/崩溃时由内核自动释放，不会留下"僵尸锁"。

两个锁文件：

* ``<root>/run/instance.lock`` —— 真正的互斥（只有持有者能写数据）；
* ``<root>/run/instance.json`` —— 持有者元信息（pid / 地址 / 启动时间），
  让第二个实例能告诉用户「它已经在 http://127.0.0.1:8080 跑着」。

元信息只用于**提示**，任何判定都必须以锁本身为准：文件可以被伪造，锁不能。
"""

from __future__ import annotations

import json
import math
import os
import secrets
from pathlib import Path
from typing import Any, Dict, Optional

import portalocker

from .env_compat import get_env
from .lock_value import (
    holder_or_empty,
    lock_name_or_none,
    lock_root_or_none,
    lock_subdir_or_none,
    pid_or_none,
    single_line_or_none,
)

#: 显式指定实例根（启动器会把它指向数据目录）。
INSTANCE_ROOT_ENV = "JARVIS_INSTANCE_ROOT"

#: 测试/排障时用这个变量把锁放到临时目录，避免和真实实例互斥。
INSTANCE_DIR_ENV = "JARVIS_INSTANCE_DIR"


def instance_root(default: str | os.PathLike[str]) -> Path:
    """解析「实例归属」的根目录。

    优先级：``JARVIS_INSTANCE_ROOT`` > ``JARVIS_DATA_DIR`` > 调用方给的默认值。
    归一化到绝对路径，保证从不同 cwd 启动的两个进程算出同一个锁。
    """
    for name in (INSTANCE_ROOT_ENV, "JARVIS_DATA_DIR"):
        # 改名兼容：新名优先，旧名回退（见 env_compat）。
        raw = (get_env(name) or "").strip()
        if raw:
            return Path(raw).expanduser().resolve()
    judged = lock_root_or_none(default)
    if judged is None:
        raise ValueError("invalid instance root")
    return judged.resolve()


class InstanceLockBusy(Exception):
    """锁被另一个活着的进程持有。``holder`` 可能为空（元信息未写成）。"""

    def __init__(self, holder: Optional[Dict[str, Any]] = None) -> None:
        super().__init__("instance lock is held by another process")
        self.holder = holder or {}

    def describe(self) -> str:
        """给用户看的一句话（不暴露内部实现）。"""
        holder = holder_or_empty(self.holder)
        pid = pid_or_none(holder.get("pid"))
        url = single_line_or_none(holder.get("url"))
        started = single_line_or_none(holder.get("started_at")) or (
            holder.get("started_at")
            if type(holder.get("started_at")) in (int, float)
            and math.isfinite(float(holder.get("started_at")))
            else None
        )
        bits = []
        if pid:
            bits.append(f"pid={pid}")
        if url:
            bits.append(str(url))
        if started:
            bits.append(f"启动于 {started}")
        detail = "，".join(bits)
        head = "贾维斯已经在运行"
        if detail:
            head += f"（{detail}）"
        return (
            head
            + "。为避免两个进程同时写同一份数据，本次启动已退出；"
            "如需重启，请先关闭已经运行的那个贾维斯。"
        )


class InstanceGuardUnavailable(Exception):
    """锁文件本身不可用（数据目录只读、磁盘满、权限不足）——fail-closed。"""


class InstanceLock:
    """进程生命周期内持有的单实例锁。"""

    def __init__(
        self,
        root: str | os.PathLike[str],
        *,
        subdir: str = "run",
        name: str = "instance",
    ) -> None:
        override = (os.environ.get(INSTANCE_DIR_ENV) or "").strip()
        judged_root = lock_root_or_none(override or root)
        judged_subdir = lock_subdir_or_none(subdir)
        judged_name = lock_name_or_none(name)
        if judged_root is None or judged_subdir is None or judged_name is None:
            raise ValueError("invalid instance lock path")
        base = judged_root.resolve() if override else judged_root
        self._dir = base / judged_subdir if judged_subdir else base
        self._lock_path = self._dir / f"{judged_name}.lock"
        self._meta_path = self._dir / f"{judged_name}.json"
        self._fd: Optional[int] = None

    # ------------------------------------------------------------------
    # 持有 / 释放
    # ------------------------------------------------------------------
    def acquire(self) -> None:
        """非阻塞获取；被占用抛 :class:`InstanceLockBusy`，目录不可用抛
        :class:`InstanceGuardUnavailable`。
        """
        if self.held:
            return
        self._fd = None
        try:
            self._dir.mkdir(parents=True, exist_ok=True)
            if self._dir.is_symlink() or self._lock_path.is_symlink():
                raise InstanceGuardUnavailable(
                    "单实例锁路径是符号链接，已拒绝启动，避免锁住/写坏链接目标。"
                )
            flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
            fd = os.open(self._lock_path, flags, 0o600)
        except OSError as exc:
            raise InstanceGuardUnavailable(
                f"无法创建单实例锁文件 {self._lock_path}（{exc}）。"
                "数据目录可能只读或被其它程序占用；为避免两个进程同时写坏数据，"
                "已拒绝启动。"
            ) from exc
        try:
            if os.fstat(fd).st_size == 0:
                os.write(fd, b"0")
            portalocker.lock(fd, portalocker.LOCK_EX | portalocker.LOCK_NB)
        except portalocker.AlreadyLocked as exc:
            os.close(fd)
            raise InstanceLockBusy(self.read_holder()) from exc
        except (portalocker.LockException, OSError) as exc:
            os.close(fd)
            if isinstance(exc, OSError) and _is_contended(exc):
                raise InstanceLockBusy(self.read_holder()) from exc
            raise InstanceGuardUnavailable(
                f"无法锁定 {self._lock_path}（{exc}）。已拒绝启动，避免两个进程"
                "同时写同一份数据。"
            ) from exc
        self._fd = fd

    def release(self) -> None:
        fd, self._fd = self._fd, None
        if type(fd) is not int or fd < 0:
            return
        try:
            portalocker.unlock(fd)
        except (portalocker.LockException, OSError):
            pass
        try:
            os.close(fd)
        except OSError:
            pass

    def __enter__(self) -> "InstanceLock":
        self.acquire()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()

    @property
    def held(self) -> bool:
        return type(self._fd) is int and self._fd >= 0

    # ------------------------------------------------------------------
    # 元信息（仅用于提示）
    # ------------------------------------------------------------------
    def publish(self, **info: Any) -> None:
        """把持有者信息写成 JSON；失败不影响锁本身（提示不是安全边界）。"""
        payload = holder_or_empty(
            {k: v for k, v in info.items() if v is not None}
        )
        tmp = None
        try:
            self._dir.mkdir(parents=True, exist_ok=True)
            if self._dir.is_symlink():
                return
            data = json.dumps(
                payload, ensure_ascii=False, indent=2, allow_nan=False
            ).encode("utf-8")
            # Random O_EXCL tmp: a predictable name lets a planted
            # symlink redirect the write onto a victim file.
            for _ in range(8):
                tmp = self._dir / f".{self._meta_path.name}.{secrets.token_hex(8)}.tmp"
                try:
                    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                    break
                except FileExistsError:
                    continue
            else:
                return
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            os.replace(tmp, self._meta_path)
            tmp = None
        except (OSError, ValueError):
            pass
        finally:
            if tmp is not None:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass

    def clear_metadata(self) -> None:
        try:
            self._meta_path.unlink(missing_ok=True)
        except OSError:
            pass

    def read_holder(self) -> Dict[str, Any]:
        def _no_dup(pairs):
            out = {}
            for key, value in pairs:
                if key in out:
                    raise ValueError("duplicate holder key")
                out[key] = value
            return out

        def _no_const(_value):
            raise ValueError("non-finite holder constant")

        try:
            if self._meta_path.is_symlink():
                return {}
            with open(self._meta_path, "rb") as fh:
                raw = fh.read(65_537)
            if len(raw) > 65_536:
                return {}
            return holder_or_empty(
                json.loads(
                    raw.decode("utf-8"),
                    object_pairs_hook=_no_dup,
                    parse_constant=_no_const,
                )
            )
        except (OSError, ValueError, UnicodeDecodeError):
            return {}

    def probe(self) -> Optional[Dict[str, Any]]:
        """不长期持有地探测：空闲返回 ``None``，被占用返回持有者信息。

        实现是「能拿到锁就说明空闲，随即释放」。探测本身会短暂持有锁，
        但同一进程不会在此之上再长期持有，因此不存在自锁。
        """
        try:
            self.acquire()
        except InstanceLockBusy as busy:
            return busy.holder or {}
        except InstanceGuardUnavailable:
            # 锁不可用不是"已在运行"；交给真正的启动流程报错。
            return None
        self.release()
        return None


def _is_contended(exc: OSError) -> bool:
    """区分「锁被别的进程拿着」与「目录/权限不可用」。

    锁冲突本身由 portalocker 翻译成 ``AlreadyLocked``；这里只兜占位字节
    写入等裸 ``OSError``（Windows 上写被锁字节抛 EACCES/winerror 33，
    POSIX 上是 EAGAIN/EWOULDBLOCK）。
    """
    winerror = getattr(exc, "winerror", None)
    if winerror in (32, 33):
        return True
    return getattr(exc, "errno", None) in (11, 13, 35)


__all__ = [
    "INSTANCE_DIR_ENV",
    "INSTANCE_ROOT_ENV",
    "InstanceGuardUnavailable",
    "InstanceLock",
    "InstanceLockBusy",
    "instance_root",
]
