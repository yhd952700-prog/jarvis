"""
Retry Pattern Implementation for Jarvis AI OS.

The retry loop, stop condition and backoff waits are owned by tenacity
(Apache-2.0), the sole retry authority in ``src/`` since the 2026-12-19
global-expansion batch 4 shard C replacement. This module is only the
adapter that preserves the public JARVIS contract (``Retry`` /
``with_retry`` / ``RetryConfig`` / ``RetryStats`` /
``MaxRetriesExceededError`` and the four ``BackoffStrategy`` values);
the previous hand-written loop, delay calculation and Fibonacci cache
were deleted in that replacement. ``libs/jarvis-core`` already used
tenacity for the same job, so this also removes the second, hand-written
implementation of the same responsibility.

Backoff strategies (mapped onto tenacity wait primitives):
    - constant:    ``wait_fixed``
    - exponential: ``wait_exponential`` (base, 2*base, 4*base, ...)
    - linear:      ``wait_incrementing`` (base, 2*base, 3*base, ...)
    - fibonacci:   ``wait_chain`` of ``wait_fixed`` terms
                   (base, 2*base, 3*base, 5*base, ...)
All waits are capped at ``max_delay`` before optional jitter, exactly as
the hand-written implementation capped them.
"""

import math
import random
import threading
from dataclasses import dataclass
from enum import Enum
from types import SimpleNamespace
from typing import Any, Callable, Optional, Tuple, Type

from tenacity import (
    Retrying,
    retry_if_exception,
    stop_after_attempt,
    wait_chain,
    wait_exponential,
    wait_fixed,
    wait_incrementing,
)
from tenacity.wait import wait_base

from src.resilience.decorator import CallDecoratorMixin


class BackoffStrategy(Enum):
    """Backoff strategies for retry delay calculation.

    Attributes:
        CONSTANT: Fixed delay between retries.
        EXPONENTIAL: Delay doubles with each retry.
        LINEAR: Delay increases linearly with each retry.
        FIBONACCI: Delay follows Fibonacci sequence.
    """
    CONSTANT = "constant"
    EXPONENTIAL = "exponential"
    LINEAR = "linear"
    FIBONACCI = "fibonacci"


class MaxRetriesExceededError(Exception):
    """Raised when all retry attempts have been exhausted."""

    def __init__(self, message: str = None, attempts: int = 0, last_exception: Exception = None):
        self.attempts = attempts
        self.last_exception = last_exception
        super().__init__(
            message or f"Max retries ({attempts}) exceeded. "
            f"Last error: {last_exception}"
        )


@dataclass
class RetryStats:
    """Statistics tracked by retry logic.

    Attributes:
        total_calls: Total number of calls made.
        total_retries: Total number of retries across all calls.
        total_failures: Total number of failed calls (after all retries).
        total_successes: Total number of successful calls.
        last_retry_count: Number of retries on the last call.
    """
    total_calls: int = 0
    total_retries: int = 0
    total_failures: int = 0
    total_successes: int = 0
    last_retry_count: int = 0

    def to_dict(self) -> dict:
        """Convert stats to a dictionary.

        Returns:
            Dictionary representation of stats.
        """
        return {
            "total_calls": self.total_calls,
            "total_retries": self.total_retries,
            "total_failures": self.total_failures,
            "total_successes": self.total_successes,
            "last_retry_count": self.last_retry_count,
        }

    def reset(self) -> None:
        """Reset all statistics to initial values."""
        self.total_calls = 0
        self.total_retries = 0
        self.total_failures = 0
        self.total_successes = 0
        self.last_retry_count = 0


@dataclass
class RetryConfig:
    """Configuration for retry logic.

    Attributes:
        max_retries: Maximum number of retry attempts.
        base_delay: Base delay in seconds between retries.
        max_delay: Maximum delay in seconds (caps exponential growth).
        backoff_strategy: Strategy for calculating retry delays.
        jitter: Whether to add random jitter to delays.
        jitter_factor: Factor controlling jitter magnitude (0-1).
        retry_on_exceptions: Tuple of exception types to retry on.
        retry_condition: Optional callable that returns True to retry.
    """
    max_retries: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    backoff_strategy: BackoffStrategy = BackoffStrategy.EXPONENTIAL
    jitter: bool = False
    jitter_factor: float = 0.1
    retry_on_exceptions: Tuple[Type[Exception], ...] = (Exception,)
    retry_condition: Optional[Callable[[Exception], bool]] = None


class _JitterWait(wait_base):
    """Tenacity wait adapter adding proportional jitter to a base wait.

    Preserves the previous contract: the (already capped) delay is
    perturbed by ``uniform(-delay*jitter_factor, +delay*jitter_factor)``
    and clamped at zero, so jitter may push a delay above ``max_delay``.
    """

    def __init__(self, base_wait: wait_base, jitter_factor: float):
        self._base_wait = base_wait
        self._jitter_factor = jitter_factor

    def __call__(self, retry_state) -> float:
        delay = self._base_wait(retry_state)
        jitter_amount = delay * self._jitter_factor
        return max(0.0, delay + random.uniform(-jitter_amount, jitter_amount))


class Retry(CallDecoratorMixin):
    """Retry handler backed by tenacity, with JARVIS stats/config contract.

    Usage as a decorator::

        retry = Retry(max_retries=3, backoff_strategy=BackoffStrategy.EXPONENTIAL)

        @retry
        def call_api():
            ...

    Usage as a callable::

        retry = Retry(max_retries=3)
        result = retry(call_api, arg1, arg2)
    """

    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        backoff_strategy: BackoffStrategy = BackoffStrategy.EXPONENTIAL,
        jitter: bool = False,
        jitter_factor: float = 0.1,
        retry_on_exceptions: Optional[Tuple[Type[Exception], ...]] = None,
        retry_condition: Optional[Callable[[Exception], bool]] = None,
    ):
        """Initialize the retry handler.

        Args:
            max_retries: Maximum number of retry attempts.
            base_delay: Base delay in seconds between retries.
            max_delay: Maximum delay in seconds.
            backoff_strategy: Strategy for delay calculation.
            jitter: Whether to add random jitter.
            jitter_factor: Jitter magnitude factor (0-1).
            retry_on_exceptions: Exception types that trigger retry.
            retry_condition: Custom callable to decide retry.
        """
        # Bounded/finite config (retry sweep 2026-12-26): an unbounded
        # max_retries made the Fibonacci wait chain allocate one term
        # per retry; NaN/inf/negative delays reached time.sleep and
        # masked the real failure. Clamp at this sole authority.
        def _delay(value: float, default: float) -> float:
            try:
                v = float(value)
            except (TypeError, ValueError):
                return default
            if not math.isfinite(v):
                return default
            return min(max(v, 0.0), 3600.0)

        try:
            retries = int(max_retries)
        except (TypeError, ValueError, OverflowError):
            retries = 3
        jf = float(jitter_factor) if isinstance(
            jitter_factor, (int, float)) else 0.1
        if not math.isfinite(jf):
            jf = 0.1
        self._config = RetryConfig(
            max_retries=min(retries, 100),
            base_delay=_delay(base_delay, 1.0),
            max_delay=_delay(max_delay, 60.0),
            backoff_strategy=backoff_strategy,
            jitter=jitter,
            jitter_factor=min(max(jf, 0.0), 1.0),
            retry_on_exceptions=retry_on_exceptions or (Exception,),
            retry_condition=retry_condition,
        )
        self._stats = RetryStats()
        self._lock = threading.Lock()
        self._wait = self._build_wait()

    def _build_wait(self) -> wait_base:
        """Map the configured strategy onto tenacity wait primitives."""
        base = self._config.base_delay
        cap = self._config.max_delay
        strategy = self._config.backoff_strategy

        if strategy == BackoffStrategy.CONSTANT:
            wait = wait_fixed(min(base, cap))
        elif strategy == BackoffStrategy.LINEAR:
            wait = wait_incrementing(start=base, increment=base, max=cap)
        elif strategy == BackoffStrategy.FIBONACCI:
            # Delays: base*1, base*2, base*3, base*5, ... (each capped).
            # One chain term per possible sleep; wait_chain repeats its
            # last term, which is the capped value, matching the old cap.
            terms = [1, 2]
            while len(terms) < max(1, self._config.max_retries):
                terms.append(terms[-1] + terms[-2])
            wait = wait_chain(
                *[wait_fixed(min(base * term, cap)) for term in terms]
            )
        else:  # EXPONENTIAL (and any unknown value, as before)
            wait = wait_exponential(multiplier=base, exp_base=2, max=cap)

        if self._config.jitter:
            wait = _JitterWait(wait, self._config.jitter_factor)
        return wait

    @property
    def stats(self) -> RetryStats:
        """Get a copy of current statistics.

        Returns:
            RetryStats with current values.
        """
        with self._lock:
            return RetryStats(**self._stats.to_dict())

    def _calculate_delay(self, attempt: int) -> float:
        """Delay before retry ``attempt`` (0-indexed), via tenacity's wait.

        Kept for contract compatibility; the value comes from the same
        tenacity wait object the retry loop sleeps on.
        """
        return self._wait(SimpleNamespace(attempt_number=attempt + 1))

    def _should_retry(self, exc: Exception) -> bool:
        """Determine if an exception should trigger a retry.

        Args:
            exc: The exception that was raised.

        Returns:
            True if the operation should be retried.
        """
        # Check if exception type is in the retry list
        if not isinstance(exc, self._config.retry_on_exceptions):
            return False

        # Check custom retry condition if provided
        if self._config.retry_condition is not None:
            try:
                return bool(self._config.retry_condition(exc))
            except Exception:
                return False

        return True

    def call(self, func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        """Execute a function with retry logic (tenacity ``Retrying``).

        Args:
            func: The function to call.
            *args: Positional arguments for the function.
            **kwargs: Keyword arguments for the function.

        Returns:
            The return value of func.

        Raises:
            MaxRetriesExceededError: If all retries are exhausted, or the
                failure is not retryable (attempts = retries performed).
        """
        if self._config.max_retries < 0:
            # Preserve the old loop's behaviour: no attempt is made.
            with self._lock:
                self._stats.total_calls += 1
                self._stats.total_failures += 1
                self._stats.last_retry_count = 0
            raise MaxRetriesExceededError(
                message=(
                    f"Max retries ({self._config.max_retries}) exceeded "
                    f"after 0 retries. Last error: None"
                ),
                attempts=0,
                last_exception=None,
            )

        attempts_made = 0
        last_exception: Optional[Exception] = None

        def _invoke() -> Any:
            nonlocal attempts_made, last_exception
            attempts_made += 1
            try:
                return func(*args, **kwargs)
            except Exception as exc:
                last_exception = exc
                raise

        retrying = Retrying(
            stop=stop_after_attempt(self._config.max_retries + 1),
            wait=self._wait,
            retry=retry_if_exception(self._should_retry),
            reraise=True,
        )
        try:
            result = retrying(_invoke)
        except Exception:
            retries = max(0, attempts_made - 1)
            with self._lock:
                self._stats.total_calls += 1
                self._stats.total_failures += 1
                self._stats.total_retries += retries
                self._stats.last_retry_count = retries
            raise MaxRetriesExceededError(
                message=(
                    f"Max retries ({self._config.max_retries}) exceeded after "
                    f"{retries} retries. Last error: {last_exception}"
                ),
                attempts=retries,
                last_exception=last_exception,
            )

        retries = max(0, attempts_made - 1)
        with self._lock:
            self._stats.total_calls += 1
            self._stats.total_successes += 1
            self._stats.total_retries += retries
            self._stats.last_retry_count = retries
        return result

    def reset_stats(self) -> None:
        """Reset all statistics counters."""
        with self._lock:
            self._stats.reset()

    def __repr__(self) -> str:
        """Return a string representation of the Retry instance."""
        return (
            f"Retry(max_retries={self._config.max_retries}, "
            f"strategy={self._config.backoff_strategy.value}, "
            f"base_delay={self._config.base_delay}s)"
        )


def with_retry(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    backoff_strategy: BackoffStrategy = BackoffStrategy.EXPONENTIAL,
    jitter: bool = False,
    jitter_factor: float = 0.1,
    retry_on_exceptions: Optional[Tuple[Type[Exception], ...]] = None,
    retry_condition: Optional[Callable[[Exception], bool]] = None,
) -> Callable:
    """Decorator factory for retry logic.

    Args:
        max_retries: Maximum number of retry attempts.
        base_delay: Base delay in seconds.
        max_delay: Maximum delay cap.
        backoff_strategy: Backoff strategy to use.
        jitter: Whether to add jitter.
        jitter_factor: Jitter factor (0-1).
        retry_on_exceptions: Exception types to retry on.
        retry_condition: Custom retry condition callable.

    Returns:
        Decorator function.

    Example::

        @with_retry(max_retries=3, backoff_strategy=BackoffStrategy.EXPONENTIAL)
        def fetch_data():
            ...
    """
    retry = Retry(
        max_retries=max_retries,
        base_delay=base_delay,
        max_delay=max_delay,
        backoff_strategy=backoff_strategy,
        jitter=jitter,
        jitter_factor=jitter_factor,
        retry_on_exceptions=retry_on_exceptions,
        retry_condition=retry_condition,
    )
    return retry
