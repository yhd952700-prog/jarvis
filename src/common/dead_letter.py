"""死信钩子注册唯一权威单出口（判定 TS、执行 append）。

tasks.local_scheduler 与 workers.process_supervisor 此前各写
一份逐字相同的 ``on_dead_letter``（callable 校验 + 追加钩子表）
与同一 ``DeadLetterHook`` 类型别名。双引擎 242A 把判定束搬
TS 唯一权威 ``sidecar/src/dead-letter-judgement.ts``（IPC
``hooks.dead_letter``，global_legacy 信封，Paperclip MIT
validator 判定形，上游不复制，enterprise/ee 不碰）：callable
门（非 callable 抛旧文案 ValueError）、钩子表属性探针、
append 计划，旧序短路——非 callable 绝不探钩子表。此前
Python 判定已删，本模块只做旧序分阶段探针薄适配：
hook→table→append，typed facts 进 IPC（callable 布尔/探针
错误源），hook 对象、表内容、异常原文不进 IPC 本地回填；
append 执行留 Python 探针（返回值丢弃、回 None，旧行为保）。
核心不可用 fail-closed 上抛，绝不本地编造判定。钩子触发
时机与载荷仍归各自调度/监督逻辑。

生产调用方：tasks/local_scheduler、workers/process_supervisor
（tasks/local_handlers 注册）。
"""

from __future__ import annotations

import logging
from typing import Any, Callable

from src.common.callback_value import copy_for_hook, judged_callbacks

__all__ = [
    "DeadLetterHook",
    "DeadLetterHooksMixin",
    "fire_dead_letter_hooks",
]

logger = logging.getLogger(__name__)


def fire_dead_letter_hooks(table: Any, info: Any) -> None:
    """死信触发唯一出口（hook-check）。

    篡改表（str/None/数字）读空不崩死信路径；垃圾条目不触发；
    重复身份只触发一次、封顶（judged_callbacks 快照，触发期
    注册不放大本轮）；每 hook 拿载荷副本，改写不污染后继
    hook 与本体；hook 异常只记类型名，不回滚死信。
    """
    for hook in judged_callbacks(table):
        try:
            hook(copy_for_hook(info))
        except Exception as exc:  # noqa: BLE001 - 死信已落盘
            logger.warning(
                "dead-letter hook failed: %s", type(exc).__name__)


DeadLetterHook = Callable[[dict[str, Any]], None]


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.dead_letter_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    verdict = judge("dead_letter", GLOBAL_SPACE, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"dead_letter probe {source} failed "
            "without a captured error")
    return verdict


class DeadLetterHooksMixin:
    """持 ``_dead_letter_hooks`` 表的对象：注册死信回调。"""

    _dead_letter_hooks: list[DeadLetterHook]

    def on_dead_letter(self, hook: DeadLetterHook) -> None:
        """注册死信回调（重试/上限耗尽时调用，入参为状态快照）。"""
        errors: dict[str, BaseException] = {}
        is_callable: bool | None = None
        try:
            is_callable = callable(hook)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["hook_probe"] = exc
        verdict = _judge(
            {"phase": "hook", "is_callable": is_callable,
             "error_source": "hook_probe" if errors else None},
            errors)
        if verdict.get("action") == "raise_not_callable":
            raise ValueError("on_dead_letter() needs a callable")
        if verdict.get("action") != "continue":
            raise TypeError(
                "dead_letter hook verdict unexpected: "
                f"{verdict.get('action')!r}")

        errors = {}
        table: Any = None
        try:
            table = self._dead_letter_hooks
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["table_probe"] = exc
        verdict = _judge(
            {"phase": "table",
             "error_source": "table_probe" if errors else None},
            errors)
        if verdict.get("action") != "continue":
            raise TypeError(
                "dead_letter table verdict unexpected: "
                f"{verdict.get('action')!r}")
        if type(table) is not list:
            # hook-check: tampered table reads empty, never
            # AttributeError on append
            table = []
            self._dead_letter_hooks = table

        errors = {}
        try:
            table.append(hook)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["append_probe"] = exc
        verdict = _judge(
            {"phase": "append",
             "error_source": "append_probe" if errors else None},
            errors)
        if verdict.get("action") != "registered":
            raise TypeError(
                "dead_letter append verdict unexpected: "
                f"{verdict.get('action')!r}")
        # hook-check: duplicate identity / unbounded growth
        # normalised away (same judged table firing uses)
        self._dead_letter_hooks = judged_callbacks(table)
