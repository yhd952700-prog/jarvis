"""Smart Model Router for Model Gateway.

Enhanced routing engine with multiple strategies:
- Task-type-based model selection
- Cost-aware routing (cheapest model meeting requirements)
- Latency-aware routing (fastest model for time-sensitive tasks)
- Quality-tier routing (best model for complex tasks)
- Fallback routing with retry logic
- Load balancing across model instances
- Configurable rules engine
- Context window matching
- Capability-based routing (vision, code, function calling, etc.)
"""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Set

from src.common import circuit_value as _cv
from src.common import fallback_value as _fv
from src.common.circuit_breaking import (
    BreakerCore,
    BreakerShellMixin,
    BreakerUnavailable,
)

from .model_registry_extended import (
    Capability,
    ModelDictMixin,
    GatewayModelTier,
    GatewayModelStatus,
    RegisteredModelExtended,
    TaskType,
)


class RoutingStrategy(str, Enum):
    """Available routing strategies."""

    COST_OPTIMIZED = "cost_optimized"
    LATENCY_OPTIMIZED = "latency_optimized"
    QUALITY_OPTIMIZED = "quality_optimized"
    BALANCED = "balanced"
    ROUND_ROBIN = "round_robin"
    LEAST_LOADED = "least_loaded"


@dataclass
class RoutingRequest:
    """Request parameters for model routing.

    Attributes:
        task_type: Type of task to perform
        required_capabilities: Set of capabilities the model must have
        estimated_input_tokens: Estimated input token count
        estimated_output_tokens: Estimated output token count
        max_latency_ms: Maximum acceptable latency in milliseconds
        max_cost: Maximum acceptable cost for the request
        min_quality_score: Minimum quality score required
        preferred_tier: Preferred model tier (economy/standard/premium)
        context_size: Total context size needed (input + output)
        user_id: User identifier for per-user routing preferences
        project_id: Project identifier for budget tracking
        metadata: Additional request metadata
    """

    task_type: TaskType = TaskType.TEXT_GENERATION
    required_capabilities: Set[Capability] = field(default_factory=set)
    estimated_input_tokens: int = 0
    estimated_output_tokens: int = 0
    max_latency_ms: Optional[float] = None
    max_cost: Optional[float] = None
    min_quality_score: Optional[float] = None
    preferred_tier: Optional[GatewayModelTier] = None
    context_size: Optional[int] = None
    user_id: Optional[str] = None
    project_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Hard-constraint caps: NaN compares False against
        # every estimate, so a NaN max_cost/max_latency let
        # every model through -- the ceiling silently vanished.
        from src.common.money_amount import finite_nonnegative
        from src.common.ratio_value import bounded_ratio

        for name in ("max_cost", "max_latency_ms"):
            value = getattr(self, name)
            if value is not None:
                checked = finite_nonnegative(value)
                if checked is None:
                    raise ValueError(f"{name} must be finite and >= 0")
                setattr(self, name, checked)
        if self.min_quality_score is not None:
            checked_q = bounded_ratio(
                self.min_quality_score, low=0.0, high=1.0)
            if checked_q is None:
                raise ValueError(
                    "min_quality_score must be finite within [0, 1]")
            self.min_quality_score = checked_q
        # router-check: 其余请求字段同判定——字符串 task_type/
        # tier 迟崩 .value、裸串能力逐字拆、负数/字符串估算
        # token 崩算术或让上下文门失效、metadata 裸串骑行。
        from src.common import router_value as _rtv

        self.task_type = _rtv.enum_member(
            self.task_type, TaskType, "task_type")
        self.required_capabilities = _rtv.capability_set(
            self.required_capabilities, Capability)
        self.estimated_input_tokens = _rtv.count(
            self.estimated_input_tokens, "estimated_input_tokens")
        self.estimated_output_tokens = _rtv.count(
            self.estimated_output_tokens, "estimated_output_tokens")
        self.context_size = _rtv.count_or_none(
            self.context_size, "context_size")
        self.preferred_tier = _rtv.enum_member_or_none(
            self.preferred_tier, GatewayModelTier, "preferred_tier")
        self.user_id = _rtv.optional_label(self.user_id, "user_id")
        self.project_id = _rtv.optional_label(
            self.project_id, "project_id")
        self.metadata = _rtv.metadata(self.metadata)


@dataclass
class RoutingDecision:
    """Result of a routing decision.

    Attributes:
        model: The selected model
        strategy: Strategy used for routing
        reason: Human-readable explanation
        estimated_cost: Estimated cost for the request
        estimated_latency_ms: Estimated latency
        fallback_models: List of fallback model IDs
        confidence: Confidence score (0-1) for the decision
        metadata: Additional decision metadata
    """

    model: RegisteredModelExtended
    strategy: RoutingStrategy
    reason: str
    estimated_cost: float = 0.0
    estimated_latency_ms: float = 0.0
    fallback_models: List[str] = field(default_factory=list)
    confidence: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    #: 选中瞬间原子 claim 的资格票据（opaque）：半开探针名额在
    #: route() 返回前已占用，record_*/release_claim 结清；手工
    #: 构造的 decision 无票据（None），走旧记账面。
    claim: Any = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        # fallback-check: 降级链/置信/估算形状先判定，裸串是一个
        # 模型，NaN 置信不骑行，metadata 拷贝防外部 widen。
        if not isinstance(self.strategy, RoutingStrategy):
            raise ValueError("strategy must be a RoutingStrategy member")
        self.reason = _fv.reason(self.reason)
        self.estimated_cost = _fv.estimate(
            self.estimated_cost, "estimated_cost")
        self.estimated_latency_ms = _fv.estimate(
            self.estimated_latency_ms, "estimated_latency_ms")
        self.fallback_models = _fv.model_ids(self.fallback_models)
        self.confidence = _fv.confidence(self.confidence)
        self.metadata = _fv.metadata(self.metadata)


@dataclass
class SmartRoutingRule:
    """A configurable routing rule.

    Attributes:
        name: Rule name
        condition: Callable that takes RoutingRequest and returns bool
        action: Action to take when condition matches (strategy override, model pin, etc.)
        priority: Higher priority rules evaluated first
        enabled: Whether the rule is active
        description: Human-readable description
    """

    name: str
    condition: Callable[[RoutingRequest], bool]
    action: Dict[str, Any]
    priority: int = 0
    enabled: bool = True
    description: str = ""

    def __post_init__(self) -> None:
        # fallback-check: enabled="false" 不开闸，垃圾 priority 不
        # 迟崩排序，action 形状先判定不迟崩 route。
        self.name = _fv.name(self.name)
        if not callable(self.condition):
            raise ValueError("condition must be callable")
        self.action = _fv.metadata(self.action, "action")
        if "strategy" in self.action:
            strategy = self.action["strategy"]
            if isinstance(strategy, RoutingStrategy):
                self.action["strategy"] = strategy.value
            elif strategy not in {s.value for s in RoutingStrategy}:
                raise ValueError("action strategy is not a RoutingStrategy")
        if "pinned_model" in self.action \
                and self.action["pinned_model"] is not None:
            self.action["pinned_model"] = _fv.name(
                self.action["pinned_model"], "pinned_model")
        if "stop_processing" in self.action:
            _fv.flag(self.action["stop_processing"], "stop_processing")
        self.priority = _fv.priority(self.priority)
        self.enabled = _fv.flag(self.enabled, "enabled")
        self.description = _fv.reason(self.description, "description")


class ModelCircuitBreakerState(Enum):
    """Circuit breaker states."""

    CLOSED = auto()
    OPEN = auto()
    HALF_OPEN = auto()


class ModelCircuitBreaker(BreakerShellMixin):
    """模型端点熔断壳（trigger 分片A）：判定唯一权威 pybreaker。

    经 src.common.circuit_breaking BreakerCore 单出口；保留
    record_success/record_failure/can_send_request/state 契约。
    语义迁移：closed 成功清零连续失败（旧递减 1）。
    """

    _breaker_state_enum = ModelCircuitBreakerState

    def _breaker_open_threshold(self) -> int:
        return self._core.fail_max

    def __init__(
        self,
        model_id: str,
        state: ModelCircuitBreakerState = ModelCircuitBreakerState.CLOSED,
        failure_count: int = 0,
        failure_threshold: int = 5,
        success_count: int = 0,
        success_threshold: int = 3,
        reset_timeout: float = 30.0,
        last_failure_time: float = 0.0,
        last_success_time: float = 0.0,
    ):
        if not isinstance(state, ModelCircuitBreakerState):
            raise ValueError("state must be a ModelCircuitBreakerState member")
        self.model_id = _cv.name(model_id)
        self.failure_threshold = _cv.threshold(
            "failure_threshold", failure_threshold)
        self.success_threshold = _cv.threshold(
            "success_threshold", success_threshold)
        self.reset_timeout = _cv.reset_timeout(reset_timeout)
        failure_count = _cv.restore_count("failure_count", failure_count)
        success_count = _cv.restore_count("success_count", success_count)
        self.last_failure_time = _cv.epoch(
            "last_failure_time", last_failure_time)
        self.last_success_time = _cv.epoch(
            "last_success_time", last_success_time)
        self._core = BreakerCore(
            fail_max=self.failure_threshold,
            reset_timeout=self.reset_timeout,
            success_threshold=self.success_threshold,
            name=f"model:{self.model_id}",
        )
        # 恢复语义：部分失败计数真恢复（旧实现 <阈值直接丢弃）；
        # 半开先跳闸进半开再重放成功计数，达阈值自然关闭。
        if state == ModelCircuitBreakerState.OPEN \
                or failure_count >= self.failure_threshold:
            for _ in range(self.failure_threshold):
                self._core.record_failure()
        elif state == ModelCircuitBreakerState.HALF_OPEN:
            self._core.force_half_open()
            for _ in range(min(success_count, self.success_threshold)):
                self._core.record_success()
        else:
            for _ in range(failure_count):
                self._core.record_failure()

    def record_failure(self) -> None:
        self.last_failure_time = time.time()
        self._core.record_failure()

    def record_success(self) -> None:
        self.last_success_time = time.time()
        self._core.record_success()

    def can_send_request(self) -> bool:
        return self._core.can_execute()

    def claim(self) -> Optional[tuple]:
        """原子占用一个发送名额（资格 check-then-act 合一）。

        can_send_request 只是纯检查：半开时任意多并发调用方都
        看到 True 再各自行动，探针上限形同虚设（I/J v24 实测
        上限 3、50 路全放行）。claim 经 BreakerCore.admit 在
        锁内准入：closed 不限、half-open 封顶 success_threshold、
        open/满额返回 None。票据须以 settle 结清。
        """
        try:
            return self._core.admit()
        except BreakerUnavailable:
            return None

    def settle(self, ticket: tuple, outcome: str) -> None:
        """结清 claim 票据：success/failure 记账，neutral 只释放名额。"""
        if outcome == "success":
            self.last_success_time = time.time()
        elif outcome == "failure":
            self.last_failure_time = time.time()
        self._core.complete(ticket, outcome)


@dataclass
class _RouteClaim:
    """一次 route() 选中的资格票据（opaque，decision.claim 携带）。"""

    model_id: str
    ticket: Optional[tuple]  # BreakerCore 票据；无熔断器时 None
    is_probe: bool = False
    settled: bool = False


class SmartRouter(ModelDictMixin):
    """Enhanced smart model router with multiple strategies.

    Supports:
    - Multiple routing strategies (cost, latency, quality, balanced)
    - Capability and context window matching
    - Fallback chains
    - Configurable rules engine
    - Circuit breakers per model
    - Load awareness

    Usage:
        router = SmartRouter(registry)
        decision = router.route(RoutingRequest(task_type=TaskType.CODE_GENERATION))
    """

    get_model = ModelDictMixin.get
    list_models = ModelDictMixin.list_all

    def __init__(
        self,
        models: Optional[List[RegisteredModelExtended]] = None,
        default_strategy: RoutingStrategy = RoutingStrategy.BALANCED,
    ) -> None:
        """Initialize the smart router.

        Args:
            models: List of available models
            default_strategy: Default routing strategy
        """
        self._models: Dict[str, RegisteredModelExtended] = {}
        if isinstance(default_strategy, str):
            try:
                default_strategy = RoutingStrategy(default_strategy)
            except ValueError:
                raise ValueError(
                    "default_strategy is not a RoutingStrategy") from None
        if not isinstance(default_strategy, RoutingStrategy):
            raise ValueError("default_strategy must be a RoutingStrategy")
        self._default_strategy = default_strategy
        self._rules: List[SmartRoutingRule] = []
        self._circuit_breakers: Dict[str, ModelCircuitBreaker] = {}
        self._round_robin_counters: Dict[str, int] = {}
        self._load_counters: Dict[str, int] = {}
        self._routing_history: List[RoutingDecision] = []
        # 半开探针 claim 队列（每模型 FIFO，上限即熔断器
        # success_threshold）：record_*(model_id) 无 decision 时
        # 结清最旧探针，旧调用面不变。closed claim 不入队
        # （不限并发，入队只会无界积压）。
        self._probe_claims: Dict[str, deque] = {}
        self._claims_lock = threading.Lock()

        if models is not None:
            if not isinstance(models, (list, tuple)) \
                    or len(models) > _fv.MAX_RULES:
                raise ValueError("models must be a bounded list")
            for model in models:
                self.add_model(model)

    # ------------------------------------------------------------------
    # Model management
    # ------------------------------------------------------------------

    def add_model(self, model: RegisteredModelExtended) -> None:
        """Register a model with the router.

        Args:
            model: Model to register
        """
        if not isinstance(model, RegisteredModelExtended):
            raise ValueError("model must be a RegisteredModelExtended")
        _fv.name(model.model_id, "model_id")
        self._models[model.model_id] = model
        if model.model_id not in self._circuit_breakers:
            self._circuit_breakers[model.model_id] = ModelCircuitBreaker(
                model_id=model.model_id
            )
        if model.model_id not in self._load_counters:
            self._load_counters[model.model_id] = 0

    def remove_model(self, model_id: str) -> None:
        """Remove a model from the router.

        Args:
            model_id: ID of model to remove
        """
        model_id = _fv.name(model_id, "model_id")
        self._models.pop(model_id, None)
        self._circuit_breakers.pop(model_id, None)
        self._load_counters.pop(model_id, None)

    # ------------------------------------------------------------------
    # Rules engine
    # ------------------------------------------------------------------

    def add_rule(self, rule: SmartRoutingRule) -> None:
        """Add a routing rule.

        Args:
            rule: Routing rule to add
        """
        if not isinstance(rule, SmartRoutingRule):
            raise ValueError("rule must be a SmartRoutingRule")
        if len(self._rules) >= _fv.MAX_RULES:
            raise ValueError("too many routing rules")
        self._rules.append(rule)
        self._rules.sort(key=lambda r: _fv.priority(r.priority),
                         reverse=True)

    def remove_rule(self, rule_name: str) -> None:
        """Remove a routing rule by name."""
        rule_name = _fv.name(rule_name, "rule_name")
        self._rules = [r for r in self._rules
                       if getattr(r, "name", None) != rule_name]

    # fallback-check-b: 存量/篡改形状判定（fallback_value 唯一权威）。
    # 构造后被改写的请求/模型/计数不得崩 route、不得假开闸、
    # 不得把容器 repr 骑行进 reason/metadata/统计。
    @staticmethod
    def _judged_request(request: Any) -> RoutingRequest:
        if not isinstance(request, RoutingRequest):
            raise ValueError("request must be a RoutingRequest")
        request.__post_init__()
        return request

    def _model_values(self) -> List[Any]:
        models = getattr(self, "_models", None)
        return list(models.values()) if isinstance(models, dict) else []

    def _breaker(self, model_id: Any) -> Any:
        breakers = getattr(self, "_circuit_breakers", None)
        if not isinstance(breakers, dict) \
                or _fv.label_or_none(model_id) is None:
            return None
        return breakers.get(model_id)

    @staticmethod
    def _benchmark(model: Any, task_value: str,
                   default: float) -> float:
        benchmarks = getattr(model, "benchmarks", None)
        raw = benchmarks.get(task_value) \
            if isinstance(benchmarks, dict) else None
        return _fv.benchmark_or_default(raw, default)

    def _load_key(self, model_id: Any) -> int:
        counters = getattr(self, "_load_counters", None)
        raw = counters.get(model_id) if isinstance(counters, dict) \
            and isinstance(model_id, str) else None
        judged = _fv.counter_or_none(raw)
        # 垃圾计数按最忙处置：不冒充最闲抢选。
        return judged if judged is not None else _fv.MAX_COUNTER

    def _evaluate_rules(
        self, request: RoutingRequest
    ) -> Dict[str, Any]:
        """Evaluate routing rules and return overrides.

        Args:
            request: The routing request

        Returns:
            Dictionary of routing overrides
        """
        overrides: Dict[str, Any] = {}
        rules = self._rules if isinstance(
            getattr(self, "_rules", None), (list, tuple)) else []
        for rule in rules[:_fv.MAX_RULES]:
            # 存量/篡改形状：enabled/condition 只认真 True，
            # "false" 不开闸；垃圾 action 跳过不崩 route。
            if getattr(rule, "enabled", None) is not True:
                continue
            try:
                if rule.condition(request) is True \
                        and isinstance(rule.action, dict):
                    overrides.update(rule.action)
                    if overrides.get("stop_processing") is True:
                        break
            except Exception:
                continue
        return overrides


    # ------------------------------------------------------------------
    # Qualification claim (check-then-act 合一，I/J v24)
    # ------------------------------------------------------------------

    def _try_claim(
        self, model: RegisteredModelExtended
    ) -> Optional[_RouteClaim]:
        """选中瞬间原子 claim 资格；满额/已打开返回 None 改选他人。

        _filter_eligible_models 的 can_send_request 只是咨询性
        检查——检查与行动之间名额不保留，半开探针会被并发
        调用方冲爆。真正的资格以此处 claim 成功为准。
        """
        cb = self._breaker(model.model_id)
        if cb is None:
            # 无熔断器（存量形状）：旧行为即放行，无名额可占。
            return _RouteClaim(model.model_id, None)
        claim = getattr(cb, "claim", None)
        if not callable(claim):
            return None  # 垃圾熔断器 fail-closed（过滤面同口径）
        try:
            ticket = claim()
        except Exception:
            return None
        if ticket is None:
            return None
        is_probe = bool(ticket[1]) if isinstance(ticket, tuple) \
            and len(ticket) == 2 else False
        route_claim = _RouteClaim(model.model_id, ticket, is_probe)
        if is_probe:
            with self._claims_lock:
                self._probe_claims.setdefault(
                    model.model_id, deque()).append(route_claim)
        return route_claim

    def _settle_claim(self, claim: _RouteClaim, outcome: str) -> bool:
        """结清一张票据（幂等）：释放探针名额并按结果记账。"""
        with self._claims_lock:
            if claim.settled:
                return False
            claim.settled = True
            queue = self._probe_claims.get(claim.model_id)
            if queue is not None:
                try:
                    queue.remove(claim)
                except ValueError:
                    pass
        if claim.ticket is not None:
            cb = self._breaker(claim.model_id)
            settle = getattr(cb, "settle", None)
            if callable(settle):
                try:
                    settle(claim.ticket, outcome)
                except Exception:
                    pass
        return True

    def _claim_decision(
        self, decision: RoutingDecision
    ) -> Optional[RoutingDecision]:
        """给已选 decision 上 claim；失败回滚负载计数并返回 None。"""
        claim = self._try_claim(decision.model)
        if claim is None:
            counters = getattr(self, "_load_counters", None) \
                if decision.strategy is RoutingStrategy.LEAST_LOADED \
                else None
            if isinstance(counters, dict) \
                    and decision.model.model_id in counters:
                counters[decision.model.model_id] = max(
                    0, _fv.counter_or_zero(
                        counters[decision.model.model_id]) - 1)
            return None
        decision.claim = claim
        return decision

    def release_claim(self, decision: RoutingDecision) -> None:
        """放弃执行已选 decision：释放探针名额，不记成败。

        不释放又不 record 的探针 claim 会一直占名额（与
        ProviderHealthRegistry 单飞 claim 同语义）；调用方在
        放弃/超时未执行时必须走这里，重复释放无副作用。
        """
        claim = getattr(decision, "claim", None)
        if isinstance(claim, _RouteClaim) \
                and self._settle_claim(claim, "neutral"):
            counters = getattr(self, "_load_counters", None) \
                if getattr(decision, "strategy", None) \
                is RoutingStrategy.LEAST_LOADED else None
            if isinstance(counters, dict) \
                    and claim.model_id in counters:
                counters[claim.model_id] = max(
                    0, _fv.counter_or_zero(counters[claim.model_id]) - 1)

    # ------------------------------------------------------------------
    # Filtering
    # ------------------------------------------------------------------

    def _filter_eligible_models(
        self, request: RoutingRequest
    ) -> List[RegisteredModelExtended]:
        """Filter models based on hard requirements.

        Args:
            request: Routing request with requirements

        Returns:
            List of eligible models
        """
        eligible: List[RegisteredModelExtended] = []
        for model in self._model_values():
            # 存量形状：非模型/垃圾 id/字符串 status 冒充 active
            # 一律跳过（fail-closed），不崩整表。
            if not isinstance(model, RegisteredModelExtended) \
                    or _fv.label_or_none(
                        getattr(model, "model_id", None)) is None:
                continue
            if getattr(model, "status", None) \
                    is not GatewayModelStatus.ACTIVE:
                continue

            # Circuit breaker check
            cb = self._breaker(model.model_id)
            if cb is not None:
                can_send = getattr(cb, "can_send_request", None)
                try:
                    allowed = can_send() if callable(can_send) else False
                except Exception:
                    allowed = False
                if allowed is not True:
                    continue

            # Capability check
            if request.required_capabilities:
                caps = getattr(model, "capabilities", None)
                if not isinstance(caps, (set, frozenset)) \
                        or not request.required_capabilities.issubset(caps):
                    continue

            # Context window check
            needed_context = request.context_size or (
                request.estimated_input_tokens + request.estimated_output_tokens
            )
            context_window = _fv.counter_or_none(
                getattr(model, "context_window", None))
            if needed_context > 0 and (context_window is None
                                       or needed_context > context_window):
                continue

            # Cost check (hard constraint)
            if request.max_cost is not None:
                est_cost = self._estimate_cost(model, request)
                if est_cost > request.max_cost:
                    continue

            # Latency check (hard constraint)
            if request.max_latency_ms is not None:
                est_latency = self._estimate_latency(model, request)
                if est_latency > request.max_latency_ms:
                    continue

            # Quality check (hard constraint)
            if request.min_quality_score is not None:
                task_bench = self._benchmark(
                    model, request.task_type.value, 0.0)
                if task_bench < request.min_quality_score:
                    continue

            eligible.append(model)

        return eligible

    # ------------------------------------------------------------------
    # Cost / latency estimation
    # ------------------------------------------------------------------

    def _estimate_cost(
        self, model: RegisteredModelExtended, request: RoutingRequest
    ) -> float:
        """Estimate the cost of a request for a given model.

        Args:
            model: Target model
            request: Routing request

        Returns:
            Estimated cost in dollars
        """
        # estimate-check: tampered token/price fields judged
        # (estimate_value sole authority); NaN/negative/bool
        # price or garbage tokens never poison routing scores.
        from src.common.estimate_value import price_or_zero, token_estimate_or_zero

        input_tokens = max(token_estimate_or_zero(
            getattr(request, "estimated_input_tokens", None)), 1)
        output_tokens = max(token_estimate_or_zero(
            getattr(request, "estimated_output_tokens", None)), 1)
        return (
            input_tokens / 1000.0 * price_or_zero(
                getattr(model, "cost_per_1k_input", None))
            + output_tokens / 1000.0 * price_or_zero(
                getattr(model, "cost_per_1k_output", None))
        )

    def _estimate_latency(
        self, model: RegisteredModelExtended, request: RoutingRequest
    ) -> float:
        """Estimate latency for a request.

        Args:
            model: Target model
            request: Routing request

        Returns:
            Estimated latency in milliseconds
        """
        from src.common.estimate_value import (
            latency_base_or_default, token_estimate_or_zero)

        try:
            raw_base = model.avg_latency_ms
        except Exception:
            raw_base = None
        base_latency = latency_base_or_default(raw_base)
        token_factor = (
            token_estimate_or_zero(getattr(request, "estimated_input_tokens", None))
            + token_estimate_or_zero(getattr(request, "estimated_output_tokens", None))
        ) / 1000.0
        return base_latency * (1.0 + token_factor * 0.1)

    # ------------------------------------------------------------------
    # Scoring and ranking
    # ------------------------------------------------------------------

    def _score_model(
        self,
        model: RegisteredModelExtended,
        request: RoutingRequest,
        strategy: RoutingStrategy,
    ) -> float:
        """Score a model based on the routing strategy.

        Higher score = better match.

        Args:
            model: Model to score
            request: Routing request
            strategy: Routing strategy

        Returns:
            Score (higher is better)
        """
        cost = self._estimate_cost(model, request)
        latency = self._estimate_latency(model, request)
        quality = self._benchmark(model, request.task_type.value, 0.5)
        tier = getattr(model, "tier", None)
        tier_quality = {
            GatewayModelTier.ECONOMY: 0.3,
            GatewayModelTier.STANDARD: 0.6,
            GatewayModelTier.PREMIUM: 0.9,
        }.get(tier, 0.5) if isinstance(tier, GatewayModelTier) else 0.5

        # Normalize cost using logarithmic scale for better sensitivity
        if cost <= 0:
            cost_score = 1.0
        else:
            # Log-based scoring: lower cost = higher score
            # $0.0001/request -> ~0.95, $0.01/request -> ~0.5, $1/request -> ~0.05
            cost_score = max(0.0, 1.0 - math.log10(cost * 100 + 1) / 3.0)

        # Normalize latency
        latency_score = max(0.0, 1.0 - latency / 5000.0) if latency > 0 else 1.0

        # Quality score
        quality_score = max(0.0, min(1.0, max(quality, tier_quality)))

        if strategy == RoutingStrategy.COST_OPTIMIZED:
            return cost_score * 0.90 + quality_score * 0.03 + latency_score * 0.07
        elif strategy == RoutingStrategy.LATENCY_OPTIMIZED:
            return latency_score * 0.60 + quality_score * 0.20 + cost_score * 0.20
        elif strategy == RoutingStrategy.QUALITY_OPTIMIZED:
            return quality_score * 0.60 + latency_score * 0.20 + cost_score * 0.20
        elif strategy == RoutingStrategy.BALANCED:
            return (
                cost_score * 0.34
                + latency_score * 0.33
                + quality_score * 0.33
            )
        else:
            return quality_score

    # ------------------------------------------------------------------
    # Main routing methods
    # ------------------------------------------------------------------

    def route(self, request: RoutingRequest) -> RoutingDecision:
        """Route a request to the best model.

        Args:
            request: Routing request with requirements and preferences

        Returns:
            Routing decision with selected model and metadata

        Raises:
            ValueError: If no eligible models are available
        """
        request = self._judged_request(request)
        # Evaluate rules for overrides; 存量垃圾 strategy/pinned
        # 回默认/忽略，不崩 route 也不 unhashable。
        overrides = self._evaluate_rules(request)
        strategy = self._strategy_or_default(overrides.get("strategy"))
        pinned_model = overrides.get("pinned_model")
        if not isinstance(pinned_model, str):
            pinned_model = None

        # If a specific model is pinned, use it (if eligible)
        models = self._models if isinstance(
            getattr(self, "_models", None), dict) else {}
        if pinned_model and pinned_model in models:
            model = models[pinned_model]
            eligible = self._filter_eligible_models(request)
            if model in eligible:
                rule_label = _fv.label_or_none(
                    overrides.get("rule_name")) or "unknown"
                pinned = self._claim_decision(RoutingDecision(
                    model=model,
                    strategy=strategy,
                    reason=f"Pinned by rule: {rule_label}",
                    estimated_cost=self._estimate_cost(model, request),
                    estimated_latency_ms=self._estimate_latency(model, request),
                    fallback_models=self._get_fallback_models(model, request),
                    confidence=1.0,
                    metadata={"pinned_by": rule_label},
                ))
                if pinned is not None:
                    return pinned
                # pinned 资格在行动瞬间已被占满/打开：落回普通
                # 路由改选，不把无名额的模型硬塞给调用方。

        # 资格 check-then-act 合一：过滤只是咨询，选中后原子
        # claim；claim 失败（半开探针满额/刚打开）排除该模型
        # 重选，直到有人 claim 成功或无人可选。
        excluded: Set[str] = set()
        while True:
            eligible = [
                m for m in self._filter_eligible_models(request)
                if m.model_id not in excluded
            ]
            if not eligible:
                raise ValueError(
                    f"No eligible models found for request: "
                    f"task={request.task_type.value}, "
                    f"capabilities={[c.value for c in request.required_capabilities]}"
                )
            if strategy == RoutingStrategy.ROUND_ROBIN:
                decision = self._route_round_robin(
                    eligible, request, strategy)
            elif strategy == RoutingStrategy.LEAST_LOADED:
                decision = self._route_least_loaded(
                    eligible, request, strategy)
            else:
                decision = self._route_scored(
                    eligible, request, strategy)
            claimed = self._claim_decision(decision)
            if claimed is not None:
                return claimed
            excluded.add(decision.model.model_id)

    def _route_scored(
        self,
        eligible: List[RegisteredModelExtended],
        request: RoutingRequest,
        strategy: RoutingStrategy,
    ) -> RoutingDecision:
        """Route using scoring-based strategy.

        Args:
            eligible: List of eligible models
            request: Routing request
            strategy: Routing strategy

        Returns:
            Routing decision
        """
        scored = [
            (self._score_model(m, request, strategy), m) for m in eligible
        ]
        scored.sort(key=lambda x: x[0], reverse=True)

        best_score, best_model = scored[0]
        fallback = [m.model_id for _, m in scored[1:5]]  # Top 5 as fallbacks

        return RoutingDecision(
            model=best_model,
            strategy=strategy,
            reason=f"Selected by {strategy.value} strategy with score {best_score:.3f}",
            estimated_cost=self._estimate_cost(best_model, request),
            estimated_latency_ms=self._estimate_latency(best_model, request),
            fallback_models=fallback,
            confidence=min(1.0, best_score),
            metadata={"score": best_score, "candidates": len(scored)},
        )

    def _route_round_robin(
        self,
        eligible: List[RegisteredModelExtended],
        request: RoutingRequest,
        strategy: RoutingStrategy,
    ) -> RoutingDecision:
        """Route using round-robin strategy.

        Args:
            eligible: List of eligible models
            request: Routing request
            strategy: Routing strategy

        Returns:
            Routing decision
        """
        key = request.task_type.value
        if not isinstance(getattr(self, "_round_robin_counters", None),
                          dict):
            self._round_robin_counters = {}
        counter = _fv.counter_or_zero(
            self._round_robin_counters.get(key))
        idx = counter % len(eligible)
        self._round_robin_counters[key] = \
            counter + 1 if counter < _fv.MAX_COUNTER else 0
        selected = eligible[idx]
        fallback = [
            eligible[(idx + i + 1) % len(eligible)].model_id
            for i in range(min(4, len(eligible) - 1))
        ]

        return RoutingDecision(
            model=selected,
            strategy=strategy,
            reason=f"Round-robin selection (index {idx})",
            estimated_cost=self._estimate_cost(selected, request),
            estimated_latency_ms=self._estimate_latency(selected, request),
            fallback_models=fallback,
            confidence=1.0,
            metadata={"round_robin_index": idx},
        )

    def _route_least_loaded(
        self,
        eligible: List[RegisteredModelExtended],
        request: RoutingRequest,
        strategy: RoutingStrategy,
    ) -> RoutingDecision:
        """Route using least-loaded strategy.

        Args:
            eligible: List of eligible models
            request: Routing request
            strategy: Routing strategy

        Returns:
            Routing decision
        """
        if not isinstance(getattr(self, "_load_counters", None), dict):
            self._load_counters = {}
        selected = min(eligible, key=lambda m: self._load_key(m.model_id))
        selected_load = _fv.counter_or_zero(
            self._load_counters.get(selected.model_id)) + 1
        self._load_counters[selected.model_id] = selected_load

        others = sorted(
            (m for m in eligible if m.model_id != selected.model_id),
            key=lambda m: self._load_key(m.model_id),
        )
        fallback = [m.model_id for m in others[:4]]

        return RoutingDecision(
            model=selected,
            strategy=strategy,
            reason=f"Least-loaded selection (load={selected_load})",
            estimated_cost=self._estimate_cost(selected, request),
            estimated_latency_ms=self._estimate_latency(selected, request),
            fallback_models=fallback,
            confidence=1.0,
            metadata={
                "load": selected_load,
                "total_models": len(eligible),
            },
        )

    def _get_fallback_models(
        self,
        primary: RegisteredModelExtended,
        request: RoutingRequest,
    ) -> List[str]:
        """Get fallback model IDs for a given primary model.

        Args:
            primary: Primary selected model
            request: Routing request

        Returns:
            List of fallback model IDs
        """
        eligible = self._filter_eligible_models(request)
        eligible = [m for m in eligible if m.model_id != primary.model_id]
        # Sort by quality for fallback
        eligible.sort(
            key=lambda m: self._benchmark(
                m, request.task_type.value, 0.0),
            reverse=True,
        )
        return [m.model_id for m in eligible[:4]]

    # ------------------------------------------------------------------
    # Fallback support
    # ------------------------------------------------------------------

    def get_fallback(
        self,
        failed_model_id: str,
        request: RoutingRequest,
    ) -> Optional[RoutingDecision]:
        """Get a fallback model when the primary fails.

        Args:
            failed_model_id: ID of the model that failed
            request: Original routing request

        Returns:
            Routing decision for fallback, or None if no fallback available
        """
        request = self._judged_request(request)
        failed_model_id = _fv.name(failed_model_id, "failed_model_id")
        # Record failure in circuit breaker
        cb = self._breaker(failed_model_id)
        record = getattr(cb, "record_failure", None)
        if callable(record):
            try:
                record()
            except Exception:
                pass

        # Use same strategy for fallback selection
        overrides = self._evaluate_rules(request)
        strategy = self._strategy_or_default(overrides.get("strategy"))
        if strategy in (RoutingStrategy.ROUND_ROBIN, RoutingStrategy.LEAST_LOADED):
            strategy = RoutingStrategy.QUALITY_OPTIMIZED

        excluded = {failed_model_id}
        while True:
            eligible = [
                m for m in self._filter_eligible_models(request)
                if m.model_id not in excluded
            ]
            if not eligible:
                return None
            decision = self._route_scored(eligible, request, strategy)
            claimed = self._claim_decision(decision)
            if claimed is None:
                excluded.add(decision.model.model_id)
                continue
            claimed.reason = f"Fallback: {claimed.reason}"
            claimed.metadata["is_fallback"] = True
            claimed.metadata["failed_model"] = failed_model_id
            return claimed

    def _strategy_or_default(self, value: Any) -> RoutingStrategy:
        if isinstance(value, RoutingStrategy):
            return value
        if isinstance(value, str):
            try:
                return RoutingStrategy(value)
            except ValueError:
                pass
        default = getattr(self, "_default_strategy", None)
        return default if isinstance(default, RoutingStrategy) \
            else RoutingStrategy.BALANCED

    def _record_outcome(
        self, model_id: str, *, success: bool,
        decision: Optional[RoutingDecision] = None,
    ) -> None:
        """record_success/failure 唯一判定（backend-five25）：熔断记账
        + 负载计数递减（不 below 0），此前两路逐字复制。

        claim 结清（I/J v24）：带 decision 时结清其票据；不带
        时结清该模型最旧的未结探针 claim（旧调用面不变）；
        无探针 claim 才走旧记账面，避免同一结果双记。
        """
        model_id = _fv.name(model_id, "model_id")
        outcome = "success" if success else "failure"
        claim = getattr(decision, "claim", None) \
            if decision is not None else None
        settled = False
        if isinstance(claim, _RouteClaim):
            # 带票据即以票据为准：已结清/模型不符都不回落结清
            # 他人探针（重复 record 不得误伤最旧 claim）。
            if claim.model_id == model_id:
                self._settle_claim(claim, outcome)
            settled = True
        if not settled:
            with self._claims_lock:
                queue = self._probe_claims.get(model_id)
                oldest = queue[0] if queue else None
            if oldest is not None:
                settled = self._settle_claim(oldest, outcome)
        if not settled:
            cb = self._breaker(model_id)
            record = getattr(
                cb, "record_success" if success
                else "record_failure", None)
            if callable(record):
                try:
                    record()
                except Exception:
                    pass
        counters = getattr(self, "_load_counters", None)
        if isinstance(counters, dict) and model_id in counters:
            counters[model_id] = max(
                0, _fv.counter_or_zero(counters[model_id]) - 1)

    def record_success(
        self, model_id: str,
        decision: Optional[RoutingDecision] = None,
    ) -> None:
        """Record a successful request for a model.

        Args:
            model_id: Model identifier
            decision: route() 返回的 decision（带 claim 票据时
                精确结清该票据；缺省结清最旧探针/旧记账面）
        """
        self._record_outcome(model_id, success=True, decision=decision)

    def record_failure(
        self, model_id: str,
        decision: Optional[RoutingDecision] = None,
    ) -> None:
        """Record a failed request for a model.

        Args:
            model_id: Model identifier
            decision: 同 record_success
        """
        self._record_outcome(model_id, success=False, decision=decision)

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_stats(self) -> Dict[str, Any]:
        """Get router statistics.

        Returns:
            Dictionary of router statistics
        """
        breakers = self._circuit_breakers if isinstance(
            getattr(self, "_circuit_breakers", None), dict) else {}
        circuit_breaker_stats = {}
        for mid, cb in breakers.items():
            label = _fv.label_or_none(mid)
            if label is None:
                continue
            state = getattr(getattr(cb, "state", None), "name", None)
            try:
                failures = _fv.counter_or_zero(cb.failure_count)
                successes = _fv.counter_or_zero(cb.success_count)
            except Exception:
                failures = successes = 0
            circuit_breaker_stats[label] = {
                "state": _fv.label_or_none(state) or "unknown",
                "failure_count": failures,
                "success_count": successes,
            }
        counters = self._load_counters if isinstance(
            getattr(self, "_load_counters", None), dict) else {}
        load_counters = {
            label: _fv.counter_or_zero(value)
            for mid, value in counters.items()
            if (label := _fv.label_or_none(mid)) is not None
        }
        models = self._model_values()
        rules = self._rules if isinstance(
            getattr(self, "_rules", None), (list, tuple)) else []
        return {
            "total_models": len(models),
            "active_models": sum(
                1 for m in models
                if getattr(m, "status", None)
                is GatewayModelStatus.ACTIVE
            ),
            "rules_count": len(rules),
            "default_strategy": self._strategy_or_default(None).value,
            "circuit_breakers": circuit_breaker_stats,
            "load_counters": load_counters,
        }

    def __repr__(self) -> str:
        return (
            f"SmartRouter(models={len(self._model_values())}, "
            f"strategy={self._strategy_or_default(None).value})"
        )
