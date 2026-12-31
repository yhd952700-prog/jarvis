"""网关启动清单——后台线程的单一 registry（治理 B-10，2026-12-19）。

此前 lifespan 里三条后台线程（指标评估 / 本地排程器宿主 / 对话链
预热）的名字、daemon 属性散写在各 ``threading.Thread(...)`` 调用
点，heartbeat 等周期作业又散在 tasks 各模块注册——启动时到底起
了什么、谁负责，没有一处能看全。本清单是线程面的唯一登记：
gateway/main.py 建线程时名字/daemon 一律取自此处（target 与
宽限/重试逻辑不变），守卫测试锁定清单与调用点一致、防再散。

周期作业面（heartbeat/email_poll/routine_triggers/bot_patrol
间隔链 + 每日作业 + 可选组）的单一清单在
``src/tasks/local_handlers.py`` 的 ``local_job_manifest()`` /
``optional_job_group_manifest()``，注册与播种都由清单驱动。

零依赖模块：gateway 顶层导入不拉重链。
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StartupThread:
    key: str
    thread_name: str
    daemon: bool
    purpose: str
    owner_module: str

    def __post_init__(self) -> None:
        from .manifest_value import clean_text

        for field in ("key", "thread_name", "purpose", "owner_module"):
            if clean_text(getattr(self, field)) is None:
                raise ValueError(f"StartupThread.{field} 形状无效")
        if not isinstance(self.daemon, bool):
            raise ValueError("StartupThread.daemon 须为真 bool")


#: lifespan 后台线程（顺序 = 启动顺序；指标评估在就绪前起，
#: 排程器宿主与对话链预热在核心就绪后延后起，宽限逻辑在 main）。
GATEWAY_STARTUP_THREADS = (
    StartupThread(
        key="metrics_evaluator",
        thread_name="metrics-evaluator",
        daemon=True,
        purpose="指标采集→告警评估闭环（15s）",
        owner_module="src.gateway.main",
    ),
    StartupThread(
        key="local_scheduler_host",
        thread_name="local-scheduler-host",
        daemon=True,
        purpose="延后托管 LocalScheduler（heartbeat/提醒/周期作业，"
                "文件锁+DB 宿主租约防双跑）",
        owner_module="src.tasks.scheduler_host",
    ),
    StartupThread(
        key="chat_stack_warmup",
        thread_name="chat-stack-warmup",
        daemon=True,
        purpose="首屏后预热对话链/名册/追踪/指标 + 开机自检回滚",
        owner_module="src.gateway.main",
    ),
)


def startup_thread(key: object) -> StartupThread:
    if type(key) is not str:
        raise KeyError(type(key).__name__)
    for entry in GATEWAY_STARTUP_THREADS:
        if entry.key == key:
            return entry
    raise KeyError(key)


__all__ = ["StartupThread", "GATEWAY_STARTUP_THREADS", "startup_thread"]
