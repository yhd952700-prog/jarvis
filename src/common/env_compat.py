"""环境变量 / 配置键 / 数据目录改名兼容层（LIUHAO → JARVIS）。

改名映射（机械执行）把 ``LIUHAO_*`` → ``JARVIS_*``、``liuhao.*`` →
``jarvis.*``、``D:\\LiuHaoData`` → ``D:\\JarvisData`` 等；但已安装的老版本
仍按旧名写环境变量、配配置键、落数据目录。本模块是**唯一**集中处理旧名
回退的地方，新名优先、旧名作回退，不逐文件打补丁：

- 环境变量：:func:`get_env` —— ``JARVIS_*`` 未设则读 ``LIUHAO_*``。
- 配置键：:func:`resolve_config_key` —— ``jarvis.*`` 未配则认 ``liuhao.*``。
- 数据目录：:func:`platform_data_dir` —— 新目录不存在、旧目录存在时用
  旧目录（不丢数据）；两边都不存在时用新目录。
- 线上目录安全边界：:func:`live_data_dirs` / :func:`live_install_dirs`
  —— 新旧两个目录都要当作“线上”来防误删/防覆盖。

.. warning::
    本文件**故意**保留 ``LIUHAO_`` / ``liuhao`` / ``LiuHao`` 字面量作旧名
    回退，机械改名脚本必须跳过本文件（见改名脚本的排除表），否则回退失效。
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Mapping, Optional, Tuple

from src.common.compat_value import (
    judged_config_key,
    judged_dir_path,
    judged_env_name,
    judged_home_parts,
)

NEW_ENV_PREFIX = "JARVIS_"
LEGACY_ENV_PREFIX = "LIUHAO_"
NEW_CONFIG_PREFIX = "jarvis."
LEGACY_CONFIG_PREFIX = "liuhao."

# 旧数据目录（仅作回退 / 安全边界，见 platform_data_dir / live_*_dirs）。
LEGACY_WINDOWS_DATA_SUBDIR = ("LiuHao", "data")
NEW_WINDOWS_DATA_SUBDIR = ("Jarvis", "data")
LEGACY_POSIX_DATA_SUBDIR = "liuhao"
NEW_POSIX_DATA_SUBDIR = "jarvis"


def legacy_env_name(new_name: str) -> str:
    """新环境变量名对应的旧名（``JARVIS_FOO`` → ``LIUHAO_FOO``）。"""
    judged = judged_env_name(new_name)
    if judged is None:
        raise ValueError("环境变量名形状无效")
    new_name = judged
    if new_name.startswith(NEW_ENV_PREFIX):
        return LEGACY_ENV_PREFIX + new_name[len(NEW_ENV_PREFIX):]
    return new_name


def new_env_name(legacy_name: str) -> str:
    """旧环境变量名对应的新名（``LIUHAO_FOO`` → ``JARVIS_FOO``）。"""
    judged = judged_env_name(legacy_name)
    if judged is None:
        raise ValueError("环境变量名形状无效")
    legacy_name = judged
    if legacy_name.startswith(LEGACY_ENV_PREFIX):
        return NEW_ENV_PREFIX + legacy_name[len(LEGACY_ENV_PREFIX):]
    return legacy_name


def get_env(name: str, default: Optional[str] = None) -> Optional[str]:
    """读环境变量：新名优先，旧名回退。

    ``name`` 为新名（``JARVIS_*``）时：先读新名，未设（或空串）再读旧名
    （``LIUHAO_*``）；``name`` 本身就是旧名时直接读它。调用方一律传新名。
    """
    judged = judged_env_name(name)
    # env-check: exact bounded default; evil subclass never rides.
    if type(default) is not str or len(default) > 65536:
        default = None
    if judged is None:
        return default
    name = judged
    from src.common.env_value import judged_env_raw
    raw = judged_env_raw(os.environ.get(name))
    if raw is not None:
        return raw
    counterpart = (
        legacy_env_name(name)
        if name.startswith(NEW_ENV_PREFIX)
        else new_env_name(name)
    )
    if counterpart != name:
        raw = judged_env_raw(os.environ.get(counterpart))
        if raw is not None:
            return raw
    return default


def legacy_config_key(new_key: str) -> str:
    """新配置键对应的旧键（``jarvis.foo`` → ``liuhao.foo``）。"""
    judged = judged_config_key(new_key)
    if judged is None:
        raise ValueError("配置键形状无效")
    new_key = judged
    if new_key.startswith(NEW_CONFIG_PREFIX):
        return LEGACY_CONFIG_PREFIX + new_key[len(NEW_CONFIG_PREFIX):]
    return new_key


def resolve_config_key(
    mapping: Mapping[str, Any], key: str, default: Any = None
) -> Any:
    """从配置映射读键：新键优先，旧键回退。"""
    judged_key = judged_config_key(key)
    if type(mapping) is not dict or judged_key is None:
        return default
    key = judged_key
    if key in mapping:
        return mapping[key]
    legacy = legacy_config_key(key)
    if legacy != key and legacy in mapping:
        return mapping[legacy]
    return default


def new_or_legacy_dir(new: Path, legacy: Path) -> Path:
    """新目录优先；新目录不存在、旧目录存在时用旧目录；都没有时用新目录。"""
    judged_new = judged_dir_path(new)
    judged_legacy = judged_dir_path(legacy)
    if judged_new is None or judged_legacy is None:
        raise ValueError("目录路径形状无效")
    new, legacy = judged_new, judged_legacy
    if new.exists():
        return new.resolve()
    if legacy.exists():
        return legacy.resolve()
    return new.resolve()


def app_data_dir(base: Optional[Path] = None) -> Path:
    """``%LOCALAPPDATA%``（或主目录）下的 ``<App>/data``：新名优先、旧名回退。

    供 ``logging_config`` / ``kernels.identity._persistence`` 这类“以
    ``LOCALAPPDATA or home`` 为基”的解析点使用（它们历史上不用 XDG 路径）。
    """
    if base is not None:
        judged_base = judged_dir_path(base)
        if judged_base is None:
            raise ValueError("目录路径形状无效")
        base = judged_base
    base = base or Path(os.environ.get("LOCALAPPDATA") or Path.home())
    return new_or_legacy_dir(base / "Jarvis" / "data", base / "LiuHao" / "data")


def legacy_home_subdir(*parts: str) -> Path:
    """老版本主目录隐藏落点（``~/.liuhao/...``），只作迁移来源与失败回退。"""
    judged = judged_home_parts(parts)
    if judged is None:
        raise ValueError("旧目录子段形状无效")
    return Path.home().joinpath(".liuhao", *judged)


def legacy_selfupgrade_state_root() -> Path:
    """老版本自升级状态根（``D:\\LiuHaoSelfUpgrade``），只作回退。"""
    return Path(r"D:\LiuHaoSelfUpgrade")


def legacy_test_install_roots() -> Tuple[Path, ...]:
    """老版本自装测试安装根，只作白名单回退。"""
    return (Path(r"D:\LiuHaoTest"), Path(r"D:\LiuHaoSmoke"))


def legacy_test_data_roots() -> Tuple[Path, ...]:
    """老版本自装测试数据根，只作白名单回退。"""
    return (Path(r"D:\LiuHaoTestData"), Path(r"D:\LiuHaoSmoke"))


def platform_data_dir() -> Path:
    """本机默认数据目录（新名优先、旧目录回退）。

    优先级：显式 ``JARVIS_DATA_DIR`` > 显式 ``LIUHAO_DATA_DIR`` >
    平台默认新目录（``%LOCALAPPDATA%\\Jarvis\\data`` /
    ``$XDG_DATA_HOME/jarvis``）；新目录不存在、旧目录
    （``%LOCALAPPDATA%\\LiuHao\\data`` / ``$XDG_DATA_HOME/liuhao``）存在
    时用旧目录（老安装数据不丢、不迁移）；两边都不存在时用新目录。
    """
    explicit = get_env("JARVIS_DATA_DIR")
    if explicit and explicit.strip():
        return Path(explicit.strip()).expanduser().resolve()
    # 平台基目录唯一权威 platformdirs（src.common.platform_dirs 单出口，
    # 第十四批分片 A 删手写 _platform_base）；macOS 旧 ~/.local/share
    # 落点作回退候选基目录，数据不丢。
    from src.common.platform_dirs import legacy_user_data_bases, user_data_base

    def _pair(base: Path) -> Tuple[Path, Path]:
        if os.name == "nt":
            return (base.joinpath(*NEW_WINDOWS_DATA_SUBDIR),
                    base.joinpath(*LEGACY_WINDOWS_DATA_SUBDIR))
        return base / NEW_POSIX_DATA_SUBDIR, base / LEGACY_POSIX_DATA_SUBDIR

    pairs = [_pair(user_data_base())]
    pairs += [_pair(base) for base in legacy_user_data_bases()]
    for new_dir, _legacy_dir in pairs:
        if new_dir.exists():
            return new_dir.resolve()
    for _new_dir, legacy_dir in pairs:
        if legacy_dir.exists():
            return legacy_dir.resolve()
    return pairs[0][0].resolve()


def live_data_dirs() -> Tuple[Path, Path]:
    """线上数据目录（新 + 旧）：安全边界检查必须同时防两者。"""
    return (Path(r"D:\JarvisData"), Path(r"D:\LiuHaoData"))


def live_install_dirs() -> Tuple[Path, Path]:
    """线上安装目录（新 + 旧）：安全边界检查必须同时防两者。"""
    return (Path(r"D:\Jarvis"), Path(r"D:\LiuHao"))


def legacy_live_data_dir() -> Path:
    """老版本线上数据目录（``D:\\LiuHaoData``），只作安全边界回退。"""
    return live_data_dirs()[1]


def legacy_live_install_dir() -> Path:
    """老版本线上安装目录（``D:\\LiuHao``），只作安全边界回退。"""
    return live_install_dirs()[1]
