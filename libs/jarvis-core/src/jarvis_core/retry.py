"""Retry utilities using tenacity."""
import inspect
import logging

from tenacity import (retry, stop_after_attempt, wait_exponential,
                      wait_random_exponential)

from ._value import attempts_or_none, finite_or_none, flag_or_none, is_async_callable

logger = logging.getLogger(__name__)


def retry_with_backoff(
    stop_attempt_number: int = 3,
    wait_min: float = 1.0,
    wait_max: float = 10.0,
    exponential_base: float = 2.0,
    jitter: bool = True,
):
    """Decorator for retry with exponential backoff; garbage refuses."""
    attempts = attempts_or_none(stop_attempt_number)
    low = finite_or_none(wait_min, low=0, high=3600)
    high = finite_or_none(wait_max, low=0, high=3600)
    base = finite_or_none(exponential_base, low=1, high=16)
    use_jitter = flag_or_none(jitter)
    if attempts is None or low is None or high is None or base is None \
            or use_jitter is None or high < low:
        raise ValueError("invalid retry parameters")
    wait = (wait_random_exponential(multiplier=low, min=low, max=high,
                                    exp_base=base)
            if use_jitter else
            wait_exponential(multiplier=low, min=low, max=high, exp=base))
    return retry(stop=stop_after_attempt(attempts), wait=wait, reraise=True)


@retry_with_backoff()
def _execute(func, args, kwargs):
    result = func(*args, **kwargs)
    if inspect.isawaitable(result):
        close = getattr(result, "close", None)
        if callable(close):
            close()
        raise TypeError("async callable not executed by safe_execute")
    return result


def safe_execute(func, *args, **kwargs):
    """Execute a sync function with retry; async never fake-succeeds."""
    if not callable(func) or is_async_callable(func):
        raise TypeError("safe_execute requires a sync callable")
    return _execute(func, args, kwargs)
