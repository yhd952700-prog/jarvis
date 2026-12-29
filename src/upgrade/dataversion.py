"""数据 schema 版本标记与降级守卫。

为什么需要它
------------
数据库文件本身不带「写它的代码支持到哪一代」的信息。0.1.0 直接打开 0.1.1
的数据目录不会报错，只会把新表/新字段当不存在（会话列表显示为空），看起来
是「数据丢了」，实际是旧代码在静默读新数据。这类问题必须显式化：

* 新版本在升级成功后往数据目录写 ``data-schema.json``，记录 schema 版本
  与写入者版本；
* 旧版本（或任何 ``DATA_SCHEMA_VERSION`` 更低的代码）读到更高版本的数据时，
  升级/降级入口一律拒绝，必须显式确认 ``--allow-data-downgrade`` 才继续。

标记只增不减：降级确认后仍保留较高版本号，避免「降级一次就把证据抹掉」。
标记本身是普通 JSON，会随数据目录一起被升级前快照与回滚覆盖。
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from src.common.atomic_write import atomic_write_text
from src.common.compat_value import (
    judged_dir_path, judged_marker_timestamp, judged_required_field)
from src.common.upgrade_value import read_marker_json_file
from src.common.version_value import (
    judged_flag, judged_marker_text,
    judged_schema_version, judged_version_text, version_ge)

from .errors import DataSchemaError

#: 当前代码能安全读写的数据 schema 版本。改数据库结构时必须同步 +1。
DATA_SCHEMA_VERSION = 2
DATA_SCHEMA_FILENAME = "data-schema.json"
_SCHEMA_NAME = "jarvis.data-schema/1"
#: 改名（LIUHAO → JARVIS）前写入的旧 schema 名。只读兼容、永不新写；字段
#: 语义与新名一致，不认它会把完好的老标记误判为损坏并拒绝启动。下一次
#: stamp_data_schema 即重写为新名。
_LEGACY_SCHEMA_NAME = "liuhao.data-schema/1"
_ACCEPTED_SCHEMA_NAMES = (_SCHEMA_NAME, _LEGACY_SCHEMA_NAME)


@dataclass(frozen=True)
class DataSchemaState:
    schema: str
    version: int
    written_by: str
    updated_at: str

    def __post_init__(self) -> None:
        # 直构同判定：垃圾标记绝不照存（version_value 唯一权威）。
        if type(self.schema) is not str or \
                self.schema not in _ACCEPTED_SCHEMA_NAMES:
            raise ValueError("schema 无效")
        if judged_schema_version(self.version) is None:
            raise ValueError("version 无效")
        if judged_marker_text(self.written_by) is None or (
                self.written_by
                and judged_required_field(self.written_by) is None):
            raise ValueError("written_by 必须是文本")
        if judged_marker_timestamp(self.updated_at) is None:
            raise ValueError("updated_at 必须是真实时间")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema": self.schema,
            "version": self.version,
            "written_by": self.written_by,
            "updated_at": self.updated_at,
        }


def marker_path(data_dir: str | Path) -> Path:
    directory = judged_dir_path(data_dir)
    if directory is None:
        raise DataSchemaError("数据目录路径形状无效，拒绝定位数据版本标记。")
    return directory / DATA_SCHEMA_FILENAME


def read_data_schema(data_dir: str | Path) -> Optional[DataSchemaState]:
    """读取数据 schema 标记；没有标记时返回 ``None``（0.1.0 及更早的数据）。

    标记损坏时不静默放行：损坏本身可能是写到一半或被人为改动，继续升级会
    把问题带进备份，所以直接报错让用户先处理数据目录。
    """
    directory = judged_dir_path(data_dir)
    if directory is None:
        raise DataSchemaError("数据目录路径形状无效，拒绝读取数据版本标记。")
    path = directory / DATA_SCHEMA_FILENAME
    status, raw = read_marker_json_file(path)
    if status == "missing":
        return None
    if status != "ok" or raw is None:
        raise DataSchemaError(
            f"数据版本标记无法读取或解析（{path}）。"
            "请先恢复数据目录备份，或人工确认该文件后删除。")
    if raw.get("schema") not in _ACCEPTED_SCHEMA_NAMES:
        raise DataSchemaError(
            f"数据版本标记格式不正确（{path}）：schema 必须是 {_SCHEMA_NAME}"
            f"（或改名前旧名 {_LEGACY_SCHEMA_NAME}）。")
    version = judged_schema_version(raw.get("version"))
    if version is None:
        raise DataSchemaError(f"数据版本标记中的 version 无效（{path}）。")
    written_by = judged_marker_text(raw.get("written_by"))
    if written_by and judged_required_field(written_by) is None:
        written_by = None
    updated_at = judged_marker_timestamp(raw.get("updated_at"))
    if written_by is None or updated_at is None:
        raise DataSchemaError(
            f"数据版本标记字段格式不正确（{path}）："
            "written_by/updated_at 必须是文本")
    return DataSchemaState(
        schema=_SCHEMA_NAME,
        version=version,
        written_by=written_by,
        updated_at=updated_at,
    )


def stamp_data_schema(
    data_dir: str | Path,
    *,
    app_version: str,
    schema_version: int = DATA_SCHEMA_VERSION,
) -> DataSchemaState:
    """升级成功后打标；版本号只增不减。"""
    judged = judged_schema_version(schema_version)
    writer = judged_marker_text(app_version)
    if writer is not None and (not writer.strip()
                               or judged_required_field(writer) is None):
        writer = None
    if judged is None or writer is None:
        raise DataSchemaError("数据版本标记参数无效。")
    current = read_data_schema(data_dir)
    version = max(current.version if current else 0, judged)
    state = DataSchemaState(
        schema=_SCHEMA_NAME,
        version=version,
        written_by=writer,
        updated_at=datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z"),
    )
    path = marker_path(data_dir)
    if path.is_symlink():
        raise DataSchemaError("数据版本标记是符号链接，拒绝写穿。")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise DataSchemaError(
            f"数据目录无法创建（{type(exc).__name__}），拒绝打标。") from None
    atomic_write_text(
        path, json.dumps(state.to_dict(), ensure_ascii=False, indent=2) + "\n"
    )
    return state


def target_data_schema(
    release_schema: Optional[int],
    *,
    release_version: str,
    current_version: str,
) -> int:
    """目标版本声明的数据 schema 版本。

    旧发布清单没有 ``data_schema_version``：升级/同版本沿用当前代码的版本；
    降级到这种旧包时保守按 schema 1 处理（守卫之前的数据格式）。
    """
    if release_schema is not None:
        judged = judged_schema_version(release_schema)
        if judged is None:
            raise DataSchemaError("目标版本声明的数据 schema 版本无效。")
        return judged
    # version-check e: bare packaging parsing crashed on a
    # giant digit segment (ValueError, not InvalidVersion) and
    # accepted labelled local segments; judgement delegates to
    # version_value, garbage conservatively reads schema 1.
    if judged_version_text(current_version) is None \
            or judged_version_text(release_version) is None:
        return 1
    if version_ge(current_version, release_version) \
            and not version_ge(release_version, current_version):
        return 1
    return DATA_SCHEMA_VERSION


def ensure_data_readable(
    data_dir: str | Path,
    *,
    target_schema: int,
    allow_downgrade: bool = False,
) -> Optional[DataSchemaState]:
    """目标版本能否读取现有数据；不能则抛出需要显式确认的错误。"""
    judged_target = judged_schema_version(target_schema)
    if judged_target is None:
        raise DataSchemaError("目标 schema 版本无效。")
    state = read_data_schema(data_dir)
    if state is None or state.version <= judged_target:
        return state
    if judged_flag(allow_downgrade):
        return state
    writer = state.written_by or "更高版本"
    raise DataSchemaError(
        f"数据目录已由更高版本写入（schema v{state.version}，写入者 {writer}），"
        f"目标版本只支持 schema v{judged_target}。继续会让旧代码静默读取新数据"
        "（典型表现：会话列表为空、新字段不可见），已拒绝升级。"
        "确认要降级请加 --allow-data-downgrade，并先备份数据目录。"
    )
