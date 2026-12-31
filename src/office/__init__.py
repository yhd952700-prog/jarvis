"""办公组候选薄切片（2026-12-23，140cov-B B01-B06）。

存量权威不重造：日历存储 src/calendar_ledger、转写/分离 src/voice、
纪要抽取 skills/general-meeting-notes、OCR src/ocr、发票金额选取
src/calendar_ledger/ledger（TS 判定）、审批 src/ai/approval。
本包只补真缺口的后端薄层，零新依赖，Space 隔离 fail-closed；
对外发送/签署恒审批门，本包无发送/签署通道。
"""
from __future__ import annotations


class OfficeError(ValueError):
    """办公薄切片非法输入/状态（fail-closed）。"""


def require_space(space_id) -> str:
    from src.common.office_value import space_id_or_none

    space = space_id_or_none(space_id)
    if space is None:
        raise OfficeError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def require_text(value, field: str, *, max_len: int = 4000) -> str:
    from src.common.office_value import exact_text

    text = exact_text(value, max_len, multiline=True)
    if text is None:
        if type(value) is str and len(value.strip()) > max_len:
            raise OfficeError(f"{field} 过长（上限 {max_len}）")
        raise OfficeError(f"{field} 不能为空")
    return text
