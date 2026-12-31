"""Extended Model Registry for Model Gateway.

Enhanced model registry with:
- Rich model metadata (provider, capabilities, context window, cost)
- Model tiers (economy, standard, premium)
- Benchmark scores across various tasks
- Model status lifecycle (active, deprecated, experimental, maintenance)
- Model versioning with semantic version support
- Feature flags per model
- Model comparison utilities
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Set

from src.common.model_value import (
    model_benchmarks_or_empty,
    model_cost_or_default,
    model_datetime_or_none,
    model_enum_or_none,
    model_id_or_none,
    model_label_or_none,
    model_owner_or_none,
    model_provider_or_none,
    model_tags_or_empty,
    model_text_or_empty,
    model_version_or_default,
)


def _enum_or_none(enum, value):
    # Shadow spelling (model-check-i): ARCHIVED/fullwidth
    # archived resurrected ACTIVE under exact comparison;
    # judgement delegates to model_value, no local copy.
    if isinstance(value, enum):
        return value
    canonical = model_enum_or_none(
        value, [member.value for member in enum])
    return enum(canonical) if canonical is not None else None


def _enum_or_default(enum, value, default):
    judged = _enum_or_none(enum, value)
    return judged if judged is not None else default


def _capabilities_or_empty(value):
    if isinstance(value, Capability) or type(value) is str:
        value = [value]
    if type(value) not in (list, tuple, set, frozenset):
        return set()
    out = set()
    # Garbage prefix (model-check-i): 100 junk rows hid the
    # real capability; bounded scan, capped collection.
    from itertools import islice
    for item in islice(iter(value), 100000):
        cap = _enum_or_none(Capability, item)
        if cap is not None:
            out.add(cap)
    return out


def _count_or_default(value, default, cap=100_000_000):
    return value if type(value) is int and 0 < value <= cap else default


class Capability(str, Enum):
    """Model capabilities."""

    TEXT_GENERATION = "text_generation"
    VISION = "vision"
    AUDIO = "audio"
    CODE_GENERATION = "code_generation"
    FUNCTION_CALLING = "function_calling"
    EMBEDDINGS = "embeddings"
    STRUCTURED_OUTPUT = "structured_output"
    STREAMING = "streaming"
    REASONING = "reasoning"
    MULTIMODAL = "multimodal"
    TOOL_USE = "tool_use"
    FINE_TUNABLE = "fine_tunable"
    IMAGE_GENERATION = "image_generation"
    VIDEO_GENERATION = "video_generation"


class GatewayModelTier(str, Enum):
    """Model quality/cost tiers."""

    ECONOMY = "economy"
    STANDARD = "standard"
    PREMIUM = "premium"


class GatewayModelStatus(str, Enum):
    """Model lifecycle status."""

    ACTIVE = "active"
    EXPERIMENTAL = "experimental"
    DEPRECATED = "deprecated"
    MAINTENANCE = "maintenance"
    ARCHIVED = "archived"


class TaskType(str, Enum):
    """Types of tasks models can perform."""

    TEXT_GENERATION = "text_generation"
    CODE_GENERATION = "code_generation"
    SUMMARIZATION = "summarization"
    TRANSLATION = "translation"
    QUESTION_ANSWERING = "question_answering"
    REASONING = "reasoning"
    VISION = "vision"
    EMBEDDING = "embedding"
    CLASSIFICATION = "classification"
    CREATIVE_WRITING = "creative_writing"


@dataclass
class ModelPricing:
    """Pricing information for a model.

    Attributes:
        cost_per_1k_input: Cost per 1000 input tokens in dollars
        cost_per_1k_output: Cost per 1000 output tokens in dollars
        cost_per_image: Cost per image (for vision models)
        cost_per_minute_audio: Cost per minute of audio
        currency: Currency code (e.g., "USD")
    """

    cost_per_1k_input: float = 0.0
    cost_per_1k_output: float = 0.0
    cost_per_image: float = 0.0
    cost_per_minute_audio: float = 0.0
    currency: str = "USD"


@dataclass
class ModelPerformance:
    """Performance characteristics of a model.

    Attributes:
        avg_latency_ms: Average latency in milliseconds
        p50_latency_ms: 50th percentile latency
        p95_latency_ms: 95th percentile latency
        p99_latency_ms: 99th percentile latency
        throughput_tokens_per_sec: Tokens per second throughput
        max_requests_per_minute: Rate limit per minute
        max_tokens_per_minute: Token rate limit per minute
    """

    avg_latency_ms: float = 500.0
    p50_latency_ms: float = 400.0
    p95_latency_ms: float = 1200.0
    p99_latency_ms: float = 2500.0
    throughput_tokens_per_sec: float = 50.0
    max_requests_per_minute: int = 3500
    max_tokens_per_minute: int = 90000


@dataclass
class ModelVersion:
    """A specific version of a model.

    Attributes:
        version: Semantic version string
        release_date: Release date of this version
        changelog: List of changes in this version
        is_latest: Whether this is the latest version
        deprecation_date: When this version will be deprecated
    """

    version: str = "1.0.0"
    release_date: Optional[str] = None
    changelog: List[str] = field(default_factory=list)
    is_latest: bool = True
    deprecation_date: Optional[str] = None


@dataclass
class FeatureFlags:
    """Feature flags for a model.

    Attributes:
        enabled: Whether the model is globally enabled
        streaming_enabled: Whether streaming is enabled
        function_calling_enabled: Whether function calling is enabled
        vision_enabled: Whether vision capabilities are enabled
        fine_tuning_enabled: Whether fine-tuning is available
        beta_features: Set of beta feature names
        experimental_features: Set of experimental feature names
    """

    enabled: bool = True
    streaming_enabled: bool = True
    function_calling_enabled: bool = False
    vision_enabled: bool = False
    fine_tuning_enabled: bool = False
    beta_features: Set[str] = field(default_factory=set)
    experimental_features: Set[str] = field(default_factory=set)


@dataclass
class RegisteredModelExtended:
    """Extended model registration with rich metadata.

    Attributes:
        model_id: Unique model identifier
        model_name: Human-readable model name
        provider: Provider name (e.g., "openai", "anthropic")
        tier: Model quality/cost tier
        status: Current lifecycle status
        capabilities: Set of model capabilities
        context_window: Maximum context window in tokens
        max_output_tokens: Maximum output tokens per request
        cost_per_1k_input: Cost per 1K input tokens (USD)
        cost_per_1k_output: Cost per 1K output tokens (USD)
        pricing: Detailed pricing information
        performance: Performance characteristics
        benchmarks: Benchmark scores keyed by task type
        versions: List of model versions
        current_version: Current active version
        feature_flags: Feature flags for this model
        description: Human-readable model description
        tags: Categorization tags
        owner: Team or individual responsible
        created_at: Registration timestamp
        updated_at: Last update timestamp
        metadata: Additional custom metadata
    """

    model_id: str
    model_name: str
    provider: str
    tier: GatewayModelTier = GatewayModelTier.STANDARD
    status: GatewayModelStatus = GatewayModelStatus.ACTIVE
    capabilities: Set[Capability] = field(default_factory=set)
    context_window: int = 8192
    max_output_tokens: int = 2048
    cost_per_1k_input: float = 0.001
    cost_per_1k_output: float = 0.002
    pricing: ModelPricing = field(default_factory=ModelPricing)
    performance: ModelPerformance = field(default_factory=ModelPerformance)
    benchmarks: Dict[str, float] = field(default_factory=dict)
    versions: List[ModelVersion] = field(default_factory=list)
    current_version: str = "1.0.0"
    feature_flags: FeatureFlags = field(default_factory=FeatureFlags)
    description: str = ""
    tags: List[str] = field(default_factory=list)
    owner: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Judge direct construction like from_dict (registry-check-g)."""
        model_id = model_id_or_none(self.model_id)
        model_name = model_label_or_none(self.model_name)
        provider = model_provider_or_none(self.provider)
        if model_id is None or model_name is None or provider is None:
            raise ValueError("model identity shape invalid")
        self.model_id = model_id
        self.model_name = model_name
        self.provider = provider
        self.tier = _enum_or_default(
            GatewayModelTier, self.tier, GatewayModelTier.STANDARD)
        self.status = _enum_or_default(
            GatewayModelStatus, self.status, GatewayModelStatus.ACTIVE)
        self.capabilities = _capabilities_or_empty(self.capabilities)
        self.context_window = _count_or_default(self.context_window, 8192)
        self.max_output_tokens = _count_or_default(
            self.max_output_tokens, 2048)
        self.cost_per_1k_input = model_cost_or_default(
            self.cost_per_1k_input, 0.001)
        self.cost_per_1k_output = model_cost_or_default(
            self.cost_per_1k_output, 0.002)
        if not isinstance(self.pricing, ModelPricing):
            self.pricing = ModelPricing()
        self.pricing.cost_per_1k_input = model_cost_or_default(
            self.pricing.cost_per_1k_input, 0.0)
        self.pricing.cost_per_1k_output = model_cost_or_default(
            self.pricing.cost_per_1k_output, 0.0)
        self.pricing.cost_per_image = model_cost_or_default(
            self.pricing.cost_per_image, 0.0)
        self.pricing.cost_per_minute_audio = model_cost_or_default(
            self.pricing.cost_per_minute_audio, 0.0)
        # Pricing currency is the locale authority
        # (currency-check-c 2026-12-28): label judgement
        # rode USDD / "US D" / ÄBC / 100-char text as a
        # currency. Junk falls back USD (existing口径),
        # shadow spelling canonicalizes.
        from src.common.locale_value import (
            currency_code_or_none)
        self.pricing.currency = currency_code_or_none(
            self.pricing.currency) or "USD"
        if not isinstance(self.performance, ModelPerformance):
            self.performance = ModelPerformance()
        for attr, default in (
                ("avg_latency_ms", 500.0), ("p50_latency_ms", 400.0),
                ("p95_latency_ms", 1200.0), ("p99_latency_ms", 2500.0),
                ("throughput_tokens_per_sec", 50.0)):
            setattr(self.performance, attr, model_cost_or_default(
                getattr(self.performance, attr, None), default))
        self.performance.max_requests_per_minute = _count_or_default(
            self.performance.max_requests_per_minute, 3500, 10_000_000)
        self.performance.max_tokens_per_minute = _count_or_default(
            self.performance.max_tokens_per_minute, 90000, 100_000_000)
        self.benchmarks = model_benchmarks_or_empty(self.benchmarks)
        self.current_version = model_version_or_default(
            self.current_version)
        versions = []
        if type(self.versions) in (list, tuple):
            from itertools import islice
            for item in islice(iter(self.versions), 100000):
                if len(versions) >= 100:
                    break
                if isinstance(item, ModelVersion):
                    versions.append(ModelVersion(
                        version=model_version_or_default(item.version),
                        release_date=model_text_or_empty(
                            item.release_date) or None,
                        changelog=model_tags_or_empty(item.changelog),
                        is_latest=item.is_latest is True,
                        deprecation_date=model_text_or_empty(
                            item.deprecation_date) or None))
        self.versions = versions or [
            ModelVersion(version=self.current_version, is_latest=True)]
        if not isinstance(self.feature_flags, FeatureFlags):
            self.feature_flags = FeatureFlags()
        for attr in ("enabled", "streaming_enabled",
                     "function_calling_enabled", "vision_enabled",
                     "fine_tuning_enabled"):
            setattr(self.feature_flags, attr,
                    getattr(self.feature_flags, attr, False) is True)
        self.feature_flags.beta_features = set(model_tags_or_empty(
            self.feature_flags.beta_features))
        self.feature_flags.experimental_features = set(
            model_tags_or_empty(
                self.feature_flags.experimental_features))
        self.description = model_text_or_empty(self.description)
        self.tags = model_tags_or_empty(self.tags)
        self.owner = model_owner_or_none(self.owner) or ""
        # Timestamps judged (model-check-i): garbage/future/
        # entity-secret created_at rode to_dict as free text
        # while the base registry judged the same field.
        now = datetime.now(timezone.utc).isoformat()
        created = model_datetime_or_none(self.created_at)
        updated = model_datetime_or_none(self.updated_at)
        self.created_at = created.isoformat() if created else now
        self.updated_at = updated.isoformat() if updated else now
        from src.common.registry_value import judged_registry_params
        self.metadata = judged_registry_params(self.metadata) or {}
        # Sync pricing fields
        if self.pricing.cost_per_1k_input == 0.0 \
                and self.cost_per_1k_input > 0:
            self.pricing.cost_per_1k_input = self.cost_per_1k_input
        if self.pricing.cost_per_1k_output == 0.0 \
                and self.cost_per_1k_output > 0:
            self.pricing.cost_per_1k_output = self.cost_per_1k_output

    def _cleaned(self):
        """Re-judged copy, or None for a tampered/invalid row."""
        try:
            return RegisteredModelExtended(
                model_id=self.model_id, model_name=self.model_name,
                provider=self.provider, tier=self.tier,
                status=self.status, capabilities=self.capabilities,
                context_window=self.context_window,
                max_output_tokens=self.max_output_tokens,
                cost_per_1k_input=self.cost_per_1k_input,
                cost_per_1k_output=self.cost_per_1k_output,
                pricing=self.pricing, performance=self.performance,
                benchmarks=self.benchmarks, versions=self.versions,
                current_version=self.current_version,
                feature_flags=self.feature_flags,
                description=self.description, tags=self.tags,
                owner=self.owner, created_at=self.created_at,
                updated_at=self.updated_at)
        except Exception:
            return None

    @property
    def avg_latency_ms(self) -> float:
        """Average latency in milliseconds (judged)."""
        perf = getattr(self, "performance", None)
        return model_cost_or_default(
            getattr(perf, "avg_latency_ms", None), 500.0)

    @property
    def is_active(self) -> bool:
        """Whether the model is active and available."""
        flags = getattr(self, "feature_flags", None)
        return self.status is GatewayModelStatus.ACTIVE \
            and getattr(flags, "enabled", False) is True

    def __repr__(self) -> str:
        # Tampered metadata secret leaked via dataclass repr
        # (model-check-j); judged fields only, like base row.
        cleaned = self._cleaned()
        if cleaned is None:
            return "RegisteredModelExtended(invalid)"
        return (f"RegisteredModelExtended(model_id={cleaned.model_id}, "
                f"provider={cleaned.provider}, "
                f"status={cleaned.status.value})")

    def has_capability(self, capability: Capability) -> bool:
        """Check if the model has a specific capability."""
        cap = _enum_or_none(Capability, capability)
        return cap is not None and cap in _capabilities_or_empty(
            getattr(self, "capabilities", None))

    def has_all_capabilities(self, required: Set[Capability]) -> bool:
        """Check if the model has all required capabilities."""
        if type(required) not in (list, tuple, set, frozenset) \
                or len(required) > 10000:
            return False
        # Duplicates are one requirement (model-check-i);
        # any garbage entry still fails closed.
        wanted = set()
        for item in required:
            cap = _enum_or_none(Capability, item)
            if cap is None:
                return False
            wanted.add(cap)
        return wanted.issubset(_capabilities_or_empty(
            getattr(self, "capabilities", None)))

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Estimate the cost for a given token count."""
        def _tokens(v):
            # Giant int crashed float conversion (model-check-j);
            # token counts are bounded like pick facts.
            return v if type(v) in (int, float) and v == v \
                and abs(v) != float("inf") and 0 < v <= 10 ** 12 else 0
        return (_tokens(input_tokens) / 1000.0 * model_cost_or_default(self.cost_per_1k_input, 0.0)
                + _tokens(output_tokens) / 1000.0 * model_cost_or_default(self.cost_per_1k_output, 0.0))

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary (judged row)."""
        cleaned = self._cleaned()
        if cleaned is None:
            raise ValueError("model row shape invalid")
        return {
            "model_id": cleaned.model_id,
            "model_name": cleaned.model_name,
            "provider": cleaned.provider,
            "tier": cleaned.tier.value,
            "status": cleaned.status.value,
            "capabilities": sorted(
                c.value for c in cleaned.capabilities),
            "context_window": cleaned.context_window,
            "max_output_tokens": cleaned.max_output_tokens,
            "cost_per_1k_input": cleaned.cost_per_1k_input,
            "cost_per_1k_output": cleaned.cost_per_1k_output,
            "benchmarks": dict(cleaned.benchmarks),
            "current_version": cleaned.current_version,
            "description": cleaned.description,
            "tags": list(cleaned.tags),
            "owner": cleaned.owner,
            "created_at": cleaned.created_at,
            "updated_at": cleaned.updated_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RegisteredModelExtended":
        """Deserialize; shapes judged fail-closed (model-check)."""
        if not isinstance(data, dict):
            raise ValueError("model row shape invalid")
        model_id = model_id_or_none(data.get("model_id"))
        model_name = model_label_or_none(data.get("model_name"))
        provider = model_provider_or_none(data.get("provider"))
        if model_id is None or model_name is None or provider is None:
            raise ValueError("model identity shape invalid")

        # No local enum/cap/count copies (model-check-i):
        # from_dict exact-compared shadow spellings the
        # direct-construction face now judges.
        return cls(
            model_id=model_id, model_name=model_name, provider=provider,
            tier=_enum_or_default(GatewayModelTier, data.get("tier"), GatewayModelTier.STANDARD),
            status=_enum_or_default(GatewayModelStatus, data.get("status"), GatewayModelStatus.ACTIVE),
            capabilities=_capabilities_or_empty(
                data.get("capabilities", [])),
            context_window=_count_or_default(data.get("context_window"), 8192),
            max_output_tokens=_count_or_default(data.get("max_output_tokens"), 2048),
            cost_per_1k_input=model_cost_or_default(data.get("cost_per_1k_input"), 0.001),
            cost_per_1k_output=model_cost_or_default(data.get("cost_per_1k_output"), 0.002),
            benchmarks=model_benchmarks_or_empty(data.get("benchmarks")),
            current_version=model_version_or_default(data.get("current_version")),
            description=model_text_or_empty(data.get("description")),
            tags=model_tags_or_empty(data.get("tags")),
            owner=model_owner_or_none(data.get("owner")) or "",
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
        )


class ModelDictMixin:
    """模型字典查询唯一权威（backend-five20 分片 B）。

    ModelRegistryExtended 与 router.SmartRouter 此前各写一份
    相同的 get/list（持 ``_models`` 字典按 id 取、列全部）。
    注册/索引/路由判定仍归各自，本 mixin 只收查询面。
    registry-check-g: 只回判定行，垃圾行/键不一致不骑行。
    """

    _models: Dict[str, "RegisteredModelExtended"]

    def _valid_models(self) -> List["RegisteredModelExtended"]:
        if type(getattr(self, "_models", None)) is not dict:
            return []
        out = []
        for key, model in list(self._models.items())[:100000]:
            if not isinstance(model, RegisteredModelExtended):
                continue
            cleaned = model._cleaned()
            if cleaned is not None and cleaned.model_id == key:
                out.append(model)
        return out

    def get(self, model_id: str) -> Optional["RegisteredModelExtended"]:
        """Get a model by ID, or None if not registered."""
        judged = model_id_or_none(model_id)
        if not judged or type(getattr(self, "_models", None)) is not dict:
            return None
        model = self._models.get(judged)
        if not isinstance(model, RegisteredModelExtended):
            return None
        cleaned = model._cleaned()
        return model if cleaned and cleaned.model_id == judged else None

    def list_all(self) -> List["RegisteredModelExtended"]:
        """List all registered models (judged rows only)."""
        return self._valid_models()


class ModelRegistryExtended(ModelDictMixin):
    """Extended model registry with rich metadata management.

    Supports:
    - Model CRUD operations
    - Filtering by capabilities, tier, status, provider
    - Model comparison
    - Version management
    - Benchmark tracking
    """

    def __init__(self) -> None:
        """Initialize the extended registry."""
        self._models: Dict[str, RegisteredModelExtended] = {}
        self._provider_index: Dict[str, List[str]] = {}
        self._capability_index: Dict[Capability, List[str]] = {}
        self._tier_index: Dict[GatewayModelTier, List[str]] = {}
        self._status_index: Dict[GatewayModelStatus, List[str]] = {}

    # ------------------------------------------------------------------
    # Model CRUD
    # ------------------------------------------------------------------

    def register(self, model: RegisteredModelExtended) -> None:
        """Register a model. Raises ValueError if ID already exists."""
        if not isinstance(model, RegisteredModelExtended) \
                or model._cleaned() is None:
            raise ValueError("model identity shape invalid")
        model.__post_init__()
        if model.model_id in self._models:
            raise ValueError("model already registered")
        if len(self._valid_models()) >= 10000:
            raise ValueError("model registry full")
        self._models[model.model_id] = model
        self._update_indexes(model)

    def unregister(self, model_id: str) -> None:
        """Unregister a model."""
        judged = model_id_or_none(model_id)
        model = self._models.pop(judged, None) if judged else None
        if isinstance(model, RegisteredModelExtended):
            self._remove_from_indexes(model)

    def update(self, model: RegisteredModelExtended) -> None:
        """Update an existing model. Raises ValueError if missing."""
        if not isinstance(model, RegisteredModelExtended) \
                or model._cleaned() is None:
            raise ValueError("model identity shape invalid")
        model.__post_init__()
        if model.model_id not in self._models:
            raise ValueError("model not found")
        old_model = self._models[model.model_id]
        if isinstance(old_model, RegisteredModelExtended):
            self._remove_from_indexes(old_model)
        model.updated_at = datetime.now(timezone.utc).isoformat()
        self._models[model.model_id] = model
        self._update_indexes(model)

    # ------------------------------------------------------------------
    # Index management
    # ------------------------------------------------------------------

    def _index_specs(self, model: RegisteredModelExtended):
        """四索引 (索引表, 键集) 唯一清单（backend-five18 分片 B）。

        此前 _update_indexes/_remove_from_indexes 各把 provider/
        capability/tier/status 四段逐字复制一遍。
        """
        cleaned = model._cleaned()
        if cleaned is None:
            return ()
        return (
            (self._provider_index, (cleaned.provider,)),
            (self._capability_index, tuple(cleaned.capabilities)),
            (self._tier_index, (cleaned.tier,)),
            (self._status_index, (cleaned.status,)),
        )

    def _update_indexes(self, model: RegisteredModelExtended) -> None:
        """Add model to all indexes."""
        for index, keys in self._index_specs(model):
            for key in keys:
                bucket = index.setdefault(key, [])
                if model.model_id not in bucket:
                    bucket.append(model.model_id)

    def _remove_from_indexes(self, model: RegisteredModelExtended) -> None:
        """Remove model from all indexes."""
        for index, keys in self._index_specs(model):
            for key in keys:
                if key in index:
                    index[key] = [
                        mid for mid in index[key] if mid != model.model_id
                    ]

    # ------------------------------------------------------------------
    # Query and filtering
    # ------------------------------------------------------------------

    def _cleaned_models(self):
        pairs = []
        for model in self._valid_models():
            cleaned = model._cleaned()
            if cleaned is not None:
                pairs.append((model, cleaned))
        return pairs

    def filter_by_capability(
        self, capability: Capability
    ) -> List[RegisteredModelExtended]:
        """Filter models by capability."""
        cap = _enum_or_none(Capability, capability)
        if cap is None:
            return []
        return [m for m, c in self._cleaned_models()
                if cap in c.capabilities]

    def filter_by_tier(
        self, tier: GatewayModelTier
    ) -> List[RegisteredModelExtended]:
        """Filter models by tier."""
        judged = _enum_or_none(GatewayModelTier, tier)
        if judged is None:
            return []
        return [m for m, c in self._cleaned_models()
                if c.tier is judged]

    def filter_by_status(
        self, status: GatewayModelStatus
    ) -> List[RegisteredModelExtended]:
        """Filter models by status."""
        judged = _enum_or_none(GatewayModelStatus, status)
        if judged is None:
            return []
        return [m for m, c in self._cleaned_models()
                if c.status is judged]

    def filter_by_provider(
        self, provider: str
    ) -> List[RegisteredModelExtended]:
        """Filter models by provider."""
        judged = model_label_or_none(provider)
        if judged is None:
            return []
        return [m for m, c in self._cleaned_models()
                if c.provider == judged]

    def query(
        self,
        *,
        capabilities: Optional[Set[Capability]] = None,
        tier: Optional[GatewayModelTier] = None,
        status: Optional[GatewayModelStatus] = None,
        provider: Optional[str] = None,
        min_context_window: Optional[int] = None,
        max_cost_per_1k_input: Optional[float] = None,
    ) -> List[RegisteredModelExtended]:
        """Query models with multiple filters (garbage filter: none)."""
        wanted_caps = None
        if capabilities is not None:
            if type(capabilities) not in (list, tuple, set, frozenset) \
                    or len(capabilities) > 10000:
                return []
            if capabilities:
                wanted_caps = set()
                for item in capabilities:
                    cap = _enum_or_none(Capability, item)
                    if cap is None:
                        return []
                    wanted_caps.add(cap)
        judged_tier = judged_status = judged_provider = None
        if tier is not None:
            judged_tier = _enum_or_none(GatewayModelTier, tier)
            if judged_tier is None:
                return []
        if status is not None:
            judged_status = _enum_or_none(GatewayModelStatus, status)
            if judged_status is None:
                return []
        if provider is not None:
            judged_provider = model_label_or_none(provider)
            if judged_provider is None:
                return []
        if min_context_window is not None and (
                type(min_context_window) is not int
                or not 0 <= min_context_window <= 100_000_000):
            return []
        if max_cost_per_1k_input is not None and (
                type(max_cost_per_1k_input) not in (int, float)
                or max_cost_per_1k_input != max_cost_per_1k_input
                or abs(max_cost_per_1k_input) == float("inf")):
            return []
        out = []
        for model, cleaned in self._cleaned_models():
            if wanted_caps and not wanted_caps.issubset(
                    cleaned.capabilities):
                continue
            if judged_tier is not None and cleaned.tier is not judged_tier:
                continue
            if judged_status is not None \
                    and cleaned.status is not judged_status:
                continue
            if judged_provider is not None \
                    and cleaned.provider != judged_provider:
                continue
            if min_context_window is not None \
                    and cleaned.context_window < min_context_window:
                continue
            if max_cost_per_1k_input is not None \
                    and cleaned.cost_per_1k_input > max_cost_per_1k_input:
                continue
            out.append(model)
        return out

    def compare(
        self, model_ids: List[str]
    ) -> Dict[str, Dict[str, Any]]:
        """Compare multiple models side by side (judged ids/rows)."""
        if type(model_ids) not in (list, tuple):
            return {}
        result: Dict[str, Dict[str, Any]] = {}
        for mid in list(model_ids)[:1000]:
            model = self.get(mid)
            if model is None:
                continue
            cleaned = model._cleaned()
            result[cleaned.model_id] = {
                "name": cleaned.model_name,
                "provider": cleaned.provider,
                "tier": cleaned.tier.value,
                "status": cleaned.status.value,
                "context_window": cleaned.context_window,
                "max_output_tokens": cleaned.max_output_tokens,
                "cost_per_1k_input": cleaned.cost_per_1k_input,
                "cost_per_1k_output": cleaned.cost_per_1k_output,
                "avg_latency_ms": cleaned.avg_latency_ms,
                "capabilities": sorted(
                    c.value for c in cleaned.capabilities),
                "benchmarks": dict(cleaned.benchmarks),
            }
        return result

    def get_best_for_task(
        self,
        task_type: TaskType,
        *,
        capabilities: Optional[Set[Capability]] = None,
        tier: Optional[GatewayModelTier] = None,
    ) -> Optional[RegisteredModelExtended]:
        """Get the best model for a task based on benchmarks."""
        judged_task = _enum_or_none(TaskType, task_type)
        if judged_task is None:
            return None
        candidates = self.query(
            capabilities=capabilities, tier=tier,
            status=GatewayModelStatus.ACTIVE)
        if not candidates:
            return None
        return max(
            candidates,
            key=lambda m: m._cleaned().benchmarks.get(
                judged_task.value, 0.0))

    def get_stats(self) -> Dict[str, Any]:
        """Get registry statistics (judged rows only)."""
        pairs = self._cleaned_models()
        by_provider: Dict[str, int] = {}
        by_tier: Dict[str, int] = {}
        by_status: Dict[str, int] = {}
        by_capability: Dict[str, int] = {}
        for _, cleaned in pairs:
            by_provider[cleaned.provider] = \
                by_provider.get(cleaned.provider, 0) + 1
            by_tier[cleaned.tier.value] = \
                by_tier.get(cleaned.tier.value, 0) + 1
            by_status[cleaned.status.value] = \
                by_status.get(cleaned.status.value, 0) + 1
            for cap in cleaned.capabilities:
                by_capability[cap.value] = \
                    by_capability.get(cap.value, 0) + 1
        return {
            "total_models": len(pairs),
            "by_provider": by_provider,
            "by_tier": by_tier,
            "by_status": by_status,
            "by_capability": by_capability,
        }

    def __len__(self) -> int:
        return len(self._valid_models())

    def __contains__(self, model_id: str) -> bool:
        return self.get(model_id) is not None

    def __repr__(self) -> str:
        return f"ModelRegistryExtended(models={len(self)})"
