"""统一解析本地持久化的落盘路径。

为什么需要这个入口
==================
此前每个 store 各自读环境变量，而且各自只认其中一部分（``CONVERSATION_DB_PATH``
/ ``MEMORY_DB_PATH`` / ``JARVIS_WORKSPACE_ROOT`` / ``JARVIS_MODEL_CONFIG_DB``
/ ``JARVIS_KNOWLEDGE_DB`` …）。于是只设 ``JARVIS_DATA_DIR`` 时，会话库、记忆库、
员工名册、目标状态仍然写回仓库根目录：一套"数据目录"被拆成好几处，隔离脚本
以为已经干净，实际仍在污染共享开发目录。

所有新增的、需要落盘的存储都必须经过 ``resolve_store_path``，不要再自己拼
路径、也不要再自己读这些环境变量。

优先级（从高到低）
------------------
1. 单个存储的显式环境变量（``env_var``，例如 ``CONVERSATION_DB_PATH``）；
2. ``JARVIS_WORKSPACE_ROOT``（仅工作区类存储，``workspace=True``；安装版启动器
   把它指向 ``<data>/workspace``，这是既有契约）；
3. ``JARVIS_DATA_DIR``（数据根）；
4. 各存储的历史默认值（源码模式不设置任何变量时，维持现有位置不变）。
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional, Union

from .atomic_write import atomic_write_bytes
from .env_compat import get_env
from .path_value import (
    env_name_or_none,
    exact_bool,
    path_text_or_none,
    store_filename_or_none,
)

logger = logging.getLogger(__name__)

DATA_DIR_ENV = "JARVIS_DATA_DIR"
WORKSPACE_ROOT_ENV = "JARVIS_WORKSPACE_ROOT"

PathLike = Union[str, "os.PathLike[str]"]

_MAX_LEGACY_MIGRATION_BYTES = 512 * 1024 * 1024


def repo_root() -> Path:
    """源码/安装树根目录（``src/common/data_paths.py`` 的上两级）。"""
    return Path(__file__).resolve().parents[2]


def data_dir_or_default() -> Path:
    """Data root, falling back to relative ``data`` (backend-five16).

    Sole authority for the gateway a2a/status ``_data_dir`` copies:
    ``data_root()`` when configured, else ``Path("data")``.
    """
    root = data_root()
    return Path(root) if root else Path("data")


def legacy_plugins_dir() -> Path:
    """仓库根下顶层遗留 ``plugins/`` 目录的唯一解析入口（宪章决定 ③ 收敛）。

    顶层 ``plugins/`` 是遗留插件集（与 V7 ``src/plugins/`` 是两套不同的
    系统：V7 由 ``plugins.path`` 配置，默认 ``"src/plugins"``）。
    此前三处代码各自用 ``Path(__file__).parents[N] / "plugins"`` 硬编码
    拼出同一目录；统一到这里，调用方不再自己算仓库根。
    """
    return repo_root() / "plugins"


def _env_path(name: Optional[str]) -> Optional[Path]:
    if name is None:
        return None
    judged = env_name_or_none(name)
    if judged is None:
        raise ValueError("invalid environment variable name")
    # 改名兼容：新名（JARVIS_*）优先，旧名（JARVIS_*）回退（见 env_compat）。
    raw = get_env(judged)
    if raw is None or (type(raw) is str and not raw.strip()):
        return None
    text = path_text_or_none(raw.strip() if type(raw) is str else raw)
    if text is None:
        raise ValueError("invalid path in environment")
    return Path(text).expanduser().resolve()


def _judged_filename(filename: str) -> str:
    judged = store_filename_or_none(filename)
    if judged is None:
        raise ValueError("invalid store filename")
    return judged


def _judged_path(value: PathLike) -> Path:
    judged = path_text_or_none(value)
    if judged is None:
        raise ValueError("invalid store path")
    return Path(judged).expanduser().resolve()


def data_root() -> Optional[Path]:
    """显式设置的 ``JARVIS_DATA_DIR``；未设置时返回 ``None``。

    与 :func:`resolve_store_path` 的区别：这里不提供任何回退。适用于"没有数据根
    就必须保持 fail-closed（不落盘）"的存储，例如身份 JSON 库 —— 它的历史语义
    是"未配置即不持久化"，不能被悄悄改成写 ``%LOCALAPPDATA%``。
    """
    return _env_path(DATA_DIR_ENV)


def default_data_file(
    filename: str, legacy_default: Optional[PathLike] = None
) -> Optional[str]:
    """数据根下的文件路径；没有数据根时返回 ``legacy_default``（可为 ``None``）。"""
    judged = _judged_filename(filename)
    root = data_root()
    if root is not None:
        return str(root / judged)
    if legacy_default is None:
        return None
    return str(_judged_path(legacy_default))


def resolve_store_path(
    filename: str,
    legacy_default: PathLike,
    *,
    env_var: Optional[str] = None,
    workspace: bool = False,
) -> str:
    """返回某个存储文件的绝对路径。

    Args:
        filename: 落在数据根下的文件名（如 ``conversation_store.db``）。
        legacy_default: 所有覆盖都未设置时使用的历史默认路径。
        env_var: 该存储自身的显式覆盖变量（最高优先级）。
        workspace: 该存储是否属于工作区域（员工/目标/产物/执行日志）。
            为 ``True`` 时 ``JARVIS_WORKSPACE_ROOT`` 优先于 ``JARVIS_DATA_DIR``，
            与安装版启动器的既有行为保持一致。
    """
    judged = _judged_filename(filename)
    if type(workspace) is not bool:
        raise ValueError("invalid workspace flag")
    explicit = _env_path(env_var)
    if explicit is not None:
        return str(explicit)

    if exact_bool(workspace):
        workspace_root = _env_path(WORKSPACE_ROOT_ENV)
        if workspace_root is not None:
            return str(workspace_root / judged)

    data_root = _env_path(DATA_DIR_ENV)
    if data_root is not None:
        return str(data_root / judged)

    return str(_judged_path(legacy_default))


def workspace_store_path(
    filename: str, *, env_var: Optional[str] = None
) -> str:
    """工作区类存储默认路径唯一权威（backend-five14 分片 C）。

    此前 13 个模块各手算 ``repo_root``（dirname 三连）再拼
    ``resolve_store_path(filename, <root>/.<filename>, workspace=True)``。
    本出口收敛该形状：显式 env > JARVIS_WORKSPACE_ROOT >
    JARVIS_DATA_DIR > 仓库根隐藏文件，口径与逐处手写版逐字一致。
    """
    judged = _judged_filename(filename)
    return resolve_store_path(
        judged,
        repo_root() / f".{judged}",
        env_var=env_var,
        workspace=True,
    )


def data_store_path(
    filename: str,
    *,
    env_var: Optional[str] = None,
    workspace: bool = False,
) -> str:
    """``data/<filename>`` 历史默认形状唯一权威（backend-five15）。

    此前 16 处各写 ``resolve_store_path(filename,
    os.path.join("data", filename), env_var=..., workspace=...)``。
    优先级与逐处手写版逐字一致（显式 env > 工作区根（workspace
    时）> 数据根 > 相对 ``data/`` 默认）。
    """
    judged = _judged_filename(filename)
    return resolve_store_path(
        judged,
        os.path.join("data", judged),
        env_var=env_var,
        workspace=workspace,
    )


def hidden_repo_store_path(
    filename: str, *, env_var: Optional[str] = None
) -> str:
    """仓库根隐藏文件默认形状唯一权威（backend-five15）。

    历史默认 ``<repo_root>/.jarvis_<filename>``（model_hub 等）；
    与 :func:`workspace_store_path` 的 ``.<filename>`` + workspace
    口径不同，不可混用。permission_center 同形属审批核销面，
    本批不碰、保留其手写版。
    """
    judged = _judged_filename(filename)
    return resolve_store_path(
        judged,
        repo_root() / f".jarvis_{judged}",
        env_var=env_var,
    )


def legacy_store_filename(filename: str) -> str:
    """改名前的文件名（``jarvis_foo`` → ``liuhao_foo``）。

    改名只改了前缀，含义未变；非 ``jarvis_`` 开头的文件名原样返回
    （无旧名可回退）。
    """
    judged = _judged_filename(filename)
    if judged.startswith("jarvis_"):
        return "liuhao_" + judged[len("jarvis_"):]
    return judged


def migrate_legacy_store_file(new_path: str, legacy_path: str) -> bool:
    """把改名前的旧数据文件一次性迁移复制到新路径。

    新文件不存在、旧文件存在时，把旧文件内容原子复制到新路径，返回 True。
    复制失败只记日志、不抛异常——调用方仍可直接读旧文件（“读旧名”兜底），
    迁移失败绝不能阻断启动。旧文件复制后保留在原处（不删除用户数据；
    新文件一旦存在即优先，旧文件不再被读）。
    """
    new_judged = path_text_or_none(new_path)
    legacy_judged = path_text_or_none(legacy_path)
    if new_judged is None or legacy_judged is None:
        return False
    if os.path.exists(new_judged):
        return False
    if not os.path.exists(legacy_judged):
        return False
    try:
        # Bounded read: a tampered/huge legacy file must not be
        # loaded whole into memory during startup migration.
        # Read at most limit+1 (path-check-f): a getsize check
        # alone races a growing/swapped file into an unbounded
        # read_bytes.
        with open(legacy_judged, "rb") as handle:
            payload = handle.read(_MAX_LEGACY_MIGRATION_BYTES + 1)
        if len(payload) > _MAX_LEGACY_MIGRATION_BYTES:
            logger.warning("legacy store migration skipped: file too large")
            return False
        atomic_write_bytes(new_judged, payload)
    except Exception as exc:  # noqa: BLE001 - 迁移失败不阻断，只记日志
        logger.warning(
            "legacy store migration failed (%s)", type(exc).__name__
        )
        return False
    logger.info("legacy store migrated")
    return True


def effective_store_read_path(new_path: str, legacy_path: str | None) -> str:
    """某存储的读路径：新文件在就读新文件；新文件不在、旧文件在时先尝试
    一次性迁移复制（成功则读新文件，失败则直接读旧文件）；两边都不在
    时读新文件（调用方按“空库”处理）。写路径永远是 ``new_path``，
    调用方不得把读到的旧路径当写路径。
    """
    new_judged = path_text_or_none(new_path)
    if new_judged is None:
        raise ValueError("invalid store path")
    if os.path.exists(new_judged):
        return new_judged
    legacy_judged = path_text_or_none(legacy_path) if legacy_path else None
    if legacy_judged and legacy_judged != new_judged \
            and os.path.exists(legacy_judged):
        if migrate_legacy_store_file(new_judged, legacy_judged):
            return new_judged
        return legacy_judged
    return new_judged
