"""备份导出专用有界工作池（FULLMARKS 泄漏修复 Phase 1）。

机制（RSS 画像轮 2026-11-26 实锤）：导出在 anyio 默认 40 线程池上跑，
每次导出把某线程的 glibc 堆抬到 30–50MB 高水位后不再归还；40 线程
轮转感染 → RSS 棘轮至约 2GB 死亡。本池把导出隔离到 2 条专用线程上：

* 有界：最多 2 个并发 worker（导出本身仍由 ``_EXPORT_LOCK`` 串行，
  池只决定"在哪条线程上跑"，不放宽并发）；
* 可回收：worker 处理满 ``max_tasks_per_thread`` 次（默认 25）后退出，
  池按需补新线程——新线程 = 新 glibc arena，旧堆随线程退出归还；
* 每次导出后调 ``release_export_memory()``（``gc.collect`` +
  ``malloc_trim(0)``），把已释放的堆顶还给 OS；该调用放在
  ``export_bundle`` 的 finally 里，覆盖端点/快照/工具全部调用方。

线程池本身不感知导出内容：任务是任意可调用对象，返回
``concurrent.futures.Future``；调用方用 ``loop.run_in_executor(pool,
fn)`` 或 ``pool.submit(fn).result()``。

FULLMARKS Phase 2（负载 shedding）：``pending`` 暴露当前排队深度，供
``LoadShedder`` 作队列信号；``max_queue`` 可选有界——队列满时 ``submit``
显性抛 ``ExportPoolFull``（不静默排队、不静默丢），调用方据此回 503 +
``Retry-After``。默认 ``max_queue=None``（无界，与旧行为一致）。
"""
from __future__ import annotations

import concurrent.futures
import contextlib
import gc
import logging
import queue
import threading
from typing import Any, Callable

from src.common import halt_value as _hv
from src.common import semaphore_value as _sv

logger = logging.getLogger(__name__)


class ExportPoolFull(RuntimeError):
    """导出池队列已满：显性拒绝（调用方应回 503 + Retry-After）。"""


#: worker 处理满这么多次导出后退出，由池补新线程（新 glibc arena）。
DEFAULT_MAX_TASKS_PER_THREAD = 25
#: 专用池 worker 数上限（导出由 _EXPORT_LOCK 串行，2 条足够隔离）。
DEFAULT_MAX_WORKERS = 2

try:  # noqa: BLE001 - 非 Linux 或无 libc 时 trim 不可用，不阻断启动
    import ctypes

    _libc = ctypes.CDLL("libc.so.6", use_errno=True)

    def malloc_trim() -> bool:
        """把 glibc 堆顶空闲内存还给 OS（Linux 专属；失败返回 False）。"""
        try:
            return bool(_libc.malloc_trim(0))
        except Exception:  # noqa: BLE001 - trim 失败不阻断导出
            return False

except Exception:  # noqa: BLE001 - 非 Linux 平台无 malloc_trim

    def malloc_trim() -> bool:
        return False


def release_export_memory() -> None:
    """导出后收尾：回收 Python 对象 + 把堆顶还给 OS（各调用方共用）。"""
    with contextlib.suppress(Exception):  # gc 失败不阻断导出
        gc.collect()
    malloc_trim()


_SHUTDOWN = object()


class ExportPool:
    """有界、可回收的导出专用线程池（``concurrent.futures.Executor``）。"""

    def __init__(
        self,
        *,
        max_workers: int = DEFAULT_MAX_WORKERS,
        max_tasks_per_thread: int = DEFAULT_MAX_TASKS_PER_THREAD,
        max_queue: int | None = None,
    ) -> None:
        max_workers = _sv.count_or_raise(
            max_workers, "max_workers", minimum=1,
            maximum=_sv.MAX_WORKERS)
        max_tasks_per_thread = _sv.count_or_raise(
            max_tasks_per_thread, "max_tasks_per_thread", minimum=1,
            maximum=_sv.MAX_TASKS_PER_THREAD)
        max_queue = _sv.queue_bound_or_raise(max_queue)
        self._max_workers = max_workers
        self._max_tasks = max_tasks_per_thread
        #: 有界队列上限（None = 无界，旧行为）；满时 submit 显性拒绝。
        self._max_queue = max_queue
        # Built caps (semaphore-check-d): tampered bounds never
        # widen past what the pool was built with.
        self._built_max_workers = max_workers
        self._built_max_tasks = max_tasks_per_thread
        self._built_max_queue = max_queue
        self._tasks: queue.Queue = queue.Queue()
        #: Submitted-not-done count. Admission bound is
        #: max_workers + max_queue in flight, deterministic
        #: regardless of whether a worker has picked the first
        #: task up yet (qsize-only admission flaked under load:
        #: first task still queued filled max_queue=1 and the
        #: second submit was refused, CI cluster5 root).
        self._inflight = 0
        self._workers: set[threading.Thread] = set()
        self._lock = threading.Lock()
        self._counter = 0
        self._shutdown = False
        #: 历任 worker 线程名（诊断用：证明回收确实发生）。
        self.worker_history: list[str] = []

    @property
    def pending(self) -> int:
        """当前排队等待认领的任务数（不含正在执行的；shed 信号用）。"""
        return _hv.pending_count(getattr(self, "_tasks", None))

    @property
    def max_queue(self) -> int | None:
        return _sv.pool_queue_cap_read(
            getattr(self, "_max_queue", None),
            getattr(self, "_built_max_queue",
                    _sv.POOL_BUILT_MISSING))

    def submit(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> concurrent.futures.Future:
        """提交一个任务；返回 Future（异常按原样透传）。

        有界队列（``max_queue``）满时显性抛 ``ExportPoolFull``，
        绝不静默排队、绝不静默丢任务。
        """
        if not callable(fn):
            raise ValueError("export pool task must be callable")
        # Mutated bounds re-judged against built caps
        # (semaphore-check-d): NaN never unbounds the queue and
        # a tampered bound never widens past the built cap;
        # garbage reads the built cap.
        self._max_workers = _sv.cap_read(
            getattr(self, "_max_workers", None),
            built_cap=getattr(self, "_built_max_workers", None),
            maximum=_sv.MAX_WORKERS)
        self._max_tasks = _sv.cap_read(
            getattr(self, "_max_tasks", None),
            built_cap=getattr(self, "_built_max_tasks", None),
            maximum=_sv.MAX_TASKS_PER_THREAD)
        self._max_queue = _sv.pool_queue_cap_read(
            getattr(self, "_max_queue", None),
            getattr(self, "_built_max_queue",
                    _sv.POOL_BUILT_MISSING))
        # Tampered internals re-judged (pool-check-b): garbage
        # queue/lock/counter/workers never crash or hang submit,
        # ``_shutdown="false"`` never blocks worker spawn.
        self._lock = _hv.lock_or_new(getattr(self, "_lock", None))
        self._tasks = _hv.queue_or_new(getattr(self, "_tasks", None))
        self._shutdown = _hv.halted_flag(
            getattr(self, "_shutdown", False))
        self._counter = _sv.pool_counter_judged(
            getattr(self, "_counter", 0))
        self._workers = set(_hv.thread_rows(
            getattr(self, "_workers", None)))
        self.worker_history = _sv.pool_history_judged(
            getattr(self, "worker_history", None))
        future: concurrent.futures.Future = concurrent.futures.Future()
        with self._lock:
            if _hv.halted_flag(self._shutdown):
                raise RuntimeError("export pool is shut down")
            if (
                self._max_queue is not None
                and self._inflight
                >= self._max_workers + self._max_queue
            ):
                raise ExportPoolFull(
                    f"export pool queue full ({self._inflight}/"
                    f"{self._max_workers + self._max_queue}); "
                    "retry later"
                )
            # Spawn before enqueue (I/J v75): if no worker can
            # start, refuse cleanly with nothing queued -- the
            # old order raised after enqueue, so a task the
            # caller was told failed later ran anyway.
            if self._ensure_workers_locked() == 0:
                raise RuntimeError(
                    "export pool cannot start a worker thread; "
                    "retry later")
            self._inflight += 1
            self._tasks.put((fn, args, kwargs, future))
        future.add_done_callback(self._release_inflight)
        return future

    def _release_inflight(self, _future: Any) -> None:
        with self._lock:
            if isinstance(self._inflight, int) \
                    and self._inflight > 0:
                self._inflight -= 1

    def run(
        self, fn: Callable[..., Any], *args: Any,
        timeout: float | None = None, **kwargs: Any,
    ) -> Any:
        """同步执行一个任务并返回结果（测试/同步调用方用）。

        ``timeout`` 给同步调用方一个墙钟界：超时抛 ``TimeoutError``，
        未开始的任务尽力 cancel；已在跑的导出线程杀不掉，其结果丢弃。
        None = 旧行为（等到完成，调用方自担）。
        """
        timeout = _sv.timeout_or_raise(timeout)
        future = self.submit(fn, *args, **kwargs)
        try:
            return future.result(timeout=timeout)
        except concurrent.futures.TimeoutError:
            future.cancel()
            raise TimeoutError(f"export pool run timeout after {timeout}s") from None

    @property
    def max_workers(self) -> int:
        return _sv.cap_read(
            getattr(self, "_max_workers", None),
            built_cap=getattr(self, "_built_max_workers", None),
            maximum=_sv.MAX_WORKERS)

    @property
    def live_workers(self) -> int:
        """当前存活 worker 数（<= max_workers）。"""
        self._lock = _hv.lock_or_new(getattr(self, "_lock", None))
        with self._lock:
            self._workers = {t for t in _hv.thread_rows(
                getattr(self, "_workers", None)) if t.is_alive()}
            return len(self._workers)

    def _ensure_workers_locked(self) -> int:
        self._workers = {t for t in _hv.thread_rows(
            getattr(self, "_workers", None)) if t.is_alive()}
        self._shutdown = _hv.halted_flag(
            getattr(self, "_shutdown", False))
        self._counter = _sv.pool_counter_judged(
            getattr(self, "_counter", 0))
        while len(self._workers) < self.max_workers \
                and not self._shutdown:
            self._counter += 1
            name = f"jarvis-export-{self._counter}"
            thread = threading.Thread(
                target=self._worker_loop, name=name, daemon=True
            )
            try:
                thread.start()
            except Exception as exc:  # noqa: BLE001 - spawn refusal
                # I/J v75: a failed start must not leave a dead
                # thread counted as a worker (or in history);
                # stop spawning and report the live count so
                # submit can refuse cleanly / ride a live worker.
                logger.error(
                    "export worker %s failed to start: %s",
                    name, type(exc).__name__)
                break
            self._workers.add(thread)
            # Bounded diagnostics (pool-check-c): history grew
            # one entry per retired worker forever.
            self.worker_history = _sv.pool_history_judged(
                getattr(self, "worker_history", None))
            self.worker_history.append(name)
            del self.worker_history[:-256]
        return len(self._workers)

    def _worker_loop(self) -> None:
        done = 0
        while True:
            self._tasks = _hv.queue_or_new(
                getattr(self, "_tasks", None))
            item = self._tasks.get()
            try:
                if item is _SHUTDOWN:
                    return
                fn, args, kwargs, future = item
                # 同步调用方超时 cancel 后：未开始的不跑、已取消的不 set
                # （set_result/set_exception 对 cancelled future 抛
                # InvalidStateError，会杀 worker 线程）。
                if not future.set_running_or_notify_cancel():
                    done += 1
                else:
                    try:
                        result = fn(*args, **kwargs)
                    except BaseException as exc:  # noqa: BLE001 - 透传给 Future
                        if not future.cancelled():
                            future.set_exception(exc)
                    else:
                        if not future.cancelled():
                            future.set_result(result)
                    done += 1
                if done >= _sv.cap_read(
                        getattr(self, "_max_tasks", None),
                        built_cap=getattr(
                            self, "_built_max_tasks", None),
                        maximum=_sv.MAX_TASKS_PER_THREAD):
                    # 回收点：退出即释放本线程的 glibc arena。退出前必须
                    # 把自己从 worker 集里摘掉并补新线程——否则队列里还
                    # 有任务时再无 worker 认领，任务永久挂起（2026-12-07
                    # 回归测试抓到：7 个任务、每线程 3 个，第 7 个超时）。
                    self._lock = _hv.lock_or_new(
                        getattr(self, "_lock", None))
                    with self._lock:
                        self._workers = set(_hv.thread_rows(
                            getattr(self, "_workers", None)))
                        self._workers.discard(threading.current_thread())
                        self._ensure_workers_locked()
                    logger.debug(
                        "export worker %s retired after %d tasks",
                        threading.current_thread().name, done,
                    )
                    return
            finally:
                judged_tasks = _hv.queue_or_none(
                    getattr(self, "_tasks", None))
                if judged_tasks is not None:
                    judged_tasks.task_done()

    def shutdown(self, *, wait: bool = True) -> None:
        """停池（测试/关停用；生产网关随进程退出，不调它）。"""
        self._lock = _hv.lock_or_new(getattr(self, "_lock", None))
        with self._lock:
            if _hv.halted_flag(self._shutdown):
                return
            self._shutdown = True
            workers = _hv.thread_rows(self._workers)
            tasks = _hv.queue_or_none(self._tasks)
            if tasks is not None:
                for _ in workers:
                    tasks.put(_SHUTDOWN)
        if wait is True:
            for thread in workers:
                # J v21: shutdown called from a worker task must not
                # join itself (RuntimeError into the task future);
                # the queued _SHUTDOWN still stops this worker
                # after the current task returns.
                if thread is not threading.current_thread():
                    thread.join(timeout=10)


_pool_lock = threading.Lock()
_pool: ExportPool | None = None


def get_export_pool() -> ExportPool:
    """进程内单例导出池（懒建；线程安全）。"""
    global _pool
    with _pool_lock:
        # Tampered singleton (pool-check-c): a garbage/secret
        # object assigned to _pool rode back to every caller.
        if type(_pool) is not ExportPool:
            # 单例生产口径有界排队：导出重活，队列满显性拒绝（503），
            # 不让无界 future+口令闭包在内存里堆积。类默认仍可无界（测试/显式）。
            _pool = ExportPool(max_queue=4)
        return _pool


def reset_export_pool() -> None:
    """测试用：丢弃单例（下次 get 时重建）。"""
    global _pool
    with _pool_lock:
        old = _pool
        _pool = None
    if type(old) is ExportPool:
        old.shutdown(wait=False)
