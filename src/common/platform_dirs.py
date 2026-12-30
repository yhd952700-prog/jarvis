"""平台用户数据基目录唯一权威（platformdirs 单出口）。

全球扩展第十四批分片 A：删三套手写平台基目录解析
（``env_compat._platform_base`` / ``device_sessions._data_dir`` /
``lan_relay._data_dir``），统一委托 platformdirs（MIT，锁 4.14.5，
oss-registry 原 used:no、src 零 import）：

- Windows：``%LOCALAPPDATA%``（已知文件夹解析，env 缺失亦可定位）；
- Linux：``$XDG_DATA_HOME`` 或 ``~/.local/share``，相对路径
  XDG_DATA_HOME 按 XDG 规范忽略（旧手写版原样采用、resolve 后随
  cwd 漂移，数据落点不确定）；
- macOS：``~/Library/Application Support``（旧手写版落
  ``~/.local/share`` 非平台惯例；该旧落点由
  :func:`legacy_user_data_bases` 作回退候选，数据不丢）。

本模块只给**基目录**；新/旧名子目录组合（``Jarvis/data`` /
``jarvis`` / ``LiuHao/data`` / ``liuhao``）与旧目录回退裁定仍归
``src.common.env_compat.platform_data_dir`` 唯一出口。platformdirs
只许本文件 import（等价测试 AST 守卫）。

Daily entry landed patrol-entry-wiring5: text-tools
``platform-dirs-check`` shows the user data base and the app data
dir for a pasted app name (real-backend cutover still owed).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Tuple

import platformdirs


def user_data_base() -> Path:
    """当前平台用户数据基目录（不含应用名子目录）。

    相对结果一律不采用：XDG 规范要求相对 ``XDG_DATA_HOME`` 忽略，
    但旧版 platformdirs 会原样返回相对路径，数据落点随 cwd 漂移
    （linux-check 2026-12-26 本机 4.2.0 实测）。非绝对结果在
    Linux/POSIX 回退 ``~/.local/share``，其余平台回退 home 下
    ``.local/share`` 同口径，绝不把相对路径交出去。
    """
    base = Path(platformdirs.user_data_dir())
    if base.is_absolute():
        return base
    return Path.home() / ".local" / "share"


def legacy_user_data_bases() -> Tuple[Path, ...]:
    """旧手写版基目录回退候选（与现行基目录不同才列）。

    旧版在所有非 Windows 平台都用 ``~/.local/share``；macOS 现行
    基目录改为 ``~/Library/Application Support`` 后，旧落点仍作
    回退候选（新目录不存在、旧目录存在时继续用旧目录）。Linux
    两者相同，不重复列；Linux 设 XDG_DATA_HOME 时旧基目录
    不是回退候选（否则会越过 XDG 落点抢先命中主目录旧目录）。
    """
    if sys.platform != "darwin":
        return ()
    legacy = Path.home() / ".local" / "share"
    if legacy == user_data_base():
        return ()
    return (legacy,)
