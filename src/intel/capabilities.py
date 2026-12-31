"""能力缺口对照适配层：判定唯一权威在 TS 核心，本模块只做形状转换。

**唯一对照源**是 ``docs/capability-map.md``（不允许凭候选仓库 README
猜本仓能力）：层级标题与表格行解析、状态严格四态（🟢 真接线 /
🟡 半成品 / 🔴 假实现 / ⚫ 完全没有）、证据只取表格写明的文件路径、
候选主题相关性匹配（泛化词不参与）、全量缺口记录与 note 文案，判定已
真移植到 ``sidecar/src/intel-capability.ts``（Paperclip MIT validator
判定形式，目录级许可核见 sidecar/NOTICE.md），Python 判定已删除
（4822 例差分对拍旧判定 0 不一致）。本模块保留 dataclass 形状与既有
函数签名，经 ``src/dual_engine/intel_capability.py`` 调 TS 核心；
能力地图文件读取、GitHub 抓取、缺口落盘与报告组装仍是 Python 单一
真相。找不到能力地图时直接抛 ``FileNotFoundError``，不退回关键词
扫描，也不编造。核心不可用时 fail-closed 抛错：绝不编造缺口记录、
绝不本地猜相关性。
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.common.atomic_write import read_bounded_text
from src.intel.models import Candidate, GapRecord, GapStatus

CAPABILITY_MAP_RELATIVE = "docs/capability-map.md"


@dataclass(frozen=True)
class CapabilityRow:
    """能力地图里的一行。"""

    row_id: str
    layer: str
    title: str
    state: GapStatus
    state_label: str
    evidence: str
    file_paths: tuple[str, ...]


def _client(client: Any) -> Any:
    if client is not None:
        return client
    from src.dual_engine.intel_capability import default_client

    return default_client()


def _space(space_id: Any) -> str:
    from src.dual_engine.intel_capability import envelope_space_id

    return envelope_space_id(space_id)


def _row_payload(row: CapabilityRow) -> dict[str, Any]:
    return {
        "row_id": row.row_id,
        "layer": row.layer,
        "title": row.title,
        "state": row.state.value,
        "state_label": row.state_label,
        "evidence": row.evidence,
        "file_paths": list(row.file_paths),
    }


def _candidate_payload(candidate: Candidate) -> dict[str, Any]:
    return {
        "name": candidate.name,
        "description": candidate.description,
        "topics": list(candidate.topics),
        "repo_url": candidate.repo_url,
    }


def parse_capability_map(
    text: str,
    *,
    client: Any = None,
    space_id: Any = None,
) -> list[CapabilityRow]:
    """解析能力地图；无法识别的行直接跳过，不猜测状态（判定在 TS 核心）。"""
    result = _client(client).call(
        "parse", _space(space_id), {"text": text}
    )
    from src.common.intel_value import judged_capability_rows

    rows = judged_capability_rows(result)
    if rows is None:
        raise RuntimeError("capability core returned invalid rows")
    return [
        CapabilityRow(**{**row, "state": GapStatus(row["state"])})
        for row in rows
    ]


def load_capability_map(
    path: Path | str,
    *,
    client: Any = None,
    space_id: Any = None,
) -> list[CapabilityRow]:
    """读取并解析能力地图；文件不存在时明确报错。"""
    from src.common.scan_value import path_or_none

    try:
        judged_path = path_or_none(path)
    except ValueError:
        judged_path = None
    if judged_path is None:
        raise FileNotFoundError("能力对照唯一来源不存在；不会退回关键词扫描")
    map_path = judged_path
    if not map_path.is_file():
        raise FileNotFoundError(
            f"能力对照唯一来源不存在：{map_path}；不会退回关键词扫描或凭 README 猜测"
        )
    if map_path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError("能力地图过大")
    rows = parse_capability_map(
        read_bounded_text(map_path, 4 * 1024 * 1024), client=client, space_id=space_id
    )
    if not rows:
        raise ValueError(f"能力地图 {map_path} 中没有可解析的能力行")
    return rows


def select_relevant_rows(
    candidate: Candidate,
    rows: Sequence[CapabilityRow],
    *,
    client: Any = None,
    space_id: Any = None,
) -> list[CapabilityRow]:
    """按候选 topics/描述/名称挑相关能力行（判定在 TS 核心）。

    匹配对象是能力地图自己的标题、层级与证据路径，不读候选仓库 README。
    一个都匹配不上时返回空列表：报告会明确写「未在能力地图中定位到对应
    能力」，而不是拿泛化词硬凑出「缺失/半成品」再据此提建议。
    """
    result = _client(client).call(
        "select",
        _space(space_id),
        {
            "candidate": _candidate_payload(candidate),
            "rows": [_row_payload(row) for row in rows],
        },
    )
    from src.common.intel_value import judged_indices

    indices = judged_indices(result, len(rows))
    if indices is None:
        raise RuntimeError("capability core returned invalid indices")
    return [rows[index] for index in indices]


def build_gap_records(
    candidate: Candidate,
    rows: Sequence[CapabilityRow],
    assessed_at: str,
    *,
    map_path: str = CAPABILITY_MAP_RELATIVE,
    client: Any = None,
    space_id: Any = None,
) -> list[GapRecord]:
    """把一个候选与能力地图的对照写成 ``osi_gap_analysis`` 记录。

    全量行都落库（便于追溯），``relevant`` 标记只影响报告的展示与建议策略。
    判定在 TS 核心；核心不可用时 fail-closed 抛错，不编造缺口记录。
    """
    result = _client(client).call(
        "gaps",
        _space(space_id),
        {
            "candidate": _candidate_payload(candidate),
            "rows": [_row_payload(row) for row in rows],
            "assessed_at": assessed_at,
            "map_path": map_path,
        },
    )
    from src.common.intel_value import judged_gap_records

    records = judged_gap_records(
        result, repo_url=candidate.repo_url,
        assessed_at=assessed_at, count=len(rows))
    if records is None:
        raise RuntimeError("capability core returned invalid gap records")
    return [GapRecord(**record) for record in records]


__all__ = [
    "CAPABILITY_MAP_RELATIVE",
    "CapabilityRow",
    "build_gap_records",
    "load_capability_map",
    "parse_capability_map",
    "select_relevant_rows",
]
