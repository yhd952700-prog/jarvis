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
    bulkhead_config_or_raise, bulkhead_name_or_none,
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
            "total_calls": rv.count(self.total_calls),
            "active_calls": rv.count(self.active_calls),
            "queued_calls": rv.count(self.queued_calls),
            "rejected_calls": rv.count(self.rejected_calls),
            "completed_calls": rv.count(self.completed_calls),
            "failed_calls": rv.count(self.failed_calls),
            "total_wait_time": rv.duration(self.total_wait_time),
            "max_wait_time": rv.duration(self.max_wait_time),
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
        if type(getattr(self, "_metrics", None)) is not BulkheadMetrics:
            self._metrics = BulkheadMetrics()
        if type(getattr(self, "_generation", None)) is not int:
            self._generation = 0
        self._metrics.active_calls = self._active
        self._metrics.queued_calls = fifo_len(self._queue)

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
        if type(getattr(self, "_metrics", None)) is not BulkheadMetrics:
            self._metrics = BulkheadMetrics()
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
            if type(getattr(self, "_metrics", None)) \
                    is not BulkheadMetrics:
                self._metrics = BulkheadMetrics()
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

    def get_or_create(
        self,
        name: str,
        max_concurrent: int = 10,
        max_queue_size: int = 10,
        queue_timeout: Optional[float] = 5.0,
    ) -> Bulkhead:
        """Get an existing bulkhead or create a new one.

        Args:
            name: Name of the bulkhead.
            max_concurrent: Max concurrent calls (used if creating).
            max_queue_size: Max queue size (used if creating).
            queue_timeout: Queue timeout (used if creating).

        Returns:
            Bulkhead instance.
        """
        name = bulkhead_name_or_none(name)
        if name is None:
            raise ValueError("invalid bulkhead name")
        with self._lock:
            if name not in self._bulkheads:
                if len(self._bulkheads) >= 1000:
                    raise ValueError("bulkhead registry is full")
                self._bulkheads[name] = Bulkhead(
                    max_concurrent=max_concurrent,
                    max_queue_size=max_queue_size,
                    queue_timeout=queue_timeout,
                    name=name,
                )
            return self._bulkheads[name]

    def get(self, name: str) -> Optional[Bulkhead]:
        """Get a bulkhead by name.

        Args:
            name: Name of the bulkhead.

        Returns:
            Bulkhead instance, or None if not found.
        """
        name = bulkhead_name_or_none(name)
        if name is None:
            return None
        with self._lock:
            return self._bulkheads.get(name)

    def remove(self, name: str) -> bool:
        """Remove a bulkhead from the registry.

        Args:
            name: Name of the bulkhead to remove.

        Returns:
            True if removed, False if not found.
        """
        name = bulkhead_name_or_none(name)
        if name is None:
            return False
        with self._lock:
            if name in self._bulkheads:
                del self._bulkheads[name]
                return True
            return False

    def list_all(self) -> Dict[str, BulkheadMetrics]:
        """Get metrics for all registered bulkheads.

        Returns:
            Dictionary mapping bulkhead names to their metrics.
        """
        with self._lock:
            return {
                name: bulkhead.metrics
                for name, bulkhead in self._bulkheads.items()
            }
