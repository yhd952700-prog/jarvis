"""带稳定错误码的业务错误唯一权威（backend-five14 分片 C）。

此前六处各写一份逐字相同的 ``__init__(status_code, code,
message)`` 三件套（governance / task_ledger / agent_goal /
routines / workflow store / identity accounts，后者多 ``**extra``），
task_ledger 与 workflow store 还各写一份相同的 ``detail()``。
本类是唯一实现：子类只保留类名与 docstring（API 层按类名/
status_code/code 翻译 HTTP 的契约不变）。

基类语义不回退：原 ``RuntimeError`` 子类（agent_goal / routines）
以 ``class X(CodedError, RuntimeError)`` 保留 isinstance 口径。
刻意不并：model_config / ai_management / auth 的错误带
``detail``/``headers`` 字段，形状不同，不强并。
"""

from __future__ import annotations

from typing import Any, Dict

from src.common.error_value import judged_error_extra, judged_error_triple

__all__ = ["CodedError"]


class CodedError(Exception):
    """HTTP-ish status + 稳定 code + 中性 message 三件套。"""

    def __init__(
        self, status_code: int, code: str, message: str, **extra: Any
    ) -> None:
        # 垃圾形状 fail-closed 读中性兜底（error_value 唯一权威）：
        # 容器 status/code/message/extra 的 repr（含 secret）永不
        # 进 detail/HTTP 体，错误路径本身永不崩。
        status, judged_code, judged_message = judged_error_triple(
            status_code, code, message)
        super().__init__(judged_message)
        self.status_code = status
        self.code = judged_code
        self.message = judged_message
        self.extra = judged_error_extra(extra)

    def detail(self) -> Dict[str, str]:
        # 篡改属性复判，不原样回吐。
        _, code, message = judged_error_triple(
            getattr(self, "status_code", None),
            getattr(self, "code", None),
            getattr(self, "message", None))
        return {"code": code, "message": message}

    def http_exception(self) -> Any:
        """翻译成 FastAPI HTTPException 的唯一出口（backend-five18 B）。

        routines/teach/tasks_api/workflow 此前各写一份
        ``HTTPException(status_code=exc.status_code, detail=...)``。
        fastapi 延迟导入，common 冷导入不付费。
        """
        from fastapi import HTTPException

        status, _, _ = judged_error_triple(
            getattr(self, "status_code", None),
            getattr(self, "code", None),
            getattr(self, "message", None))
        return HTTPException(status_code=status, detail=self.detail())
