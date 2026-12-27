"""Circuit breaker using pybreaker.

Standalone library surface: construction uses the real pybreaker
1.4 kwargs (fail_max/reset_timeout/name, same surface as the main
tree's BreakerCore adapter). The former failure_threshold /
recovery_timeout / timeout kwargs do not exist in pybreaker, so
importing this module raised TypeError. Unknown breaker names
fail closed instead of silently returning the api breaker (db
failures must never be counted on the api breaker).
"""
from pybreaker import CircuitBreaker
import logging

logger = logging.getLogger(__name__)

# Circuit breaker configuration
db_circuit_breaker = CircuitBreaker(fail_max=5, reset_timeout=30, name="db")
api_circuit_breaker = CircuitBreaker(fail_max=3, reset_timeout=60, name="api")

_BREAKERS = {
    "db": db_circuit_breaker,
    "api": api_circuit_breaker,
    "default": api_circuit_breaker,
}


def get_circuit_breaker(name: str = "default"):
    """Get configured circuit breaker by name; garbage refuses."""
    if not isinstance(name, str) or name not in _BREAKERS:
        raise ValueError("unknown circuit breaker name")
    return _BREAKERS[name]
