"""
Bulkhead Pattern Implementation for Jarvis AI OS.

Implements the bulkhead (isolation) pattern to prevent cascading failures
by isolating different services into separate concurrency pools. If one
service fails or becomes slow, it only exhausts its own pool and doesn't
affect other services.
"""

import time
import threading
from dataclasses import dataclass
from typing import Callable, Any, Optional, Dict
from collections import deque

from src.common import resilience_value as rv
from src.common.bulk_value import (
    bulkhead_config_or_raise, bulkhead_count_or_zero,
    bulkhead_duration_or_zero, bulkhead_name_or_none,
    bulkhead_timeout_or_raise,
)
from src.common.halt_value import lock_or_new
from src.common.queue_value import (
    fifo_is_head, fifo_issue, fifo_len, fifo_queue_or_new,
    fifo_remove, judged_queue_active,
)
from src.resilience.decorator import CallDecoratorMixin


class BulkheadFullError(Exception):
    """Raised when a bulkhead's concurrency limit is reached."""

    def __init__(self, name: str = "bulkhead", message: str = None):
        self.name = rv.error_name(name, "bulkhead")
        super().__init__(rv.error_message(
            message,
            f"Bulkhead '{self.name}' is full. Call rejected."))


@dataclass
class BulkheadMetrics:
    """Metrics tracked by a bulkhead.

    Attributes:
        total_calls: Total number of calls processed.
        active_calls: Number of currently active calls.
        queued_calls: Number of calls currently in the queue.
        rejected_calls: Number of calls rejected due to full capacity.
        completed_calls: Number of successfully completed calls.
        failed_calls: Number of calls that raised exceptions.
        total_wait_time: Total time spent waiting in queue.
        max_wait_time: Maximum wait time in queue.
    """
    total_calls: int = 0
    active_calls: int = 0
    queued_calls: int = 0
    rejected_calls: int = 0
    completed_calls: int = 0
    failed_calls: int = 0
    total_wait_time: float = 0.0
    max_wait_time: float = 0.0

    def to_dict(self) -> dict:
        """Convert metrics to a dictionary.

        Returns:
            Dictionary representation of metrics.
        """
        return {
            "total_calls": bulkhead_count_or_zero(self.total_calls),
            "active_calls": bulkhead_count_or_zero(self.active_calls),
            "queued_calls": bulkhead_count_or_zero(self.queued_calls),
            "rejected_calls": bulkhead_count_or_zero(self.rejected_calls),
            "completed_calls": bulkhead_count_or_zero(self.completed_calls),
            "failed_calls": bulkhead_count_or_zero(self.failed_calls),
            "total_wait_time": bulkhead_duration_or_zero(self.total_wait_time),
            "max_wait_time": bulkhead_duration_or_zero(self.max_wait_time),
        }

    def reset(self) -> None:
        """Reset all metrics to initial values."""
        self.total_calls = 0
        self.active_calls = 0
        self.queued_calls = 0
        self.rejected_calls = 0
        self.completed_calls = 0
        self.failed_calls = 0
        self.total_wait_time = 0.0
        self.max_wait_time = 0.0


@dataclass
class BulkheadConfig:
    """Configuration for a bulkhead.

    Attributes:
        max_concurrent: Maximum number of concurrent calls allowed.
        max_queue_size: Maximum number of calls that can wait in queue.
                       0 means no queue, -1 means unlimited queue.
        queue_timeout: Maximum time to wait in queue in seconds.
                      None means wait forever.
        name: Name identifier for the bulkhead.
    """
    max_concurrent: int = 10
    max_queue_size: int = 10
    queue_timeout: Optional[float] = 5.0
    name: str = "default"


class Bulkhead(CallDecoratorMixin):
    """Bulkhead pattern implementation for service isolation.

    Limits the number of concurrent calls to a service, with an optional
    queue for overflow. This prevents a slow or failing service from
    consuming all available resources and causing cascading failures.

    Usage as a context manager::

        bulkhead = Bulkhead(max_concurrent=10, max_queue_size=5)
        try:
            with bulkhead:
                result = call_service()
        except BulkheadFullError:
            # Handle capacity reached
            pass

    Usage as a decorator::

        bulkhead = Bulkhead(max_concurrent=10)

        @bulkhead
        def call_service():
            ...
    """

    def __init__(
        self,
        max_concurrent: int = 10,
        max_queue_size: int = 10,
        queue_timeout: Optional[float] = 5.0,
        name: str = "default",
    ):
        """Initialize the bulkhead.

        Args:
            max_concurrent: Maximum concurrent calls allowed.
            max_queue_size: Max queue size (0=no queue, -1=unlimited).
            queue_timeout: Max wait time in queue (None=forever).
            name: Name for this bulkhead instance.
        """
        (max_concurrent, max_queue_size, queue_timeout,
         name) = bulkhead_config_or_raise(
            max_concurrent, max_queue_size, queue_timeout, name)
        self._config = BulkheadConfig(
            max_concurrent=max_concurrent,
            max_queue_size=max_queue_size,
            queue_timeout=queue_timeout,
            name=name,
        )
        self._active = 0
        self._queue = deque()
        self._metrics = BulkheadMetrics()
        self._generation = 0
        self._lock = threading.Lock()
        self._condition = threading.Condition(self._lock)
        self._enter_local = threading.local()

    def _repair_locked(self) -> None:
        """Re-judge tampered internals (queue-check e).

        Config is re-judged by the bulk authority (invalid
        raises ValueError, never over-admits); garbage
        active reads full, garbage queue/metrics are rebuilt
        instead of crashing acquire/read faces.
        """
        config = getattr(self, "_config", None)
        (max_concurrent, max_queue_size, queue_timeout,
         name) = bulkhead_config_or_raise(
            getattr(config, "max_concurrent", None),
            getattr(config, "max_queue_size", None),
            getattr(config, "queue_timeout", None),
            getattr(config, "name", None))
        self._config = BulkheadConfig(
            max_concurrent=max_concurrent,
            max_queue_size=max_queue_size,
            queue_timeout=queue_timeout, name=name)
        self._active = judged_queue_active(
            getattr(self, "_active", None), max_concurrent)
        self._queue = fifo_queue_or_new(getattr(self, "_queue", None))
        self._repair_metrics_locked()
        if type(getattr(self, "_generation", None)) is not int:
            self._generation = 0
        self._metrics.active_calls = self._active
        self._metrics.queued_calls = fifo_len(self._queue)

    def _repair_metrics_locked(self) -> None:
        """Re-judge tampered metric fields (bulk-check b).

        Type repair alone left ``total_calls="x"`` crashing
        acquire/release/reject with TypeError and inf wait
        times riding forever; fields re-judge via the bulk
        authority, garbage reads 0.
        """
        if type(getattr(self, "_metrics", None)) is not BulkheadMetrics:
            self._metrics = BulkheadMetrics()
        metrics = self._metrics
        metrics.total_calls = bulkhead_count_or_zero(metrics.total_calls)
        metrics.active_calls = bulkhead_count_or_zero(metrics.active_calls)
        metrics.queued_calls = bulkhead_count_or_zero(metrics.queued_calls)
        metrics.rejected_calls = bulkhead_count_or_zero(
            metrics.rejected_calls)
        metrics.completed_calls = bulkhead_count_or_zero(
            metrics.completed_calls)
        metrics.failed_calls = bulkhead_count_or_zero(metrics.failed_calls)
        metrics.total_wait_time = bulkhead_duration_or_zero(
            metrics.total_wait_time)
        metrics.max_wait_time = bulkhead_duration_or_zero(
            metrics.max_wait_time)

    def _condition_or_new(self):
        condition = getattr(self, "_condition", None)
        if type(condition) is type(threading.Condition()):
            # The condition's own lock is the one waiters hold;
            # a tampered _lock must never split the mutex.
            self._lock = lock_or_new(getattr(condition, "_lock", None))
            if self._lock is not getattr(condition, "_lock", None):
                condition = threading.Condition(self._lock)
        else:
            self._lock = lock_or_new(getattr(self, "_lock", None))
            condition = threading.Condition(self._lock)
        self._condition = condition
        return condition

    @property
    def metrics(self) -> BulkheadMetrics:
        """Get a copy of current metrics.

        Returns:
            BulkheadMetrics with current values.
        """
        with self._condition_or_new():
            self._repair_locked()
            return BulkheadMetrics(**self._metrics.to_dict())

    @property
    def active_count(self) -> int:
        """Get the number of currently active calls.

        Returns:
            Number of active calls.
        """
        with self._condition_or_new():
            self._repair_locked()
            return self._active

    @property
    def queue_count(self) -> int:
        """Get the number of calls currently waiting in queue.

        Returns:
            Number of queued calls.
        """
        with self._condition_or_new():
            self._repair_locked()
            return fifo_len(self._queue)

    def _enter_locked(self) -> None:
        self._active += 1
        self._metrics.total_calls += 1
        self._metrics.active_calls = self._active
        self._metrics.queued_calls = fifo_len(self._queue)

    def _reject_locked(self) -> bool:
        self._metrics.rejected_calls += 1
        self._metrics.total_calls += 1
        self._metrics.queued_calls = fifo_len(self._queue)
        return False

    def acquire(self, timeout: Optional[float] = None) -> bool:
        """Acquire a slot in the bulkhead (strict FIFO queue).

        Only the head ticket may enter when a slot frees and
        a fresh caller never barges past queued waiters
        (queue-check e: notify_all let any waiter steal the
        slot and admission/timeout popped the head entry
        regardless of owner).
        """
        with self._condition_or_new():
            self._repair_locked()
            effective_timeout = (
                bulkhead_timeout_or_raise(timeout)
                if timeout is not None
                else self._config.queue_timeout)
            # Fast path only with an empty queue: no barging.
            if not self._queue and \
                    self._active < self._config.max_concurrent:
                self._enter_locked()
                return True
            if self._config.max_queue_size == 0 or (
                    self._config.max_queue_size > 0
                    and fifo_len(self._queue)
                    >= self._config.max_queue_size):
                return self._reject_locked()
            ticket = fifo_issue(self._queue)
            generation = self._generation
            queue_entry_time = time.monotonic()
            deadline = (None if effective_timeout is None
                        else queue_entry_time + effective_timeout)
            self._metrics.queued_calls = fifo_len(self._queue)
            while True:
                try:
                    self._repair_locked()
                except ValueError:
                    fifo_remove(self._queue, ticket)
                    self._condition.notify_all()
                    raise
                if generation != self._generation or not any(
                        queued is ticket for queued in self._queue):
                    # reset() rejected this generation's waiters:
                    # never invisible, never admitted past bound.
                    fifo_remove(self._queue, ticket)
                    return self._reject_locked()
                if fifo_is_head(self._queue, ticket) and \
                        self._active < self._config.max_concurrent:
                    fifo_remove(self._queue, ticket)
                    wait_time = time.monotonic() - queue_entry_time
                    self._metrics.total_wait_time += wait_time
                    if wait_time > self._metrics.max_wait_time:
                        self._metrics.max_wait_time = wait_time
                    self._enter_locked()
                    # Next head may also fit (multi-slot).
                    self._condition.notify_all()
                    return True
                remaining = (None if deadline is None
                             else deadline - time.monotonic())
                if remaining is not None and remaining <= 0:
                    fifo_remove(self._queue, ticket)
                    self._condition.notify_all()
                    return self._reject_locked()
                self._condition.wait(timeout=remaining)

    def _release_locked(self, *, failed: bool = False) -> None:
        # Release never re-judges config: a tampered config
        # must not strand a held slot forever.
        self._queue = fifo_queue_or_new(getattr(self, "_queue", None))
        self._repair_metrics_locked()
        active = getattr(self, "_active", None)
        self._active = active if type(active) is int and active > 0 else 0
        if self._active > 0:
            self._active -= 1
            self._metrics.active_calls = self._active
            if failed:
                self._metrics.failed_calls += 1
            else:
                self._metrics.completed_calls += 1
            self._condition.notify_all()

    def release(self) -> None:
        """Release a slot in the bulkhead."""
        with self._condition_or_new():
            self._release_locked()

    def call(self, func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        """Execute a function under bulkhead protection.

        Args:
            func: The function to call.
            *args: Positional arguments for the function.
            **kwargs: Keyword arguments for the function.

        Returns:
            The return value of func.

        Raises:
            BulkheadFullError: If bulkhead is at capacity and queue is full.
            Exception: Re-raises any exception from func.
        """
        rv.callable_func(func, "bulkhead target")
        if not self.acquire():
            name = bulkhead_name_or_none(
                getattr(getattr(self, "_config", None), "name", None))
            raise BulkheadFullError(
                name=name or "bulkhead",
                message=(
                    f"Bulkhead '{name or 'bulkhead'}' is full. "
                    f"Active: {self.active_count}, "
                    f"Queue: {self.queue_count}"
                ),
            )

        try:
            result = rv.reject_awaitable(
                func(*args, **kwargs), "bulkhead target")
        except BaseException:
            with self._condition_or_new():
                self._release_locked(failed=True)
            raise
        else:
            self.release()
            return result

    def reset(self) -> None:
        """Reset metrics; queued waiters are rejected, not erased.

        queue-check e: clearing the queue left waiters
        invisible past max_queue_size and zeroing active
        while holders still held over-admitted. Holders keep
        their slots; the generation bump makes every queued
        waiter return False.
        """
        with self._condition_or_new():
            self._queue = fifo_queue_or_new(
                getattr(self, "_queue", None))
            self._repair_metrics_locked()
            generation = getattr(self, "_generation", None)
            self._generation = (generation + 1
                                if type(generation) is int else 1)
            self._queue.clear()
            self._metrics.reset()
            active = getattr(self, "_active", None)
            self._active = (active if type(active) is int
                            and active > 0 else 0)
            self._metrics.active_calls = self._active
            self._condition.notify_all()

    def __enter__(self) -> "Bulkhead":
        """Enter the context manager.

        Returns:
            Self, for use as context manager.

        Raises:
            BulkheadFullError: If bulkhead capacity is reached.
        """
        if not self.acquire():
            name = bulkhead_name_or_none(
                getattr(getattr(self, "_config", None), "name", None))
            raise BulkheadFullError(
                name=name or "bulkhead",
                message=(
                    f"Bulkhead '{name or 'bulkhead'}' is full. "
                    f"Active: {self.active_count}"
                ),
            )
        local = getattr(self, "_enter_local", None)
        if type(local) is not type(threading.local()):
            local = self._enter_local = threading.local()
        local.depth = getattr(local, "depth", 0) + 1
        return self

    def __exit__(
        self,
        exc_type: Optional[type],
        exc_val: Optional[BaseException],
        exc_tb: Optional[Any],
    ) -> bool:
        """Exit the context manager, releasing the slot.

        Args:
            exc_type: Exception type if raised.
            exc_val: Exception value if raised.
            exc_tb: Traceback if raised.

        Returns:
            False - exceptions are always propagated.
        """
        # Only a matching __enter__ on this thread releases:
        # a stray __exit__ must never steal a holder's slot
        # (bulk-check b: stranger exit over-admitted).
        local = getattr(self, "_enter_local", None)
        depth = getattr(local, "depth", 0) if local is not None else 0
        if type(depth) is int and depth > 0:
            local.depth = depth - 1
            self.release()
        return False

    def __repr__(self) -> str:
        """Return a string representation of the bulkhead."""
        name = bulkhead_name_or_none(
            getattr(getattr(self, "_config", None), "name", None))
        return (
            f"Bulkhead(name={name or 'bulkhead'!r}, "
            f"active={self.active_count}, queue={self.queue_count})"
        )


class BulkheadRegistry:
    """Registry for managing multiple bulkheads by name.

    Provides a central place to create and retrieve bulkheads,
    enabling service isolation across the application.

    Usage::

        registry = BulkheadRegistry()
        db_bulkhead = registry.get_or_create("database", max_concurrent=20)
        ai_bulkhead = registry.get_or_create("ai_provider", max_concurrent=5)
    """

    def __init__(self):
        """Initialize the bulkhead registry."""
        self._bulkheads: Dict[str, Bulkhead] = {}
        self._lock = threading.Lock()

    def _registry_lock(self):
        # Tampered lock must never crash or split the mutex.
        self._lock = lock_or_new(getattr(self, "_lock", None))
        return self._lock

    def _repair_registry_locked(self) -> Dict[str, Bulkhead]:
        """Re-judge tampered registry internals (bulk-check b).

        Garbage containers/values crashed get/list_all or rode
        as fake bulkheads; shadow-spelled keys were second
        pools for one service. Exact dict, exact Bulkhead
        values with judged config matching the canonical key,
        first spelling wins; everything else is dropped.
        """
        raw = getattr(self, "_bulkheads", None)
        repaired: Dict[str, Bulkhead] = {}
        if type(raw) is dict:
            for key, value in list(raw.items())[:10000]:
                name = bulkhead_name_or_none(key)
                if name is None or name in repaired \
                        or type(value) is not Bulkhead:
                    continue
                config = getattr(value, "_config", None)
                try:
                    judged = bulkhead_config_or_raise(
                        getattr(config, "max_concurrent", None),
                        getattr(config, "max_queue_size", None),
                        getattr(config, "queue_timeout", None),
                        getattr(config, "name", None))
                except ValueError:
                    continue
                if judged[3] != name:
                    continue
                repaired[name] = value
                if len(repaired) >= 1000:
                    break
        self._bulkheads = repaired
        return repaired

    def get_or_create(
        self,
        name: str,
        max_concurrent: int = 10,
        max_queue_size: int = 10,
        queue_timeout: Optional[float] = 5.0,
    ) -> Bulkhead:
        """Get an existing bulkhead or create a new one.

        Config is judged even when the bulkhead exists, and a
        different judged config raises instead of silently
        keeping the old limits (bulk-check b: caller asked
        max_concurrent=1, pool silently stayed at 100).
        """
        judged = bulkhead_config_or_raise(
            max_concurrent, max_queue_size, queue_timeout, name)
        name = judged[3]
        with self._registry_lock():
            bulkheads = self._repair_registry_locked()
            existing = bulkheads.get(name)
            if existing is not None:
                config = existing._config
                current = bulkhead_config_or_raise(
                    config.max_concurrent, config.max_queue_size,
                    config.queue_timeout, config.name)
                if current != judged:
                    raise ValueError(
                        "bulkhead already exists with different config")
                return existing
            if len(bulkheads) >= 1000:
                raise ValueError("bulkhead registry is full")
            bulkheads[name] = Bulkhead(
                max_concurrent=judged[0],
                max_queue_size=judged[1],
                queue_timeout=judged[2],
                name=name,
            )
            return bulkheads[name]

    def get(self, name: str) -> Optional[Bulkhead]:
        """Get a bulkhead by name, or None if not found."""
        name = bulkhead_name_or_none(name)
        if name is None:
            return None
        with self._registry_lock():
            return self._repair_registry_locked().get(name)

    def remove(self, name: str) -> bool:
        """Remove an idle bulkhead; in-use removal is refused.

        Removing a held/queued pool let get_or_create mint a
        second pool for the same service while the first was
        still held -- isolation silently split (bulk-check b).
        """
        name = bulkhead_name_or_none(name)
        if name is None:
            return False
        with self._registry_lock():
            bulkheads = self._repair_registry_locked()
            bulkhead = bulkheads.get(name)
            if bulkhead is None:
                return False
            try:
                in_use = bulkhead.active_count > 0 \
                    or bulkhead.queue_count > 0
            except ValueError:
                in_use = False
            if in_use:
                return False
            del bulkheads[name]
            return True

    def list_all(self) -> Dict[str, BulkheadMetrics]:
        """Get metrics for all registered bulkheads."""
        with self._registry_lock():
            items = list(self._repair_registry_locked().items())
        out: Dict[str, BulkheadMetrics] = {}
        for name, bulkhead in items:
            try:
                out[name] = bulkhead.metrics
            except ValueError:
                continue
        return out
