"""审计 HWM（high-water-mark）计数器读写唯一权威（backend-five11 D）。

``audit_logger.CryptoAuditLogger`` 与 ``audit_policy`` 此前各写一份
逐字相同的 ``_load_hwm`` / ``_save_hwm``（含各自一份进程内写锁，
同进程两类并发保存时互不串行）。本模块是唯一实现，两处保留原名
委托；进程内写锁也收敛为一把。

口径不变：HWM 文件只存 ``entries_ever_written`` 计数、是遥测不是
审计证据；读写全程 fail-open（任何错误只告警、回落 0 / 原值，
绝不阻断审计写入）；保存时与盘上值取最大值单调合并，绝不写小；
落盘后收紧 0600（失败忽略）。
"""
from __future__ import annotations

import json
import logging
import os
import threading
from typing import Any, Optional

from src.common.atomic_write import atomic_write_text, exclusive_file_lock, read_text_with_retry

#: 进程内写锁（唯一一把）：多实例并发保存必须串行 + 取最大值，
#: 否则后写者会把计数写小。
_HWM_WRITE_LOCK = threading.Lock()


def _judged_counter(value: Any) -> Optional[int]:
    """Exact bounded non-negative counter or None (volatility-check).

    bool is an int subclass and huge ints pin the verdict
    TRUNCATED forever; neither is a counter this process wrote.
    Delegates the bound to health_value, the counter authority.
    """
    from src.common.health_value import judged_health_counter
    judged = judged_health_counter(value)
    return judged if judged is not None and judged >= 0 else None


def load_hwm(path: Optional[str], logger: Any) -> int:
    """Load the monotonic ``entries_ever_written`` counter from disk.

    Fail-open: ANY error (missing file, unreadable, malformed, wrong
    type) returns 0. The HWM file holds ONLY a counter and must NEVER
    influence a trust decision, so it is safe to ignore bad content.
    Duplicate keys take the monotonic max (volatility-check):
    last-write-wins let a tampered file roll 999 back to 1.
    """
    if not path or type(path) is not str:
        return 0
    try:
        def _pairs(pairs: Any) -> dict:
            merged: dict = {}
            for key, value in pairs:
                if key == "entries_ever_written" and key in merged:
                    judged = [_judged_counter(merged[key]),
                              _judged_counter(value)]
                    good = [v for v in judged if v is not None]
                    merged[key] = max(good) if good else value
                else:
                    merged[key] = value
            return merged

        data = json.loads(read_text_with_retry(path),
                          object_pairs_hook=_pairs)
        if isinstance(data, dict):
            judged = _judged_counter(data.get("entries_ever_written"))
            if judged is not None:
                return judged
        logger.warning(
            "HWM file %s has unexpected content; starting counter at 0",
            path,
        )
        return 0
    except FileNotFoundError:
        return 0
    except Exception as exc:  # noqa: BLE001 - fail-open on any HWM error
        try:
            logger.warning("Failed to load HWM file %s: %s", path, exc)
        except Exception:  # noqa: BLE001 - evil logger never crashes
            pass
        return 0


def save_hwm(path: Optional[str], current: int, lock: Any, logger: Any) -> int:
    """Persist ``entries_ever_written`` (telemetry only); return the
    merged value the caller should adopt (``current`` unchanged on
    no-path / any failure). Fail-open: ANY error is logged and
    swallowed so a bad/locked file can NEVER break audit logging.
    """
    if not path or type(path) is not str:
        return current
    if _judged_counter(current) is None and not (
            type(current) is int and current < 0):
        # Garbage current (float/bool/str/huge) must never poison
        # the file: a float written today reloads as 0 tomorrow,
        # silently rolling the counter back (volatility-check).
        return current
    try:
        lock.__enter__()
    except Exception:  # noqa: BLE001 - evil/None lock, fail-open
        return current
    try:
        with _HWM_WRITE_LOCK:
            try:
                with exclusive_file_lock(
                    f"{path}.lock", description="审计 HWM"
                ):
                    # 单调合并：另一个进程可能已经写到更高计数，绝不能写小。
                    value = max(current, load_hwm(path, logger))
                    atomic_write_text(
                        path,
                        json.dumps({"entries_ever_written": value}),
                    )
                    try:
                        os.chmod(path, 0o600)
                    except OSError:
                        pass
                    return value
            except Exception as exc:  # noqa: BLE001 - fail-open (telemetry)
                try:
                    logger.warning(
                        "Failed to save HWM file %s: %s", path, exc)
                except Exception:  # noqa: BLE001 - evil logger
                    pass
                return current
    finally:
        try:
            lock.__exit__(None, None, None)
        except Exception:  # noqa: BLE001 - evil lock, fail-open
            pass


__all__ = ["load_hwm", "save_hwm"]


class HwmSaveMixin:
    """审计类 HWM 读写委托唯一权威（backend-five16）。

    CryptoAuditLogger 与 AuditKernel 此前各写一份逐字相同的
    ``_load_hwm`` / ``_save_hwm`` 委托。logger 按子类模块名取，
    与此前各模块 ``logging.getLogger(__name__)`` 口径一致。
    """

    _hwm_path: Optional[str]
    _entries_ever_written: int
    _lock: Any

    def _load_hwm(self) -> int:
        """HWM 计数读取（hwm_counter 唯一权威，fail-open）。"""
        return load_hwm(self._hwm_path, logging.getLogger(type(self).__module__))

    def _save_hwm(self) -> None:
        """HWM 计数落盘（hwm_counter 唯一权威，单调合并、fail-open）。"""
        self._entries_ever_written = save_hwm(
            self._hwm_path, self._entries_ever_written, self._lock,
            logging.getLogger(type(self).__module__),
        )
