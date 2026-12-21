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

__all__ = ["CodedError"]


class CodedError(Exception):
    """HTTP-ish status + 稳定 code + 中性 message 三件套。"""

    def __init__(
        self, status_code: int, code: str, message: str, **extra: Any
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.extra = extra

    def detail(self) -> Dict[str, str]:
        return {"code": self.code, "message": self.message}

    def http_exception(self) -> Any:
        """翻译成 FastAPI HTTPException 的唯一出口（backend-five18 B）。

        routines/teach/tasks_api/workflow 此前各写一份
        ``HTTPException(status_code=exc.status_code, detail=...)``。
        fastapi 延迟导入，common 冷导入不付费。
        """
        from fastapi import HTTPException

        return HTTPException(status_code=self.status_code, detail=self.detail())
