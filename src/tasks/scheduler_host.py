"""在网关进程内托管本地排程器。

为什么需要它
------------
``LocalScheduler``（时间点任务 / 指数退避重试 / 死信）过去只在
``python -m src.workers.scheduler`` 里 ``run()``。而用户实际启动产品的两条路
——双击桌面向导（``src/desktop``）与 ``scripts/start_jarvis.py`` ——都只拉起
网关和前端，**没有任何进程调用 ``LocalScheduler.run()``**。结果是：

* 聊天里创建的提醒会正常写进 ``reminders.db`` 并往 ``local_scheduler.db``
  入队，但队列永远没人消费 —— 到点不响，也没有任何报错；
* 心跳、更新检查、情报周报同理。

这个模块把排程器交给网关进程托管，让"打开产品"就等于"排程器在跑"。

为什么还要一把锁
----------------
排程器假设**一个数据库只有一个运行者**（启动时 ``recover_expired_leases(
force=True)`` 会回收所有仍标记 running 的行）。编码为多进程运行会互相抢走
对方正在执行的任务。所以真正 ``run()`` 之前必须先拿到
``<实例根>/run/local_scheduler.lock``：

* 桌面单进程：网关拿到锁并运行 —— 这正是要修的那条断链；
* supervisor 部署：``jarvis-scheduler`` 与网关都会尝试，先到者运行，另一个
  记一条 INFO 后跳过，不会双跑；
* 进程被杀：内核自动释放锁，不会留下僵尸锁。
"""

from __future__ import annotations
from src.common.policy_value import OFF_WORDS

import asyncio
import concurrent.futures
import logging
import os
import time
from pathlib import Path
from typing import Optional, Union

from src._time import utc_now
from src.common.env_parse import env_clamped_float, env_int
from src.common.scheduler_value import (
    label_or_empty, root_path)
from src.common.scheduler_value import stop_timeout as _judged_stop_timeout
from src.common.worker_value import clean_flag
from src.common.instance_lock import (
    InstanceGuardUnavailable,
    InstanceLock,
    InstanceLockBusy,
    instance_root,
)

from .local_handlers import build_local_scheduler
from .local_scheduler import (LocalScheduler, SchedulerHostLeaseBusy,
                              local_scheduler_enabled)

logger = logging.getLogger(__name__)

#: 与网关自己的 ``instance.lock`` 区分开：同名锁会在同一进程里二次加锁失败。
LOCK_NAME = "local_scheduler"

#: ``1`` 强制在网关进程内托管，``0`` 强制关闭；不设置时按环境默认。
SCHEDULER_HOST_ENV = "JARVIS_GATEWAY_SCHEDULER"

_TRUTHY = {"1", "true", "yes", "on", "enabled"}
_FALSY = OFF_WORDS

#: 跨线程启动后，等协程真的进入 ``run()`` 主循环的时间上限（秒）。
#: 超过即判定"没在网关事件循环里跑起来"，按失败上报而不是假装成功。
START_HANDSHAKE_SECONDS = 2.0

#: R4 F-SCHED：单次握手提交的总预算（秒）。高负载下事件循环可能被阻塞
#: 数秒，2s 一到就取消是 9081/9084/B3-F3 三次静默失败的直接原因：协程
#: 明明已排进循环，只因循环一时没空跑它就被取消。单次提交改为等满本
#: 预算，每过一个 2s 窗口记一条 WARNING（降级看得见，不静默等），预算
#: 耗尽仍未启动才取消并重提。可用 ``JARVIS_SCHEDULER_HANDSHAKE_TOTAL_S`` 覆盖。
START_HANDSHAKE_TOTAL_SECONDS = 15.0

#: R4 F-SCHED：握手提交的最大次数。首提在启动阶段即异常结束（循环已停 /
#: 首轮 tick 直接抛错）时，用全新协程重提；超过次数才报失败。
#: 可用 ``JARVIS_SCHEDULER_HANDSHAKE_ATTEMPTS`` 覆盖。
START_HANDSHAKE_ATTEMPTS = 3


def _handshake_total_seconds() -> float:
    """单次握手提交的总预算（秒），环境变量可覆盖（非法值回默认并告警）。"""
    return min(env_clamped_float(
        "JARVIS_SCHEDULER_HANDSHAKE_TOTAL_S",
        START_HANDSHAKE_TOTAL_SECONDS, 1.0, logger=logger), 3600.0)


def _handshake_attempts() -> int:
    """握手提交的最大次数，环境变量可覆盖（非法值回默认并告警）。"""
    return env_int(
        "JARVIS_SCHEDULER_HANDSHAKE_ATTEMPTS", START_HANDSHAKE_ATTEMPTS,
        minimum=1, maximum=10, warn_logger=logger,
        warn_message="%s 不是数字，按默认 %d 次")

#: R6 Fix-S：握手耗尽异常 -- ``_schedule_run`` 在全部提交（默认 3 次 ×
#: 15s）都未能让排程器协程进入网关事件循环时抛出。调用方（网关启动器）
#: 凭它区分"事件循环一时繁忙，值得换新实例重试"与"配置/构建/锁等真
#: 失败，重试也没用"；``start()`` 把它翻译成 ``handshake_exhausted``。


class SchedulerHandshakeExhausted(RuntimeError):
    """本地排程器协程在全部握手预算内未进入网关事件循环。"""


#: ``run()`` 的句柄：在事件循环线程里是 ``asyncio.Task``，跨线程提交时是
#: ``concurrent.futures.Future``（``asyncio.run_coroutine_threadsafe`` 的返回值）。
RunHandle = Union[asyncio.Future, "concurrent.futures.Future"]


def hosting_enabled() -> bool:
    """网关是否应在自己进程里托管排程器。

    默认值必须是"本地开、生产关"：supervisor 部署里网关是 ``--workers 4``，
    而排程器由独立的 ``jarvis-scheduler``（numprocs=1）负责；若每个网关
    worker 都托管一份，会变成 5 个运行者抢同一个 SQLite 库。显式设置该变量
    可覆盖默认。
    """
    # flag-check-c: shadow spellings crashed; raw not echoed.
    from src.common.bool_value import judged_bool_word
    raw = judged_bool_word(os.environ.get(SCHEDULER_HOST_ENV) or "")
    if raw:
        if raw in _TRUTHY:
            return True
        if raw in _FALSY:
            return False
        raise ValueError(
            # _FALSY is the policy OFF_WORDS tuple (ci93): set|tuple
            # crashed the garbage-env error path with TypeError.
            f"{SCHEDULER_HOST_ENV} must be one of "
            f"{sorted({*_TRUTHY, *_FALSY})}"
        )
    # 测试进程里默认不托管：网关会在大量用例中被反复构建，若每个都起排程器，
    # 会向仓库根目录写锁和队列库，污染其它用例。需要验证托管的用例显式设 1。
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return False
    from src.common.bool_value import judged_bool_word
    env = judged_bool_word(
        os.environ.get("JARVIS_ENV") or os.environ.get("APP_ENV") or "")
    return env not in {"production", "prod"}


def claim_local_scheduler_owner(
    root: Optional[str | os.PathLike[str]] = None,
) -> Optional[InstanceLock]:
    """抢占"谁运行排程器"的锁；抢不到返回 ``None``。

    worker（``src/workers/runner.py``）在 supervisor 下是 ``numprocs=2``，两个
    进程过去都会 ``run()`` 同一个库，启动时的 ``recover_expired_leases(
    force=True)`` 会把对方在途任务抢回来重发 —— 同一件事弹两次。用它把
    "同时只有一个运行者"变成硬约束。
    """
    judged_root = root_path(root)
    if root is not None and judged_root is None:
        raise ValueError("invalid scheduler root")
    base = judged_root if judged_root is not None else instance_root(Path.cwd())
    guard = InstanceLock(base, subdir="run", name=LOCK_NAME)
    try:
        guard.acquire()
    except (InstanceLockBusy, InstanceGuardUnavailable) as exc:
        logger.info("本地排程器让位：%s", exc)
        return None
    return guard


def host_lease_busy_reason(scheduler: LocalScheduler) -> Optional[str]:
    """DB 宿主租约已被其它宿主持有（未过期）时返回让位原因，否则 None。

    B-10：文件锁按实例根互斥，DB 租约按库互斥。启动前预检让
    「另一宿主在跑」走正常让位（不报故障、不进重试）；预检与
    run() 抢租约之间的竞态由 run() 的 fail-closed 兜底。
    预检本身读库失败返回 None——交给 run() 抢租约时 fail-closed
    报错，不在此处静默让位掩盖库故障。
    """
    try:
        status = scheduler.host_lease_status()
    except Exception:  # noqa: BLE001 - 见 docstring，run() 兜底
        return None
    if type(status) is not dict or clean_flag(status.get("held_by_self")):
        return None
    # Expiry-check-e: host-lease duration ceiling is 10 years;
    # a stored stamp further ahead is corrupt, never busy
    # forever, and an evil str subclass must not forge it.
    from src.common.expiry_value import iso_expiry_or_none
    expires = iso_expiry_or_none(
        status.get("expires_at"), 10 * 365 * 86400.0,
        require_tz=False)
    if expires is None:
        return None
    if expires.replace(tzinfo=None) > utc_now():
        return (f"另一个宿主已在运行本地排程器"
                f"（owner={label_or_empty(status.get('owner')) or 'unknown'}，"
                f"DB 租约至 {label_or_empty(status.get('expires_at'))}）")
    return None


class HostedLocalScheduler:
    """网关生命周期内持有并运行本地排程器（拿不到锁时静默让位）。"""

    def __init__(
        self,
        *,
        root: Optional[str | os.PathLike[str]] = None,
        scheduler: Optional[LocalScheduler] = None,
        stop_timeout: float = 5.0,
    ) -> None:
        judged_root = root_path(root)
        if root is not None and judged_root is None:
            raise ValueError("invalid scheduler root")
        self._root = judged_root if judged_root is not None else instance_root(Path.cwd())
        self._scheduler = scheduler
        self._stop_timeout = _judged_stop_timeout(stop_timeout)
        self._guard: Optional[InstanceLock] = None
        self._task: Optional[RunHandle] = None
        #: 给人看的一句"现在是什么状态"（运行中 / 让位原因 / 失败原因）。
        self.reason = ""
        #: 真失败的中文原因；空字符串表示"不是故障"（按配置关闭或别的进程在跑）。
        #: 网关把它写进 ``/v1/startup.background.errors``，启动器据此提示用户。
        self.start_error = ""
        #: R6 Fix-S：本次 ``start()`` 是否因握手耗尽而失败（协程在全部
        #: 握手预算内未进入事件循环，高负载下才出现）。为真时网关启动器
        #: 会换全新实例重试；配置无效 / 构建失败 / 锁被占等真失败不置位。
        self.handshake_exhausted = False

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    @property
    def scheduler(self) -> Optional[LocalScheduler]:
        return self._scheduler

    def start(self, loop: Optional[asyncio.AbstractEventLoop] = None) -> bool:
        """启动托管；返回是否由本进程运行。

        ``loop`` 必须是网关的事件循环。网关为了不阻塞首屏，把排程器启动放在
        **独立线程**里（``src/gateway/main.py::_deferred_scheduler``）；在那个
        线程里没有"运行中的事件循环"，``asyncio.create_task`` 会抛
        ``RuntimeError: no running event loop`` —— 这正是修复前每次启动都失败、
        提醒从不触发的根因。从事件循环线程调用时可省略 ``loop``（沿用当前
        循环）；跨线程调用必须显式传入。

        失败路径都返回 ``False``，并把中文原因写进 :attr:`start_error`。
        只有"按配置不托管"与"另一个进程已在运行"这两种正常让位不写
        ``start_error`` —— 它们不是故障，不该让启动器报降级。
        """
        self.start_error = ""
        self.handshake_exhausted = False
        if self._task is not None:
            return self.running

        try:
            if not hosting_enabled():
                self.reason = (
                    f"按配置不在网关内托管（{SCHEDULER_HOST_ENV}=0 或生产环境）"
                )
                logger.info("本地排程器未启动：%s", self.reason)
                return False
            if not local_scheduler_enabled():
                self.reason = "已按配置关闭本地排程器（JARVIS_LOCAL_SCHEDULER）"
                logger.info("本地排程器未启动：%s", self.reason)
                return False
        except ValueError as exc:
            self.reason = f"配置无效：{exc}"
            self.start_error = f"本地排程器配置无效：{exc}"
            logger.error("本地排程器未启动：%s", self.start_error)
            return False

        if loop is not None and not isinstance(
                loop, asyncio.AbstractEventLoop):
            self.reason = "启动位置错误：loop 不是事件循环"
            self.start_error = "本地排程器启动失败：传入的 loop 不是事件循环"
            logger.error("本地排程器启动失败：%s", self.start_error)
            return False
        target_loop = loop
        if target_loop is None:
            try:
                target_loop = asyncio.get_running_loop()
            except RuntimeError:
                self.reason = "启动位置错误：当前线程没有运行中的事件循环"
                self.start_error = (
                    "本地排程器启动失败：调用 start() 的线程没有运行中的事件循环"
                    "（RuntimeError: no running event loop）。提醒与定时任务不会触发；"
                    "必须从网关事件循环线程调用，或显式传入 loop=<网关事件循环>"
                )
                logger.error(
                    "本地排程器启动失败（提醒与定时任务不会触发）：%s",
                    self.start_error,
                )
                return False
        if target_loop.is_closed():
            # 关闭中的网关：不是故障，也不该在 /v1/startup 上留失败。
            self.reason = "网关事件循环已关闭，排程器未启动"
            logger.info("本地排程器未启动：%s", self.reason)
            return False

        guard = InstanceLock(self._root, subdir="run", name=LOCK_NAME)
        try:
            guard.acquire()
        except InstanceLockBusy:
            self.reason = "另一个进程已在运行本地排程器"
            logger.info("本地排程器未启动：%s（提醒由那个进程触发）", self.reason)
            return False
        except InstanceGuardUnavailable as exc:
            self.reason = f"无法获取排程器锁：{exc}"
            self.start_error = f"本地排程器启动失败：无法获取排程器锁（{exc}）"
            logger.error("本地排程器启动失败：%s", self.start_error)
            return False

        try:
            scheduler = self._scheduler or build_local_scheduler()
        except Exception as exc:  # noqa: BLE001 - 托管失败不能拖垮网关
            guard.release()
            self._record_start_failure(exc)
            return False

        busy_reason = host_lease_busy_reason(scheduler)
        if busy_reason:
            # DB 租约让位：正常让位不写 start_error（与文件锁让位
            # 同口径）；释放文件锁，别占着锁挡真正的宿主重启接管。
            guard.release()
            self.reason = busy_reason
            logger.info("本地排程器未启动：%s（提醒由那个宿主触发）",
                        busy_reason)
            return False

        # FULLMARKS Phase 2：把网关 shedder 的 shedding 态接进排程器——
        # 高负载时非关键例行作业延期（留队重试，不丢），提醒类照常触发。
        # 懒导入：tasks 层不静态依赖 gateway；取不到 shedder 时不接线，
        # 排程器按旧行为全量执行。
        try:
            from src.gateway.load_shed import get_load_shedder

            def _gateway_shedding() -> bool:
                try:
                    return bool(get_load_shedder().shedding)
                except Exception:  # noqa: BLE001 - 信号失败按不 shed 计
                    return False

            scheduler.set_load_shed_fn(_gateway_shedding)
        except Exception:  # noqa: BLE001 - 接线失败不阻断排程器启动
            logger.warning(
                "local scheduler load-shed wiring failed; running unshed",
                exc_info=True,
            )

        try:
            task = self._schedule_run(scheduler, target_loop)
        except SchedulerHostLeaseBusy as exc:
            guard.release()
            self.reason = str(exc)
            logger.info("本地排程器未启动：%s", exc)
            return False
        except SchedulerHandshakeExhausted as exc:
            # R6 Fix-S：握手耗尽是"循环一时繁忙"不是"排程器坏了" -- 置位，
            # 让网关启动器换新实例重试；start_error 照常写，供 ready 明细。
            self.handshake_exhausted = True
            guard.release()
            self._record_start_failure(exc)
            return False
        except Exception as exc:  # noqa: BLE001 - 同上
            guard.release()
            self._record_start_failure(exc)
            return False

        # 先落状态再挂回调：若协程此刻已经异常结束，回调会把 reason 覆盖成
        # "异常退出"，不会被下面的"运行中"抹掉。
        self._guard = guard
        self._scheduler = scheduler
        self._task = task
        self.reason = "运行中"
        task.add_done_callback(self._on_task_done)
        guard.publish(
            pid=os.getpid(),
            role="gateway",
            started_at=utc_now().isoformat(),
            db=getattr(scheduler, "db_path", None),
        )
        logger.info("本地排程器已在网关进程内启动（db=%s）", getattr(scheduler, "db_path", "?"))
        return True

    @staticmethod
    def _schedule_run(
        scheduler: LocalScheduler, loop: asyncio.AbstractEventLoop
    ) -> RunHandle:
        """把 ``scheduler.run()`` 投递到指定的事件循环。

        同线程（lifespan 里直接调用）走 ``create_task``；跨线程（网关后台线程）
        走 ``run_coroutine_threadsafe``，并等 ``run()`` 真的进入主循环才算成功。

        R4 F-SCHED（9081/9084/B3-F3 三次静默失败）：旧实现只等一个 2s 窗口，
        超时即取消本次提交并报失败 —— 高负载下事件循环只是被阻塞几秒，
        协程明明已排进循环，却因"循环一时没空跑它"被取消，提醒/定时任务
        随即静默停摆。新实现：单次提交等满总预算（默认 15s，每过一个 2s
        窗口记一条 WARNING，让等待看得见）；预算耗尽或启动阶段异常结束
        时，用全新协程 bounded 重提（默认最多 3 次）；全部耗尽才报失败，
        失败信息含次数、预算与末次原因，由 ``start()`` 记进日志与 ready 明细。
        """
        coro = scheduler.run()
        try:
            current = asyncio.get_running_loop()
        except RuntimeError:
            current = None
        if current is loop:
            return loop.create_task(coro, name="local-scheduler")

        total_budget = _handshake_total_seconds()
        max_attempts = _handshake_attempts()
        last_exc: Optional[BaseException] = None
        for attempt in range(1, max_attempts + 1):
            attempt_coro = coro if attempt == 1 else scheduler.run()
            handle = asyncio.run_coroutine_threadsafe(attempt_coro, loop)
            deadline = time.monotonic() + total_budget
            warned_windows = 0
            outcome = "timeout"
            while time.monotonic() < deadline:
                if scheduler.running:
                    if attempt > 1:
                        logger.warning(
                            "本地排程器协程第 %d 次提交后进入事件循环",
                            attempt,
                        )
                    return handle
                if handle.done():
                    try:
                        handle.result()
                    except SchedulerHostLeaseBusy:
                        # 另一宿主持有 DB 租约：重提只会再撞租约，
                        # 直接上抛走让位，不进握手重试。
                        raise
                    except BaseException as exc:  # noqa: BLE001 - 启动阶段任何异常都重提
                        last_exc = exc
                    else:
                        last_exc = RuntimeError(
                            "本地排程器协程在真正启动前就结束了"
                        )
                    logger.warning(
                        "本地排程器协程第 %d 次提交在启动阶段结束（%s），"
                        "将用全新协程重提（剩余 %d 次）",
                        attempt,
                        last_exc,
                        max_attempts - attempt,
                    )
                    outcome = "died"
                    break
                waited = total_budget - (deadline - time.monotonic())
                windows = int(waited // START_HANDSHAKE_SECONDS)
                if windows > warned_windows:
                    warned_windows = windows
                    logger.warning(
                        "本地排程器协程启动等待中（第 %d 次提交，已等 %.0f 秒，"
                        "事件循环可能被高负载阻塞）：提醒与定时任务暂未开始",
                        attempt,
                        waited,
                    )
                time.sleep(0.05)
            if outcome == "died":
                continue
            # 预算耗尽仍未启动：再确认一次（防"检查与取消之间刚好启动"的竞态），
            # 确认未启动才取消；取消后复位 running 标志（被取消的 run() 可能
            # 已置位 _running 又没来得及清），再用全新协程重提。
            if scheduler.running:
                return handle
            handle.cancel()
            try:
                scheduler.stop()
            except Exception:  # noqa: BLE001 - 复位失败不影响重提
                pass
            last_exc = RuntimeError(
                f"本地排程器协程 {total_budget:.0f}s 内未在网关事件循环中启动"
                "（事件循环可能被阻塞或已停止）"
            )
            logger.warning(
                "本地排程器协程第 %d 次提交等待 %.0fs 仍未进入事件循环，"
                "已取消并将重提（剩余 %d 次）",
                attempt,
                total_budget,
                max_attempts - attempt,
            )
        raise SchedulerHandshakeExhausted(
            f"本地排程器协程 {max_attempts} 次提交均未在网关事件循环中启动"
            f"（单次预算 {total_budget:.0f}s）：{last_exc}；"
            "提醒与定时任务不会触发"
        )

    def _record_start_failure(self, exc: BaseException) -> None:
        detail = f"{type(exc).__name__}: {exc}"
        self.reason = detail
        self.start_error = f"本地排程器启动失败（提醒与定时任务不会触发）：{detail}"
        logger.error(
            "本地排程器启动失败（提醒与定时任务不会触发）：%s",
            detail,
            exc_info=exc,
        )

    async def stop(self) -> None:
        """停止并释放锁；清理异常不向调用方抛出，调用方取消仍传播。"""
        caller_cancelled = False
        task, scheduler = self._task, self._scheduler
        self._task = None
        if scheduler is not None:
            try:
                scheduler.stop()
            except Exception:  # noqa: BLE001
                logger.exception("本地排程器停止失败")
        if task is not None:
            # 跨线程启动时句柄是 concurrent.futures.Future，需要转成可 await 的。
            awaitable = task if isinstance(task, asyncio.Future) else asyncio.wrap_future(task)
            try:
                await asyncio.wait_for(awaitable, timeout=self._stop_timeout)
            except asyncio.TimeoutError:
                task.cancel()
                try:
                    await asyncio.wait_for(awaitable, timeout=1.0)
                except BaseException:  # noqa: BLE001 - 已经是收尾阶段
                    current = asyncio.current_task()
                    caller_cancelled = bool(
                        current and current.cancelling())
            except asyncio.CancelledError:
                # 任务自身被取消 vs 调用方取消 stop()：后者清理后重抛。
                current = asyncio.current_task()
                caller_cancelled = bool(current and current.cancelling())
            except Exception:  # noqa: BLE001
                logger.exception("本地排程器退出时出错")
        if scheduler is not None:
            try:
                scheduler.close()
            except Exception:  # noqa: BLE001
                logger.exception("本地排程器关闭连接失败")
        if self._guard is not None:
            try:
                self._guard.clear_metadata()
                self._guard.release()
            finally:
                self._guard = None
        if scheduler is not None:
            self._scheduler = None
        if caller_cancelled:
            raise asyncio.CancelledError

    def _on_task_done(self, task: RunHandle) -> None:
        if task.cancelled():
            return
        exc = task.exception()
        if isinstance(exc, SchedulerHostLeaseBusy):
            # 同循环启动路径的租约让位（预检后竞态）：不是故障。
            self.reason = str(exc)
            self.start_error = ""
            if self._guard is not None:
                self._guard.clear_metadata()
                self._guard.release()
                self._guard = None
            logger.info("本地排程器让位：%s", exc)
            return
        if exc is not None:
            self.reason = f"异常退出：{type(exc).__name__}: {exc}"
            self.start_error = f"本地排程器运行中异常退出：{type(exc).__name__}: {exc}"
            logger.error("本地排程器异常退出：%s", self.reason, exc_info=exc)


__all__ = [
    "HostedLocalScheduler",
    "LOCK_NAME",
    "SCHEDULER_HOST_ENV",
    "START_HANDSHAKE_SECONDS",
    "SchedulerHandshakeExhausted",
    "claim_local_scheduler_owner",
    "host_lease_busy_reason",
    "hosting_enabled",
]
