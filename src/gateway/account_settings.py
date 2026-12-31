"""账号面本机策略开关（当前只有"允许自助注册"）。

为什么单独一个 JSON 文件，而不是塞进账号树
------------------------------------------
账号树描述"谁在什么位置、持有什么作用域"；本机开关描述"这台机器开不开放
自助注册"，两者生命周期不同（备份/迁移凭据包不应带走策略位）。单独存一份
小文件可以在 file / sqlite 两种身份后端下保持一致行为，且不需要改账号树
schema 与备份格式。

写入走"临时文件 + ``os.replace``"：要么旧内容，要么新内容，不会留下半截 JSON。
"""
from __future__ import annotations

import json
import os
import threading
from typing import Any, Dict, Optional

from src.common.atomic_write import (
    atomic_write_text,
    exclusive_file_lock,
    read_text_with_retry,
)

#: 产品默认值：自助注册默认开启（主账号可随时关闭）。
DEFAULT_ALLOW_SELF_REGISTRATION = True

#: 显式覆盖路径；测试用隔离实例时指向临时目录，避免污染仓库数据。
SETTINGS_FILE_ENV = "JARVIS_ACCOUNT_SETTINGS_FILE"
_KEY = "allow_self_registration"

_lock = threading.Lock()


def _settings_path() -> str:
    from ..common.data_paths import data_store_path

    return data_store_path("account_settings.json", env_var=SETTINGS_FILE_ENV)


def load_settings() -> Dict[str, Any]:
    """读策略文件；文件不存在/损坏时返回空字典（调用方走默认值）。"""
    try:
        if os.path.getsize(_settings_path()) > 1_048_576:
            return {}
        text = read_text_with_retry(_settings_path())
    except OSError:
        return {}
    from ..common.settings_value import judged_settings_document
    raw = judged_settings_document(text)
    # settings-check-b: only known keys with judged values survive
    # a read; unknown/unbounded stored keys are not rewritten
    # forever on the next save (source file untouched by reads).
    from ..common.settings_value import judged_account_settings

    return judged_account_settings(raw)


def allow_self_registration() -> bool:
    # lock-check-c: only a real bool is honoured; "false"/[] garbage
    # in the settings file falls back to the product default instead
    # of bool() lying in either direction.
    value = load_settings().get(_KEY, DEFAULT_ALLOW_SELF_REGISTRATION)
    return value if isinstance(value, bool) else DEFAULT_ALLOW_SELF_REGISTRATION


def _set_setting(key: str, value: Any) -> Dict[str, Any]:
    """策略键持久化唯一判定（backend-five23）：两 setter 此前逐字
    复制锁+读改写；返回写入后的完整策略，不覆盖其他键。"""
    path = _settings_path()
    with _lock:
        with exclusive_file_lock(f"{path}.lock", description="账号策略"):
            settings = load_settings()
            settings[key] = value
            atomic_write_text(
                path,
                json.dumps(settings, ensure_ascii=False, indent=2, sort_keys=True),
            )
    return settings


def set_allow_self_registration(allow: bool) -> Dict[str, Any]:
    """持久化开关，返回写入后的完整策略。"""
    if not isinstance(allow, bool):
        raise ValueError("allow_self_registration 须为布尔值")
    return _set_setting(_KEY, allow)


#: 离席锁闲置超时（秒）的设置键；0 = 关闭闲置锁。取值域与夹取见
#: ``src.gateway.idle_lock``（0 或 60..28800），这里只做存取，不校验。
_IDLE_LOCK_TIMEOUT_KEY = "idle_lock_timeout_seconds"


def idle_lock_timeout_seconds() -> Optional[int]:
    """持久化的闲置超时；未设置时回 None（调用方走 env/默认值）。"""
    from ..common.lock_value import idle_timeout_int_or_none

    # lock-check-c: bool/float/str stored values are garbage, not 1/60.
    return idle_timeout_int_or_none(load_settings().get(_IDLE_LOCK_TIMEOUT_KEY))


def set_idle_lock_timeout_seconds(seconds: int) -> Dict[str, Any]:
    """持久化闲置超时，返回写入后的完整策略。"""
    from ..common.lock_value import idle_timeout_int_or_none

    judged = idle_timeout_int_or_none(seconds)
    if judged is None:
        raise ValueError("idle_lock_timeout_seconds 须为 0 或 60..28800 整数秒")
    return _set_setting(_IDLE_LOCK_TIMEOUT_KEY, judged)
