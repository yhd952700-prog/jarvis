"""Load Balancer for Model Gateway.

Load balancing features:
- Round-robin load balancing
- Least-connections load balancing
- Weighted load balancing
- Health checking of model endpoints
- Automatic failover
- Connection pooling
- Circuit breaker per model endpoint
- Latency-aware routing
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4

from src.common import failover_value as _fv
from src.common import halt_value as _hv
from src.common.circuit_breaking import BreakerCore, BreakerShellMixin


class LoadBalancingStrategy(str, Enum):
    """Load balancing strategies."""

    ROUND_ROBIN = "round_robin"
    LEAST_CONNECTIONS = "least_connections"
    WEIGHTED = "weighted"
    LEAST_LATENCY = "least_latency"
    RANDOM = "random"
    IP_HASH = "ip_hash"


class EndpointHealth(str, Enum):
    """Endpoint health status."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class EndpointCircuitBreakerState(str, Enum):
    """Circuit breaker states."""

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


@dataclass
class ModelEndpoint:
    """Represents a model endpoint instance.

    Attributes:
        endpoint_id: Unique endpoint identifier
        model_id: Model identifier this endpoint serves
        url: Endpoint URL
        provider: Provider name
        region: Deployment region
        weight: Weight for weighted load balancing
        max_connections: Maximum concurrent connections
        current_connections: Current active connections
        total_requests: Total requests served
        total_failures: Total failed requests
        avg_latency_ms: Rolling average latency
        health: Current health status
        last_health_check: Timestamp of last health check
        enabled: Whether the endpoint is enabled
        metadata: Additional endpoint metadata
    """

    endpoint_id: str = field(default_factory=lambda: str(uuid4()))
    model_id: str = ""
    url: str = ""
    provider: str = ""
    region: str = "default"
    weight: int = 100
    max_connections: int = 100
    current_connections: int = 0
    total_requests: int = 0
    total_failures: int = 0
    avg_latency_ms: float = 0.0
    health: EndpointHealth = EndpointHealth.UNKNOWN
    last_health_check: float = 0.0
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Shape judgement: failover_value sole authority. Garbage
        # never rides: enabled="false" is disabled, weight/latency
        # garbage reads bounded defaults, health string normalizes.
        self.endpoint_id = _fv.endpoint_id(self.endpoint_id) or str(uuid4())
        self.model_id = _fv.model_id(self.model_id)
        self.url = _fv.url_text(self.url)
        self.provider = _fv.provider_name(self.provider)
        self.region = _fv.region(self.region)
        self.weight = _fv.weight(self.weight)
        self.max_connections = _fv.max_connections(self.max_connections)
        self.current_connections = _fv.count(self.current_connections)
        self.total_requests = _fv.count(self.total_requests)
        self.total_failures = min(
            _fv.count(self.total_failures), self.total_requests) \
            if self.total_requests else _fv.count(self.total_failures)
        self.avg_latency_ms = _fv.latency_ms(self.avg_latency_ms)
        if isinstance(self.health, str) and not isinstance(
                self.health, EndpointHealth):
            try:
                self.health = EndpointHealth(self.health.strip().lower())
            except ValueError:
                self.health = EndpointHealth.UNKNOWN
        elif not isinstance(self.health, EndpointHealth):
            self.health = EndpointHealth.UNKNOWN
        self.last_health_check = _fv.timestamp(self.last_health_check)
        self.enabled = _fv.flag(self.enabled)
        self.metadata = _fv.metadata(self.metadata)

    @property
    def failure_rate(self) -> float:
        """Failure rate (0-1)."""
        total = _fv.count(self.total_requests)
        if total == 0:
            return 0.0
        return min(1.0, _fv.count(self.total_failures) / total)

    @property
    def utilization(self) -> float:
        """Connection utilization (0-1)."""
        return _fv.count(self.current_connections) / _fv.max_connections(
            self.max_connections)

    @property
    def is_available(self) -> bool:
        """Whether the endpoint is available to serve requests."""
        health = self.health
        if isinstance(health, str) and not isinstance(
                health, EndpointHealth):
            try:
                health = EndpointHealth(health.strip().lower())
            except ValueError:
                health = EndpointHealth.UNKNOWN
        return (
            _fv.flag(self.enabled)
            and health
            in (EndpointHealth.HEALTHY, EndpointHealth.DEGRADED)
            and _fv.count(self.current_connections)
            < _fv.max_connections(self.max_connections)
        )


@dataclass
class ConnectionPool:
    """Connection pool for a model endpoint.

    Attributes:
        endpoint_id: Endpoint identifier
        pool_size: Maximum pool size
        active_connections: Number of active connections
        idle_connections: Number of idle connections
        total_created: Total connections ever created
        total_reused: Total connections reused
        last_used: Timestamp of last use
    """

    endpoint_id: str
    pool_size: int = 20
    active_connections: int = 0
    idle_connections: int = 0
    total_created: int = 0
    total_reused: int = 0
    last_used: float = 0.0

    def __post_init__(self) -> None:
        self._lock = _hv.lock_or_new(getattr(self, "_lock", None))
        self.endpoint_id = _fv.endpoint_id(self.endpoint_id)
        self.pool_size = _fv.max_connections(self.pool_size)
        # Active may legitimately exceed a shrunk pool; never clamp
        # in-flight count away (acquire gates on >= pool_size).
        self.active_connections = _fv.count(self.active_connections)
        self.idle_connections = min(
            _fv.count(self.idle_connections),
            max(0, self.pool_size - self.active_connections))
        self.total_created = _fv.count(self.total_created)
        self.total_reused = _fv.count(self.total_reused)
        self.last_used = _fv.timestamp(self.last_used)

    @property
    def available(self) -> int:
        """Number of available connections."""
        return max(0, _fv.max_connections(self.pool_size)
                   - _fv.count(self.active_connections))

    @property
    def utilization_rate(self) -> float:
        """Pool utilization rate (0-1)."""
        return min(1.0, _fv.count(self.active_connections)
                   / _fv.max_connections(self.pool_size))

    def acquire(self) -> bool:
        """Acquire a connection from the pool.

        Returns:
            True if connection was acquired, False if pool is full
        """
        self._lock = _hv.lock_or_new(getattr(self, "_lock", None))
        with self._lock:
            self.__post_init__()
            if self.active_connections >= self.pool_size:
                return False
            if self.idle_connections > 0:
                self.idle_connections -= 1
                self.total_reused += 1
            else:
                self.total_created += 1
            self.active_connections += 1
            self.last_used = time.time()
            return True

    def release(self) -> None:
        """Release a connection back to the pool."""
        self._lock = _hv.lock_or_new(getattr(self, "_lock", None))
        with self._lock:
            self.__post_init__()
            if self.active_connections > 0:
                self.active_connections -= 1
                self.idle_connections = min(
                    self.idle_connections + 1,
                    max(0, self.pool_size - self.active_connections))


@dataclass
class HealthCheckConfig:
    """Configuration for health checking.

    Attributes:
        enabled: Whether health checking is enabled
        interval_seconds: Time between health checks
        timeout_seconds: Health check timeout
        failure_threshold: Consecutive failures to mark unhealthy
        success_threshold: Consecutive successes to mark healthy
        check_fn: Custom health check function
    """

    enabled: bool = True
    interval_seconds: float = 30.0
    timeout_seconds: float = 5.0
    failure_threshold: int = 3
    success_threshold: int = 2
    check_fn: Optional[Callable[[ModelEndpoint], bool]] = None

    def __post_init__(self) -> None:
        self.enabled = _fv.flag(self.enabled)
        self.interval_seconds = _fv.seconds(self.interval_seconds, 30.0)
        self.timeout_seconds = _fv.seconds(self.timeout_seconds, 5.0)
        self.failure_threshold = _fv.threshold(self.failure_threshold, 3)
        self.success_threshold = _fv.threshold(self.success_threshold, 2)
        if not callable(self.check_fn):
            self.check_fn = None


@dataclass
class EndpointCircuitBreakerConfig:
    """Circuit breaker configuration.

    Attributes:
        enabled: Whether circuit breaker is enabled
        failure_threshold: Number of failures to open circuit
        success_threshold: Successes to close from half-open
        reset_timeout_seconds: Time before trying again
        half_open_limit: Max requests in half-open state
    """

    enabled: bool = True
    failure_threshold: int = 5
    success_threshold: int = 3
    reset_timeout_seconds: float = 30.0
    half_open_limit: int = 3

    def __post_init__(self) -> None:
        self.enabled = _fv.flag(self.enabled)
        self.failure_threshold = _fv.threshold(self.failure_threshold, 5)
        self.success_threshold = _fv.threshold(self.success_threshold, 3)
        self.reset_timeout_seconds = _fv.seconds(
            self.reset_timeout_seconds, 30.0)
        self.half_open_limit = _fv.threshold(self.half_open_limit, 3)


class EndpointCircuitBreaker(BreakerShellMixin):
    """端点熔断壳（trigger 分片A）：判定唯一权威 pybreaker。

    经 src.common.circuit_breaking BreakerCore 单出口；保留
    allow_request/record_success/record_failure/get_state 契约，
    half_open_limit 为半开准入簿记（成功阈值判定归 pybreaker）。
    语义迁移：closed 成功清零连续失败（旧递减 1）。
    """

    _breaker_state_enum = EndpointCircuitBreakerState

    def _breaker_open_threshold(self) -> int:
        return _fv.threshold(
            getattr(self.config, "failure_threshold", None), 5)

    def _on_breaker_reset(self) -> None:
        self.half_open_requests = 0

    def __init__(
        self,
        endpoint_id: str,
        config: Optional[EndpointCircuitBreakerConfig] = None,
    ) -> None:
        self.endpoint_id = _fv.endpoint_id(endpoint_id)
        self.config = (config if isinstance(config, EndpointCircuitBreakerConfig)
                       else EndpointCircuitBreakerConfig())
        self.config.__post_init__()
        self.last_failure_time = 0.0
        self.last_success_time = 0.0
        self.half_open_requests = 0
        self._lock = threading.Lock()
        self._core = BreakerCore(
            fail_max=self.config.failure_threshold,
            reset_timeout=self.config.reset_timeout_seconds,
            success_threshold=self.config.success_threshold,
            name=f"endpoint:{self.endpoint_id}",
        )

    def peek_allow(self) -> bool:
        """Non-consuming availability probe (selection must not
        burn half-open slots; only begin_request consumes)."""
        if not _fv.flag(getattr(self.config, "enabled", None)):
            return True
        state = self.state
        if state == EndpointCircuitBreakerState.CLOSED:
            return True
        if state == EndpointCircuitBreakerState.OPEN:
            return False
        return _fv.count(self.half_open_requests) < _fv.threshold(
            getattr(self.config, "half_open_limit", None), 3)

    def allow_request(self) -> bool:
        if not _fv.flag(getattr(self.config, "enabled", None)):
            return True
        with self._lock:
            state = self.state
            if state == EndpointCircuitBreakerState.CLOSED:
                return True
            if state == EndpointCircuitBreakerState.OPEN:
                return False
            if _fv.count(self.half_open_requests) < _fv.threshold(
                    getattr(self.config, "half_open_limit", None), 3):
                self.half_open_requests = _fv.count(
                    self.half_open_requests) + 1
                return True
            return False

    def record_success(self) -> None:
        self.last_success_time = time.time()
        was_half_open = self.state == EndpointCircuitBreakerState.HALF_OPEN
        self._core.record_success()
        if was_half_open and self.state == EndpointCircuitBreakerState.CLOSED:
            self.half_open_requests = 0

    def record_failure(self) -> None:
        self.last_failure_time = time.time()
        was_half_open = self.state == EndpointCircuitBreakerState.HALF_OPEN
        self._core.record_failure()
        if was_half_open:
            self.half_open_requests = 0

    def get_state(self) -> Dict[str, Any]:
        return {
            "endpoint_id": self.endpoint_id,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "last_failure_time": self.last_failure_time,
            "last_success_time": self.last_success_time,
        }


class ModelLoadBalancer:
    """Load balancer for model endpoints.

    Supports multiple load balancing strategies, health checking,
    connection pooling, and circuit breakers.

    Usage:
        lb = ModelLoadBalancer(strategy=LoadBalancingStrategy.LEAST_CONNECTIONS)
        lb.add_endpoint(ModelEndpoint(model_id="gpt-4", url="..."))
        endpoint = lb.select_endpoint("gpt-4")
    """

    def __init__(
        self,
        strategy: LoadBalancingStrategy = LoadBalancingStrategy.ROUND_ROBIN,
        health_check_config: Optional[HealthCheckConfig] = None,
        circuit_breaker_config: Optional[EndpointCircuitBreakerConfig] = None,
    ) -> None:
        """Initialize the load balancer.

        Args:
            strategy: Default load balancing strategy
            health_check_config: Health check configuration
            circuit_breaker_config: Circuit breaker configuration
        """
        self._default_strategy = self._strategy_or_default(strategy)
        self._endpoints: Dict[str, ModelEndpoint] = {}
        self._model_endpoints: Dict[str, List[str]] = {}
        self._pools: Dict[str, ConnectionPool] = {}
        self._circuit_breakers: Dict[str, EndpointCircuitBreaker] = {}
        self._health_config = (
            health_check_config
            if isinstance(health_check_config, HealthCheckConfig)
            else HealthCheckConfig())
        self._health_config.__post_init__()
        self._cb_config = (
            circuit_breaker_config
            if isinstance(circuit_breaker_config, EndpointCircuitBreakerConfig)
            else EndpointCircuitBreakerConfig())
        self._cb_config.__post_init__()
        self._round_robin_counters: Dict[str, int] = {}
        self._health_streaks: Dict[str, Any] = {}
        self._lock = threading.Lock()
        self._latency_history: Dict[str, List[float]] = {}

    @staticmethod
    def _strategy_or_default(value: Any) -> LoadBalancingStrategy:
        if isinstance(value, LoadBalancingStrategy):
            return value
        if isinstance(value, str):
            try:
                return LoadBalancingStrategy(value.strip().lower())
            except ValueError:
                pass
        return LoadBalancingStrategy.ROUND_ROBIN

    # ------------------------------------------------------------------
    # Endpoint management
    # ------------------------------------------------------------------

    def add_endpoint(self, endpoint: ModelEndpoint) -> None:
        """Add a model endpoint to the load balancer.

        Args:
            endpoint: Endpoint to add
        """
        if not isinstance(endpoint, ModelEndpoint):
            raise TypeError("endpoint must be a ModelEndpoint")
        endpoint.__post_init__()
        if not endpoint.model_id:
            raise ValueError("endpoint model_id required")
        with self._lock:
            if (endpoint.endpoint_id not in self._endpoints
                    and len(self._endpoints) >= _fv.MAX_ENDPOINTS):
                raise ValueError("endpoint registry full")
            # Duplicate id re-registration: drop stale model routes so
            # the old model never selects the moved endpoint.
            for model_id, eids in list(self._model_endpoints.items()):
                if model_id != endpoint.model_id:
                    kept = [eid for eid in eids
                            if eid != endpoint.endpoint_id]
                    if kept:
                        self._model_endpoints[model_id] = kept
                    else:
                        del self._model_endpoints[model_id]
                        self._round_robin_counters.pop(model_id, None)
            self._endpoints[endpoint.endpoint_id] = endpoint

            if endpoint.model_id not in self._model_endpoints:
                self._model_endpoints[endpoint.model_id] = []
            if endpoint.endpoint_id not in self._model_endpoints[endpoint.model_id]:
                self._model_endpoints[endpoint.model_id].append(endpoint.endpoint_id)

            pool = self._pools.get(endpoint.endpoint_id)
            if pool is None:
                self._pools[endpoint.endpoint_id] = ConnectionPool(
                    endpoint_id=endpoint.endpoint_id,
                    pool_size=endpoint.max_connections,
                )
            else:
                # Re-registration resizes the pool; a shrunk
                # max_connections must actually take effect.
                pool.pool_size = endpoint.max_connections
                pool.__post_init__()
            self._health_streaks.pop(endpoint.endpoint_id, None)

            if endpoint.endpoint_id not in self._circuit_breakers:
                self._circuit_breakers[endpoint.endpoint_id] = (
                    EndpointCircuitBreaker(
                        endpoint_id=endpoint.endpoint_id,
                        config=self._cb_config,
                    )
                )

            if endpoint.model_id not in self._round_robin_counters:
                self._round_robin_counters[endpoint.model_id] = 0

    def remove_endpoint(self, endpoint_id: str) -> None:
        """Remove a model endpoint.

        Args:
            endpoint_id: ID of endpoint to remove
        """
        endpoint_id = _fv.endpoint_id(endpoint_id)
        if not endpoint_id:
            return
        with self._lock:
            endpoint = self._endpoints.pop(endpoint_id, None)
            if endpoint:
                model_id = endpoint.model_id
                if model_id in self._model_endpoints:
                    kept = [eid for eid in self._model_endpoints[model_id]
                            if eid != endpoint_id]
                    if kept:
                        self._model_endpoints[model_id] = kept
                    else:
                        del self._model_endpoints[model_id]
                        self._round_robin_counters.pop(model_id, None)
            self._pools.pop(endpoint_id, None)
            self._circuit_breakers.pop(endpoint_id, None)
            self._latency_history.pop(endpoint_id, None)
            self._health_streaks.pop(endpoint_id, None)

    def get_endpoint(self, endpoint_id: str) -> Optional[ModelEndpoint]:
        """Get an endpoint by ID.

        Args:
            endpoint_id: Endpoint identifier

        Returns:
            Endpoint if found, None otherwise
        """
        return self._endpoints.get(_fv.endpoint_id(endpoint_id))

    def list_endpoints(
        self, model_id: Optional[str] = None
    ) -> List[ModelEndpoint]:
        """List all endpoints, optionally filtered by model.

        Args:
            model_id: Filter by model ID

        Returns:
            List of endpoints
        """
        if model_id is not None:
            judged = _fv.model_id(model_id)
            if not judged:
                return []
            return [
                self._endpoints[eid]
                for eid in self._model_endpoints.get(judged, [])
                if eid in self._endpoints
            ]
        return list(self._endpoints.values())

    # ------------------------------------------------------------------
    # Endpoint selection
    # ------------------------------------------------------------------

    def select_endpoint(
        self,
        model_id: str,
        *,
        strategy: Optional[LoadBalancingStrategy] = None,
        request_id: Optional[str] = None,
    ) -> Optional[ModelEndpoint]:
        """Select an endpoint for a model using the configured strategy.

        Args:
            model_id: Model identifier
            strategy: Override default strategy
            request_id: Request ID for IP hash strategy

        Returns:
            Selected endpoint, or None if no available endpoints
        """
        model_id = _fv.model_id(model_id)
        if not model_id:
            return None
        effective_strategy = (
            self._strategy_or_default(strategy) if strategy is not None
            else self._strategy_or_default(self._default_strategy))
        available = self._get_available_endpoints(model_id)

        if not available:
            return None

        if effective_strategy == LoadBalancingStrategy.ROUND_ROBIN:
            return self._select_round_robin(model_id, available)
        elif effective_strategy == LoadBalancingStrategy.LEAST_CONNECTIONS:
            return self._select_least_connections(available)
        elif effective_strategy == LoadBalancingStrategy.WEIGHTED:
            return self._select_weighted(available)
        elif effective_strategy == LoadBalancingStrategy.LEAST_LATENCY:
            return self._select_least_latency(available)
        elif effective_strategy == LoadBalancingStrategy.RANDOM:
            return self._select_random(available)
        elif effective_strategy == LoadBalancingStrategy.IP_HASH:
            return self._select_ip_hash(
                model_id, available, _fv.request_key(request_id))
        else:
            return self._select_round_robin(model_id, available)

    def _get_available_endpoints(
        self, model_id: str
    ) -> List[ModelEndpoint]:
        """Get list of available endpoints for a model."""
        endpoint_ids = self._model_endpoints.get(
            _fv.model_id(model_id), [])
        available: List[ModelEndpoint] = []

        for eid in endpoint_ids:
            endpoint = self._endpoints.get(eid)
            if not endpoint or not endpoint.is_available:
                continue
            cb = self._circuit_breakers.get(eid)
            if cb and not cb.peek_allow():
                continue
            available.append(endpoint)

        return available

    def _select_round_robin(
        self, model_id: str, available: List[ModelEndpoint]
    ) -> ModelEndpoint:
        """Select using round-robin."""
        with self._lock:
            counter = _fv.count(
                self._round_robin_counters.get(model_id, 0))
            idx = counter % len(available)
            self._round_robin_counters[model_id] = counter + 1
        return available[idx]

    def _select_least_connections(
        self, available: List[ModelEndpoint]
    ) -> ModelEndpoint:
        """Select using least connections."""
        return min(available,
                   key=lambda e: _fv.count(e.current_connections))

    def _select_weighted(
        self, available: List[ModelEndpoint]
    ) -> ModelEndpoint:
        """Select using weighted random."""
        import random

        total_weight = sum(_fv.weight(e.weight) for e in available)
        if total_weight == 0:
            return available[0]

        pick = random.uniform(0, total_weight)
        for endpoint in available:
            pick -= _fv.weight(endpoint.weight)
            if pick < 0:
                return endpoint
        return available[-1]

    def _select_least_latency(
        self, available: List[ModelEndpoint]
    ) -> ModelEndpoint:
        """Select using least average latency."""
        return min(available,
                   key=lambda e: _fv.latency_rank(e.avg_latency_ms))

    def _select_random(
        self, available: List[ModelEndpoint]
    ) -> ModelEndpoint:
        """Select randomly."""
        import random

        return random.choice(available)

    def _select_ip_hash(
        self, model_id: str, available: List[ModelEndpoint], key: str
    ) -> ModelEndpoint:
        """Select using consistent hashing."""
        import hashlib

        hash_value = int(
            hashlib.md5(
                f"{model_id}:{key}".encode(), usedforsecurity=False
            ).hexdigest(), 16
        )
        idx = hash_value % len(available)
        return available[idx]

    # ------------------------------------------------------------------
    # Request lifecycle
    # ------------------------------------------------------------------

    def begin_request(self, endpoint_id: str) -> bool:
        """Begin a request on an endpoint.

        Args:
            endpoint_id: Endpoint identifier

        Returns:
            True if request was accepted, False otherwise
        """
        endpoint_id = _fv.endpoint_id(endpoint_id)
        with self._lock:
            endpoint = self._endpoints.get(endpoint_id)
            if not endpoint or not endpoint.is_available:
                return False
            cb = self._circuit_breakers.get(endpoint_id)
            if cb and not cb.peek_allow():
                return False
            pool = self._pools.get(endpoint_id)
            if pool and not pool.acquire():
                return False
            if cb and not cb.allow_request():
                if pool:
                    pool.release()
                return False
            endpoint.current_connections = _fv.count(
                endpoint.current_connections) + 1
            endpoint.total_requests = _fv.count(
                endpoint.total_requests) + 1
            return True

    def end_request(
        self,
        endpoint_id: str,
        *,
        success: bool = True,
        latency_ms: float = 0.0,
    ) -> None:
        """End a request on an endpoint.

        Args:
            endpoint_id: Endpoint identifier
            success: Whether the request succeeded
            latency_ms: Request latency in milliseconds
        """
        endpoint_id = _fv.endpoint_id(endpoint_id)
        endpoint = self._endpoints.get(endpoint_id)
        if not endpoint:
            return
        success = _fv.flag(success)
        latency_ms = _fv.latency_ms(latency_ms)

        with self._lock:
            endpoint.current_connections = max(
                0, _fv.count(endpoint.current_connections) - 1)

            if not success:
                endpoint.total_failures = _fv.count(
                    endpoint.total_failures) + 1

            # Update rolling average latency
            if latency_ms > 0:
                current_avg = _fv.latency_ms(endpoint.avg_latency_ms)
                if current_avg == 0:
                    endpoint.avg_latency_ms = latency_ms
                else:
                    alpha = 0.1
                    endpoint.avg_latency_ms = (
                        alpha * latency_ms
                        + (1 - alpha) * current_avg
                    )

                # Track latency history
                if endpoint_id not in self._latency_history:
                    self._latency_history[endpoint_id] = []
                self._latency_history[endpoint_id].append(latency_ms)
                if len(self._latency_history[endpoint_id]) > 100:
                    self._latency_history[endpoint_id] = self._latency_history[
                        endpoint_id
                    ][-100:]

        # Update circuit breaker
        cb = self._circuit_breakers.get(endpoint_id)
        if cb:
            if success:
                cb.record_success()
            else:
                cb.record_failure()

        # Release connection
        pool = self._pools.get(endpoint_id)
        if pool:
            pool.release()

    # ------------------------------------------------------------------
    # Health checking
    # ------------------------------------------------------------------

    def run_health_check(self, endpoint_id: str) -> EndpointHealth:
        """Run a health check on an endpoint.

        Args:
            endpoint_id: Endpoint identifier

        Returns:
            Health status after check
        """
        endpoint_id = _fv.endpoint_id(endpoint_id)
        endpoint = self._endpoints.get(endpoint_id)
        if not endpoint:
            return EndpointHealth.UNKNOWN
        self._health_config.__post_init__()
        if not _fv.flag(self._health_config.enabled):
            # Health checking disabled: never call check_fn, never
            # rewrite health behind the operator's back.
            health = endpoint.health
            if isinstance(health, EndpointHealth):
                return health
            try:
                return EndpointHealth(str(health).strip().lower())
            except ValueError:
                return EndpointHealth.UNKNOWN

        endpoint.last_health_check = time.time()
        check_fn = getattr(self._health_config, "check_fn", None)
        degraded = False
        if callable(check_fn):
            try:
                ok = check_fn(endpoint) is True
            except Exception:
                ok = False
        else:
            if endpoint.failure_rate > 0.5:
                ok = False
            elif endpoint.failure_rate > 0.1:
                ok = True
                degraded = True
            else:
                ok = True
        with self._lock:
            fails, successes = self._health_streaks.get(
                endpoint_id, (0, 0))
            if ok:
                fails, successes = 0, successes + 1
            else:
                fails, successes = fails + 1, 0
            self._health_streaks[endpoint_id] = (fails, successes)
            current = endpoint.health
            current = (current.value if isinstance(
                current, EndpointHealth) else "unknown")
            if degraded:
                endpoint.health = EndpointHealth.DEGRADED
            else:
                endpoint.health = EndpointHealth(_fv.health_transition(
                    current, ok, fails, successes,
                    _fv.threshold(
                        self._health_config.failure_threshold, 3),
                    _fv.threshold(
                        self._health_config.success_threshold, 2)))
            return endpoint.health

    def run_all_health_checks(self) -> Dict[str, EndpointHealth]:
        """Run health checks on all endpoints.

        Returns:
            Dictionary of endpoint_id -> health status
        """
        results: Dict[str, EndpointHealth] = {}
        for endpoint_id in list(self._endpoints.keys()):
            results[endpoint_id] = self.run_health_check(endpoint_id)
        return results

    # ------------------------------------------------------------------
    # Failover
    # ------------------------------------------------------------------

    def get_failover_endpoint(
        self,
        failed_endpoint_id: str,
        model_id: str,
    ) -> Optional[ModelEndpoint]:
        """Get a failover endpoint when the primary fails.

        Args:
            failed_endpoint_id: ID of the failed endpoint
            model_id: Model identifier

        Returns:
            Failover endpoint, or None if none available
        """
        failed_endpoint_id = _fv.endpoint_id(failed_endpoint_id)
        model_id = _fv.model_id(model_id)
        if not model_id:
            return None
        available = self._get_available_endpoints(model_id)
        available = [e for e in available if e.endpoint_id != failed_endpoint_id]

        if not available:
            return None

        # Prefer same region, then least latency
        failed = self._endpoints.get(failed_endpoint_id)
        if failed:
            same_region = [
                e for e in available
                if _fv.region(e.region) == _fv.region(failed.region)]
            if same_region:
                return min(same_region,
                           key=lambda e: _fv.latency_rank(e.avg_latency_ms))

        return min(available,
                   key=lambda e: _fv.latency_rank(e.avg_latency_ms))

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_stats(self) -> Dict[str, Any]:
        """Get load balancer statistics.

        Returns:
            Dictionary of statistics
        """
        endpoint_stats: Dict[str, Dict[str, Any]] = {}
        for eid, endpoint in self._endpoints.items():
            pool = self._pools.get(eid)
            cb = self._circuit_breakers.get(eid)
            health = endpoint.health
            if isinstance(health, str) and not isinstance(
                    health, EndpointHealth):
                try:
                    health = EndpointHealth(health.strip().lower())
                except ValueError:
                    health = EndpointHealth.UNKNOWN
            elif not isinstance(health, EndpointHealth):
                health = EndpointHealth.UNKNOWN
            endpoint_stats[eid] = {
                "model_id": _fv.model_id(endpoint.model_id),
                "health": health.value,
                "current_connections": _fv.count(
                    endpoint.current_connections),
                "max_connections": _fv.max_connections(
                    endpoint.max_connections),
                "total_requests": _fv.count(endpoint.total_requests),
                "total_failures": _fv.count(endpoint.total_failures),
                "failure_rate": endpoint.failure_rate,
                "avg_latency_ms": _fv.latency_ms(endpoint.avg_latency_ms),
                "weight": _fv.weight(endpoint.weight),
                "pool_active": _fv.count(pool.active_connections)
                if pool else 0,
                "pool_idle": _fv.count(pool.idle_connections)
                if pool else 0,
                "circuit_breaker_state": cb.state.value if cb else "unknown",
            }

        return {
            "default_strategy": self._strategy_or_default(
                self._default_strategy).value,
            "total_endpoints": len(self._endpoints),
            "healthy_endpoints": sum(
                1 for stats in endpoint_stats.values()
                if stats["health"] == EndpointHealth.HEALTHY.value
            ),
            "endpoints": endpoint_stats,
        }

    def __repr__(self) -> str:
        return (
            f"ModelLoadBalancer(endpoints={len(self._endpoints)}, "
            f"strategy={self._strategy_or_default(self._default_strategy).value})"
        )
