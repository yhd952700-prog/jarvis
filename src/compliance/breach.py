"""Breach 通知期限判定唯一权威在 TS 核心（双引擎第八十五批 A）。

GDPR（72 小时）与 HIPAA（60 天）此前各写一份逐字相同的
deadline 推导与窗口判定，后收至本模块 mixin；现判定真移植
``sidecar/src/breach-window.ts``（IPC ``breach.window``，
validator 判定形 after Paperclip MIT @76e93e69
packages/shared/src/validators/*，上游未检出未复制，
enterprise/ee 未碰），Python 旧判定全删，本模块只做适配：
breach 记录与 manager 表（id/描述/数据与 PHI 类别/主体数/
官员文本/通知状态）留 Python 单真相，只传 typed facts——
detected_at/notification_deadline/window_seconds/now 数值
事实 + found 布尔，breach_id/描述/类别/计数/文本不进 IPC。
窗口长度是各框架法规参数，经类属性声明；框架字段面不合并。
核心不可用抛错 fail-closed：不编造期限、不假报窗口内。
global_legacy 信封（进程全局判定）。
"""

from __future__ import annotations

import time
from typing import Any, ClassVar

__all__ = ["BreachDeadlineMixin", "BreachWindowMixin"]


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import breach_window as contract

    return contract.default_client().call(
        method, contract.GLOBAL_SPACE, params)


class BreachDeadlineMixin:
    """dataclass breach 记录：期限缺省为发现时刻 + 法规窗口。"""

    detected_at: float
    notification_deadline: float
    _notification_window_seconds: ClassVar[float]

    def __post_init__(self) -> None:
        from src.dual_engine.breach_window import numeric_fact

        fields = vars(self) if type(vars(self)) is dict else {}
        verdict = _judge("deadline", {
            "detected_at": numeric_fact(dict.get(fields, "detected_at")),
            "notification_deadline": numeric_fact(
                dict.get(fields, "notification_deadline")),
            "window_seconds": numeric_fact(
                self._notification_window_seconds),
        })
        # Tampered verdict fails closed: only a real bool decides,
        # only a true finite computed deadline is stored (a stored
        # inf/nan/container deadline would never read overdue).
        from src.common.deadline_value import computed_deadline_or_none

        if type(verdict) is not dict \
                or not isinstance(dict.get(verdict, "use_computed"), bool):
            raise ValueError("breach deadline verdict malformed")
        if verdict["use_computed"]:
            computed = computed_deadline_or_none(
                dict.get(verdict, "notification_deadline"))
            if computed is None:
                raise ValueError("breach deadline verdict malformed")
            self.notification_deadline = computed


class BreachWindowMixin:
    """持 ``_breaches`` 表的 manager：是否仍在通知窗口内。"""

    _breaches: dict[str, Any]

    def is_within_notification_window(self, breach_id: str) -> bool:
        from src.dual_engine.breach_window import numeric_fact

        # hipaa-check: exact store/id/row fields only; an evil
        # store or deadline property never fabricates a window.
        breach = None
        if type(self._breaches) is dict and type(breach_id) is str:
            row = dict.get(self._breaches, breach_id)
            try:
                fields = vars(row) if row is not None else {}
            except TypeError:
                fields = {}
            row_id = dict.get(fields, "breach_id", breach_id) \
                if type(fields) is dict else None
            if type(row_id) is str and row_id == breach_id:
                breach = row
        fields = vars(breach) if breach is not None else {}
        verdict = _judge("window", {
            "found": breach is not None,
            "now": numeric_fact(time.time()),
            "notification_deadline": numeric_fact(
                dict.get(fields, "notification_deadline")
                if breach is not None else 0.0),
        })
        # Only a real True is inside; "false"/tampered reads outside.
        from src.common.deadline_value import deadline_flag

        return deadline_flag(
            dict.get(verdict, "within")
            if type(verdict) is dict else None)
