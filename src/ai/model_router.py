"""Model Router — task-aware model selection (Phase 5).

Bridges the existing (but previously off-path) ``src/model_gateway`` into the
live provider selection in ``src/ai/providers.py``.

Design: ``docs/MODEL-ROUTER-DESIGN.md``.

Two things the gateway itself does NOT do that this bridge fixes (root cause,
contained here so ``src/model_gateway`` stays untouched and independently usable):

1. ``ModelRouter._get_candidates`` treats ``max_cost_per_token`` as ``pass`` and
   ignores ``max_latency_ms`` entirely — so cost/latency routing was cosmetic.
2. Capability matching uses ``getattr(caps, name)`` but the attributes are named
   ``supports_*`` — passing the documented ``"vision"`` matched nothing. We
   normalize ``vision`` → ``supports_vision``.

Two entry points:

* ``get_provider_for_task()`` — legacy opt-in path (``JARVIS_MODEL_ROUTER``
  truthy), routed over the static catalog; unchanged.
* ``provider_for_task()`` — the **live path** used by ``/v1/chat``. It routes
  over the enabled models saved in model management and falls back to the
  configured default model on any miss; ``JARVIS_MODEL_ROUTER=off`` is the
  rollout kill switch. Both paths log every decision with its reason.
"""
from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional

from src.ai.providers import (
    BaseProvider,
    FailoverProvider,
    ProviderFactory,
    ProviderType,
    get_provider,
    provider_from_config,
    resolve_provider,
)
from src.ai.model_config import vendor_for
from src.model_gateway import (
    GatewayModelRegistry,
    ModelRouter,
    GatewayProviderCapabilities,
    GatewayRegisteredModel,
    RouteResult,
)
from src.models.registry import registry_price_per_1k as _registry_price

logger = logging.getLogger("jarvis.ai.model_router")


class ModelTier(str, Enum):
    """Deployment tier: cloud API / local runtime / special (dev)."""

    CLOUD = "cloud"
    LOCAL = "local"
    SPECIAL = "special"


class NoModelAvailableError(ValueError):
    """Raised when no registered model satisfies the requested constraints."""


@dataclass(frozen=True)
class ModelProfile:
    """Static catalog entry for a routable model.

    ``cost_per_1k_tokens`` / ``typical_latency_ms`` are **budget proxies used for
    constraint filtering, not live billing**.
    """

    model_id: str
    provider: str
    model_name: str
    tier: ModelTier
    capabilities: GatewayProviderCapabilities
    cost_per_1k_tokens: float = 0.0
    typical_latency_ms: int = 1000
    base_url: str = ""
    #: 真实厂商（``provider`` 只是协议适配器名），仅用于日志展示。
    vendor: str = ""

    def __post_init__(self) -> None:
        # router-check: NaN 成本比较恒 False 会绕过成本上限、
        # 字符串延迟迟崩候选过滤，构造即判定（router_value）。
        from src.common import router_value as _rtv

        object.__setattr__(self, "model_id",
                           _rtv.label(self.model_id, "model_id"))
        object.__setattr__(
            self, "provider",
            _rtv.label(self.provider, "provider").lower())
        object.__setattr__(self, "model_name",
                           _rtv.label(self.model_name, "model_name"))
        object.__setattr__(
            self, "tier",
            _rtv.enum_member(self.tier, ModelTier, "tier"))
        if not isinstance(self.capabilities, GatewayProviderCapabilities):
            raise ValueError(
                "capabilities must be GatewayProviderCapabilities")
        object.__setattr__(
            self, "cost_per_1k_tokens",
            _rtv.cost(self.cost_per_1k_tokens, "cost_per_1k_tokens"))
        object.__setattr__(
            self, "typical_latency_ms",
            _rtv.latency_ms(self.typical_latency_ms))
        object.__setattr__(self, "base_url",
                           _rtv.config_text(self.base_url, "base_url"))
        object.__setattr__(self, "vendor",
                           _rtv.config_text(self.vendor, "vendor"))


def _caps(**kwargs: Any) -> GatewayProviderCapabilities:
    return GatewayProviderCapabilities(**kwargs)


DEFAULT_CATALOG: List[ModelProfile] = [
    # ---------------- CLOUD ----------------
    ModelProfile(
        "openai:gpt-5-mini", ProviderType.OPENAI, "gpt-5-mini", ModelTier.CLOUD,
        _caps(supports_streaming=True, supports_structured_output=True,
              supports_function_calling=True, supports_vision=True,
              max_context_tokens=128000, max_output_tokens=16384),
        0.0006, 1200,
    ),
    ModelProfile(
        "openai:gpt-5", ProviderType.OPENAI, "gpt-5", ModelTier.CLOUD,
        _caps(supports_streaming=True, supports_structured_output=True,
              supports_function_calling=True, supports_vision=True,
              max_context_tokens=200000, max_output_tokens=32768),
        0.005, 2500,
    ),
    ModelProfile(
        "anthropic:claude-sonnet", ProviderType.ANTHROPIC, "claude-sonnet", ModelTier.CLOUD,
        _caps(supports_streaming=True, supports_structured_output=True,
              supports_function_calling=True, supports_vision=True,
              max_context_tokens=200000, max_output_tokens=8192),
        0.003, 1800,
    ),
    ModelProfile(
        "google:gemini", ProviderType.GOOGLE, "gemini-2.5-flash", ModelTier.CLOUD,
        _caps(supports_streaming=True, supports_structured_output=True,
              supports_vision=True, max_context_tokens=1000000,
              max_output_tokens=8192),
        0.0005, 1400,
    ),
    ModelProfile(
        "deepseek:deepseek-chat", ProviderType.DEEPSEEK, "deepseek-chat", ModelTier.CLOUD,
        _caps(supports_streaming=True, supports_function_calling=True,
              max_context_tokens=64000, max_output_tokens=8192),
        0.0004, 1500,
    ),
    ModelProfile(
        "moonshot:kimi", ProviderType.MOONSHOT, "kimi", ModelTier.CLOUD,
        _caps(supports_streaming=True, max_context_tokens=128000, max_output_tokens=8192),
        0.0008, 1600,
    ),
    # ---------------- LOCAL ----------------
    ModelProfile(
        "ollama:qwen2.5:3b", ProviderType.OLLAMA, "qwen2.5:3b", ModelTier.LOCAL,
        _caps(supports_streaming=True, max_context_tokens=32000, max_output_tokens=4096),
        0.0, 2000,
    ),
    ModelProfile(
        "ollama:llama3", ProviderType.OLLAMA, "llama3", ModelTier.LOCAL,
        _caps(supports_streaming=True, max_context_tokens=8000, max_output_tokens=4096),
        0.0, 3000,
    ),
    # ---------------- SPECIAL (dev) ----------------
    ModelProfile(
        "mock:mock-model", ProviderType.MOCK, "mock-model", ModelTier.SPECIAL,
        _caps(supports_streaming=True, max_context_tokens=4096, max_output_tokens=1024),
        0.0, 50,
    ),
]


@dataclass(frozen=True)
class TaskProfile:
    """Routing profile for a logical task type."""

    required_capabilities: List[str]
    min_context: Optional[int] = None
    max_cost_per_token: Optional[float] = None
    max_latency_ms: Optional[int] = None
    prefer_tier: Optional[ModelTier] = None

    def __post_init__(self) -> None:
        # router-check: 裸串能力是一个（不逐字拆），NaN 上限
        # 不骑行，prefer_tier 垃圾不静默丢偏好。
        from src.common import router_value as _rtv

        object.__setattr__(
            self, "required_capabilities",
            _rtv.capability_names(self.required_capabilities))
        object.__setattr__(
            self, "min_context",
            _rtv.count_or_none(self.min_context, "min_context"))
        object.__setattr__(
            self, "max_cost_per_token",
            _rtv.cost_or_none(self.max_cost_per_token,
                              "max_cost_per_token"))
        object.__setattr__(
            self, "max_latency_ms",
            _rtv.count_or_none(self.max_latency_ms, "max_latency_ms",
                               _rtv.MAX_LATENCY_MS))
        object.__setattr__(
            self, "prefer_tier",
            _rtv.enum_member_or_none(self.prefer_tier, ModelTier,
                                     "prefer_tier"))


TASK_PROFILES: Dict[str, TaskProfile] = {
    "default": TaskProfile([], prefer_tier=ModelTier.CLOUD),
    "reasoning": TaskProfile(["function_calling"], min_context=32000, prefer_tier=ModelTier.CLOUD),
    "vision": TaskProfile(["vision"], min_context=8000, prefer_tier=ModelTier.CLOUD),
    "structured": TaskProfile(["structured_output"], min_context=8000, prefer_tier=ModelTier.CLOUD),
    "cheap_bulk": TaskProfile([], min_context=4000, max_cost_per_token=0.001),
    "privacy": TaskProfile([], min_context=4000, max_latency_ms=3000, prefer_tier=ModelTier.LOCAL),
    "embedding": TaskProfile(["embeddings"], min_context=1024, prefer_tier=ModelTier.LOCAL),
}

#: The ``TaskType`` values already defined by ``src.model_gateway``
#: (chat / summarization / embedding / ...) mapped onto the profiles above, so a
#: live caller can pass the documented task name instead of an internal profile
#: key. Aliases are additive: existing keys keep their exact semantics.
TASK_PROFILE_ALIASES: Dict[str, str] = {
    "chat": "default",
    "text_generation": "default",
    "summarization": "cheap_bulk",
    "summarize": "cheap_bulk",
    "embedding": "embedding",
}

_CATALOG_BY_ID: Dict[str, ModelProfile] = {p.model_id: p for p in DEFAULT_CATALOG}


def _norm_cap(cap: str) -> str:
    """Map documented capability names to the ``supports_*`` attribute names."""
    return cap if cap.startswith("supports_") else f"supports_{cap}"


def get_profile(model_id: str) -> Optional[ModelProfile]:
    if not isinstance(model_id, str):
        return None
    return _CATALOG_BY_ID.get(model_id.strip())


class JarvisModelRouter(ModelRouter):
    """A ``ModelRouter`` that actually enforces cost/latency and prefers a tier."""

    def __init__(
        self, registry: GatewayModelRegistry, profiles: Dict[str, ModelProfile]
    ) -> None:
        super().__init__(registry)
        # router-check: 档案表形状先判定，垃圾值不迟崩排序/过滤。
        if not isinstance(profiles, dict) or not all(
                isinstance(k, str) and isinstance(v, ModelProfile)
                for k, v in profiles.items()):
            raise ValueError(
                "profiles must map model ids to ModelProfile")
        self._profiles = dict(profiles)
        self._prefer_tier: Optional[ModelTier] = None

    def route(
        self,
        *,
        task_type: Optional[str] = None,
        prefer_tier: Optional[ModelTier] = None,
        required_capabilities: Optional[List[str]] = None,
        min_context: Optional[int] = None,
        max_cost_per_token: Optional[float] = None,
        max_latency_ms: Optional[int] = None,
        exclude_models: Optional[List[str]] = None,
        prefer_recent: bool = True,
    ) -> RouteResult:
        # router-check: prefer_tier 垃圾拒绝，不静默丢偏好选错层。
        from src.common import router_value as _rtv

        self._prefer_tier = _rtv.enum_member_or_none(
            prefer_tier, ModelTier, "prefer_tier")
        try:
            return super().route(
                required_capabilities=required_capabilities,
                min_context=min_context,
                max_cost_per_token=max_cost_per_token,
                max_latency_ms=max_latency_ms,
                exclude_models=exclude_models,
                prefer_recent=prefer_recent,
            )
        finally:
            self._prefer_tier = None

    def _get_candidates(  # type: ignore[override]
        self,
        required_capabilities: Optional[List[str]] = None,
        min_context: Optional[int] = None,
        max_cost_per_token: Optional[float] = None,
        max_latency_ms: Optional[int] = None,
        exclude_models: Optional[List[str]] = None,
        prefer_recent: bool = True,
    ) -> List[GatewayRegisteredModel]:
        """Filter candidates with REAL cost/latency enforcement + cap normalization."""
        out: List[GatewayRegisteredModel] = []
        for model in self.registry.list_active():
            if exclude_models and model.model_id in exclude_models:
                continue
            caps = model.capabilities
            if required_capabilities:
                if not all(getattr(caps, _norm_cap(c), False) for c in required_capabilities):
                    continue
            if min_context is not None and caps.max_context_tokens < min_context:
                continue
            prof = self._profiles.get(model.model_id)
            if prof is not None:
                if max_cost_per_token is not None and prof.cost_per_1k_tokens > max_cost_per_token:
                    continue
                if max_latency_ms is not None and prof.typical_latency_ms > max_latency_ms:
                    continue
            out.append(model)
        out.sort(key=lambda m: (m.last_seen if prefer_recent else m.created_at), reverse=True)
        return out

    def _sort_candidates(  # type: ignore[override]
        self, candidates: List[GatewayRegisteredModel], prefer_recent: bool = True
    ) -> List[GatewayRegisteredModel]:
        ordered = super()._sort_candidates(candidates, prefer_recent=prefer_recent)
        if self._prefer_tier is not None:
            # Stable sort: preferred tier first, base ordering preserved within tiers.
            ordered.sort(
                key=lambda m: 0
                if (self._profiles.get(m.model_id)
                    and self._profiles[m.model_id].tier == self._prefer_tier)
                else 1
            )
        return ordered


def build_default_registry() -> GatewayModelRegistry:
    registry = GatewayModelRegistry()
    for prof in DEFAULT_CATALOG:
        registry.register(
            GatewayRegisteredModel(
                model_id=prof.model_id,
                provider=prof.provider,
                model_name=prof.model_name,
                capabilities=prof.capabilities,
            )
        )
    return registry


_router_lock = threading.RLock()
_router_instance: Optional[JarvisModelRouter] = None


def get_model_router() -> JarvisModelRouter:
    """Get or create the process-wide model router (built from DEFAULT_CATALOG)."""
    global _router_instance
    if _router_instance is None:
        with _router_lock:
            if _router_instance is None:
                _router_instance = JarvisModelRouter(
                    build_default_registry(), dict(_CATALOG_BY_ID)
                )
    return _router_instance


def _resolve_profile(task_type: Optional[str]) -> TaskProfile:
    """Map a documented task type (incl. aliases) to its routing profile."""
    # router-check: 与 _is_chat_task 同归一（strip/lower/连字符），
    # 垃圾形状读未知任务，不 TypeError 崩主路。
    from src.common import router_value as _rtv

    try:
        key = _rtv.task_key(task_type)
    except ValueError:
        raise NoModelAvailableError(
            f"Unknown task_type: {task_type!r}") from None
    key = TASK_PROFILE_ALIASES.get(key, key)
    profile = TASK_PROFILES.get(key)
    if profile is None:
        raise NoModelAvailableError(f"Unknown task_type: {task_type!r}")
    return profile


def _profile_kwargs(profile: TaskProfile, overrides: Dict[str, Any]) -> Dict[str, Any]:
    kwargs: Dict[str, Any] = {
        "required_capabilities": profile.required_capabilities or None,
        "min_context": profile.min_context,
        "max_cost_per_token": profile.max_cost_per_token,
        "max_latency_ms": profile.max_latency_ms,
        "prefer_tier": profile.prefer_tier,
    }
    # router-check: 未知 override 拒绝为路由错误，不 TypeError
    # 逃逸调用方的 NoModelAvailableError 回落面。
    allowed = set(kwargs) | {"exclude_models", "prefer_recent"}
    unknown = set(overrides) - allowed
    if unknown:
        raise NoModelAvailableError(
            f"Unknown routing override: {sorted(unknown)!r}")
    kwargs.update(overrides)
    return kwargs


def route_task(task_type: Optional[str] = None, **overrides: Any) -> RouteResult:
    """Route a logical task type to a model. Raises NoModelAvailableError if none fit."""
    profile = _resolve_profile(task_type)
    try:
        return get_model_router().route(
            task_type=task_type, **_profile_kwargs(profile, overrides)
        )
    except ValueError as exc:
        raise NoModelAvailableError(
            f"No model available for task_type={task_type!r}: {exc}"
        ) from exc


#: Providers whose APIs expose an embeddings endpoint. Capabilities of a saved
#: model are not stored by model management, so routing uses these conservative
#: provider-level traits -- never a claim about a specific model name.
_EMBEDDING_PROVIDERS = frozenset({ProviderType.OPENAI, ProviderType.GOOGLE, ProviderType.OLLAMA})


def _capabilities_for_provider(provider: str) -> GatewayProviderCapabilities:
    provider = provider.strip().lower() \
        if isinstance(provider, str) else ""
    return GatewayProviderCapabilities(
        supports_streaming=True,
        supports_structured_output=provider in {"openai", "anthropic", "google"},
        supports_function_calling=provider in {"openai", "anthropic", "deepseek"},
        supports_vision=provider in {"openai", "anthropic", "google"},
        supports_embeddings=provider in _EMBEDDING_PROVIDERS,
        # Conservative window: enough for chat/embedding profiles, deliberately
        # below the 32k ``reasoning`` floor so that task is NOT silently claimed
        # for a model whose real window we do not know (it falls back instead).
        max_context_tokens=8192,
        max_output_tokens=4096,
    )


def _tier_for(provider: str) -> ModelTier:
    provider = provider.strip().lower() \
        if isinstance(provider, str) else ""
    if provider == ProviderType.OLLAMA:
        return ModelTier.LOCAL
    if provider == ProviderType.MOCK:
        return ModelTier.SPECIAL
    return ModelTier.CLOUD


def catalog_from_store(
    store: Any = None,
    *,
    visible_to: Optional[List[str]] = None,
    allow_unowned: bool = False,
    allow_owners: Optional[List[str]] = None,
) -> Dict[str, ModelProfile]:
    """Snapshot the **enabled** models saved in model management as profiles.

    Returns ``{}`` when the store is empty or unreadable. The empty result is
    meaningful: callers must fall back to the default model, never to an
    arbitrary hard-coded catalog entry (that would silently call a provider the
    operator never configured).

    ``visible_to`` / ``allow_unowned`` 按 Key 归属过滤；``allow_owners`` 再收窄
    到"本次允许借用其 Key 的账号集合"（未授权借用不进入候选，绝不静默借用）。
    """
    if store is None:
        try:
            from src.ai.model_config import get_model_config_store

            store = get_model_config_store()
        except Exception as exc:  # pragma: no cover - import/初始化故障
            logger.warning(
                "model router: model config store unavailable (%s)",
                type(exc).__name__,
            )
            return {}
    # Shape judgement sole authority: src.common.catalog_value
    # (catalog-check 20261226). A bare owner string is one principal,
    # never split into characters; "false" flags never read on.
    from src.common.catalog_value import (
        base_url_or_none,
        enabled_or_false,
        label_or_none,
        principals_or_empty,
    )

    judged_visible = (
        None if visible_to is None
        else sorted(principals_or_empty(visible_to))
    )
    try:
        records = store.list_models(
            visible_to=judged_visible,
            allow_unowned=enabled_or_false(allow_unowned),
        )
    except Exception as exc:  # pragma: no cover - 存储故障
        logger.warning(
            "model router: reading model config failed (%s)", type(exc).__name__
        )
        return {}
    if not isinstance(records, (list, tuple)):
        return {}

    allowed = (
        principals_or_empty(allow_owners)
        if allow_owners is not None else None
    )
    profiles: Dict[str, ModelProfile] = {}
    for record in records:
        if not isinstance(record, dict):
            continue
        if not enabled_or_false(record.get("enabled", True)):
            continue
        raw_owner = record.get("owner_principal")
        if raw_owner is None or raw_owner == "":
            owner = ""
        else:
            owner = label_or_none(raw_owner) or ""
            if not owner:
                continue  # unknown ownership never enters routing
        if allowed is not None and owner and owner not in allowed:
            logger.info(
                "model router: skipping model %s owned by %s (not authorized)",
                record.get("id"), owner,
            )
            continue
        model_id = label_or_none(record.get("id"))
        provider_label = label_or_none(record.get("provider"))
        provider = provider_label.lower() if provider_label else ""
        model_name = label_or_none(record.get("model"))
        base_url = base_url_or_none(record.get("base_url"))
        if not (model_id and provider and model_name) \
                or base_url is None:
            continue
        if model_id in profiles:
            continue  # duplicate id: first record wins
        # Key 级限额（S3-3 A1）：已吊销 / 模型超范围 / 花费达上限的 Key
        # 不进路由候选。没有限额行的 Key 不受影响（存量行为不变）。
        try:
            from src.ai.key_limits import evaluate_key

            block = evaluate_key(model_id, model_name)
        except Exception:  # noqa: BLE001 - 限额面故障不清空整个目录
            logger.warning(
                "model router: key limit evaluation failed for %s",
                model_id,
                exc_info=True,
            )
            block = None
        if block is not None:
            logger.info(
                "model router: skipping model %s (key limit: %s)",
                model_id,
                block.get("code"),
            )
            continue
        profiles[model_id] = ModelProfile(
            model_id=model_id,
            provider=provider,
            model_name=model_name,
            tier=_tier_for(provider),
            capabilities=_capabilities_for_provider(provider),
            base_url=base_url,
            vendor=vendor_for(provider, base_url),
        )
    return profiles


def _router_for(profiles: Dict[str, ModelProfile]) -> JarvisModelRouter:
    registry = GatewayModelRegistry()
    for profile in profiles.values():
        registry.register(
            GatewayRegisteredModel(
                model_id=profile.model_id,
                provider=profile.provider,
                model_name=profile.model_name,
                capabilities=profile.capabilities,
            )
        )
    return JarvisModelRouter(registry, dict(profiles))


def route_task_from_store(
    task_type: Optional[str] = None,
    *,
    store: Any = None,
    visible_to: Optional[List[str]] = None,
    allow_unowned: bool = False,
    allow_owners: Optional[List[str]] = None,
    **overrides: Any,
) -> RouteResult:
    """Route against the live model-management store (not the static catalog)."""
    profiles = catalog_from_store(
        store,
        visible_to=visible_to,
        allow_unowned=allow_unowned,
        allow_owners=allow_owners,
    )
    if not profiles:
        raise NoModelAvailableError("model management has no enabled models")
    profile = _resolve_profile(task_type)
    try:
        return _router_for(profiles).route(
            task_type=task_type, **_profile_kwargs(profile, overrides)
        )
    except ValueError as exc:
        raise NoModelAvailableError(
            f"No model available for task_type={task_type!r}: {exc}"
        ) from exc


def provider_type_for(result: RouteResult) -> str:
    """The providers.py provider-type string for a routing result."""
    return result.selected_model.provider


def _router_enabled() -> bool:
    # flag-check: switch judgement sole authority env_flag.
    from src.common.env_parse import env_flag
    return env_flag("JARVIS_MODEL_ROUTER", default=False)


def _routing_disabled() -> bool:
    """Explicit kill switch. Absent means "route" on the live path."""
    # flag-check: explicit off-words only; garbage/unset is
    # not a kill (env_flag default True keeps that shape).
    from src.common.env_parse import env_flag
    return not env_flag("JARVIS_MODEL_ROUTER", default=True)


#: 走「默认模型优先 + 顺序回落」的聊天类任务。聊天是用户唯一直接感知的
#: 调用：它的模型顺序必须与界面上「设为默认」的语义一致。
_CHAT_TASK_TYPES = {"", "default", "chat", "text_generation"}


def _is_chat_task(task_type: Optional[str]) -> bool:
    from src.common import router_value as _rtv

    if task_type is not None and not isinstance(task_type, str):
        return False  # garbage shape is not the empty-means-chat case
    return _rtv.task_key_or_empty(task_type) in _CHAT_TASK_TYPES


def _chat_chain_labels(record: Dict[str, Any]) -> str:
    # router-check: 标签只认单行文本，list 不 repr 骑行进链名。
    from src.common.catalog_value import label_or_none

    if not isinstance(record, dict):
        return "未知模型"
    name = label_or_none(record.get("name")) or ""
    model = label_or_none(record.get("model")) or ""
    if name and model and name != model:
        return f"{name}（{model}）"
    return name or model or "未知模型"


def _record_label(record: Dict[str, Any], key: str) -> str:
    """存量记录标签读面：垃圾读空，不 repr 骑行进比较/价格查询。"""
    from src.common.catalog_value import label_or_none

    if not isinstance(record, dict):
        return ""
    return label_or_none(record.get(key)) or ""


def _chat_chain_records(
    store: Any,
    *,
    visible_to: Optional[List[str]],
    allow_unowned: bool,
    allow_owners: Optional[List[str]],
) -> List[Dict[str, Any]]:
    """聊天候选：启用且可见/已授权的模型，**默认模型排第一**。

    ``list_models`` 自带 ``ORDER BY is_default DESC``；这里再显式稳定排序一次，
    让"默认优先"不依赖存储层 SQL，避免以后改排序时聊天顺序被悄悄改掉。
    """
    # router-check: 与 catalog_from_store 同判定口径——
    # enabled="false" 不进链、allow_unowned 假值不开无主 Key、
    # 裸串名单是一个主体（不逐字拆）、垃圾行跳过不崩整链、
    # 未知归属不进链、is_default 只有真 True 排第一、重 id
    # 首条胜（不重复进回落链）。
    from src.common.catalog_value import (
        enabled_or_false,
        label_or_none,
        principals_or_empty,
    )

    judged_visible = (
        None if visible_to is None
        else sorted(principals_or_empty(visible_to))
    )
    records = store.list_models(
        visible_to=judged_visible,
        allow_unowned=enabled_or_false(allow_unowned))
    if not isinstance(records, (list, tuple)):
        return []
    allowed = (
        principals_or_empty(allow_owners)
        if allow_owners is not None else None
    )
    out: List[Dict[str, Any]] = []
    seen_ids = set()
    for record in records:
        if not isinstance(record, dict):
            continue
        if not enabled_or_false(record.get("enabled", True)):
            continue
        model_id = label_or_none(record.get("id"))
        if not (model_id and label_or_none(record.get("provider"))
                and label_or_none(record.get("model"))):
            continue
        if model_id in seen_ids:
            continue
        raw_owner = record.get("owner_principal")
        if raw_owner is None or raw_owner == "":
            owner = ""
        else:
            owner = label_or_none(raw_owner) or ""
            if not owner:
                continue  # unknown ownership never enters routing
        if allowed is not None and owner and owner not in allowed:
            logger.info(
                "chat chain: skipping model %s owned by %s (not authorized)",
                model_id,
                owner,
            )
            continue
        seen_ids.add(model_id)
        out.append(record)
    out.sort(key=lambda item: 0 if item.get("is_default") is True else 1)
    return out


def _chat_provider_chain(
    *,
    visible_to: Optional[List[str]] = None,
    allow_unowned: bool = False,
    allow_owners: Optional[List[str]] = None,
) -> Optional[BaseProvider]:
    """聊天用的 provider 链；没有已保存模型时返回 ``None``（沿用旧回退）。

    失败顺序语义：默认模型失败 → 第二个 → ……；只有全部失败才抛出携带完整
    清单的 :class:`ProviderChainError`。默认模型**没有使用权限**时直接抛错，
    绝不静默换用其他模型 —— 否则「设为默认」在界面上就是个装饰。
    """
    try:
        from src.ai.model_config import ModelConfigError, get_model_config_store

        store = get_model_config_store()
        records = _chat_chain_records(
            store,
            visible_to=visible_to,
            allow_unowned=allow_unowned,
            allow_owners=allow_owners,
        )
    except Exception as exc:  # noqa: BLE001 - 存储故障沿用旧回退路径
        logger.warning(
            "chat chain: model config store unavailable (%s)", type(exc).__name__
        )
        return None

    if not records:
        return None

    providers: List[BaseProvider] = []
    labels: List[str] = []
    for index, record in enumerate(records):
        try:
            cfg = store.resolve(
                record["id"],
                visible_to=visible_to,
                allow_unowned=allow_unowned,
                allow_owners=allow_owners,
            )
        except ModelConfigError:
            if index == 0:
                raise
            logger.warning(
                "chat chain: skipping model %s (not resolvable for this caller)",
                record.get("id"),
            )
            continue
        if not cfg:
            continue
        providers.append(provider_from_config(cfg))
        labels.append(_chat_chain_labels(record))

    if not providers:
        return None
    if len(providers) == 1:
        return providers[0]
    logger.info("chat model chain: %s", " -> ".join(labels))
    return FailoverProvider(providers, labels=labels)


def light_mapping_status(
    *,
    visible_to: Optional[List[str]] = None,
    allow_unowned: bool = False,
    allow_owners: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """第二季 V9：chat_light 省档映射现状（不建 provider，只查事实）。

    映射生效三条件：给 ``chat_light`` 任务指派了模型、该模型在当前可见的
    聊天候选里、且注册表价格确实比默认模型便宜（任一价格未知都不启用——
    防止把更贵的模型配成「省档」，见设计 §3 价格护栏）。
    """
    out: Dict[str, Any] = {
        "configured": False,
        "light_model": None,
        "light_record_id": None,
        "default_model": None,
        "light_price": None,
        "default_price": None,
        "price_ok": False,
        "reason": "",
    }
    try:
        from src.ai.model_config import get_model_config_store

        store = get_model_config_store()
        records = _chat_chain_records(
            store,
            visible_to=visible_to,
            allow_unowned=allow_unowned,
            allow_owners=allow_owners,
        )
    except Exception:  # noqa: BLE001
        out["reason"] = "模型配置读取失败"
        return out
    if not records:
        out["reason"] = "还没有配置任何模型"
        return out
    out["default_model"] = _record_label(records[0], "model")
    out["default_price"] = _registry_price(out["default_model"])
    try:
        result = route_task_from_store(
            "chat_light",
            visible_to=visible_to,
            allow_unowned=allow_unowned,
            allow_owners=allow_owners,
        )
    except NoModelAvailableError:
        out["reason"] = "未给 chat_light 指派模型（省档路由不生效）"
        return out
    light_id = result.selected_model.model_id
    record = next((r for r in records if _record_label(r, "id") == light_id), None)
    if record is None:
        out["reason"] = "省档模型不在当前可见的聊天候选里"
        return out
    out["configured"] = True
    out["light_record_id"] = light_id
    out["light_model"] = _record_label(record, "model") or result.selected_model.model_name or ""
    out["light_price"] = _registry_price(out["light_model"])
    if out["light_price"] is None or out["default_price"] is None:
        out["reason"] = "有模型未定价，无法确认省档更便宜（映射不启用）"
    elif out["light_price"] >= out["default_price"]:
        out["reason"] = "省档模型并不比默认模型便宜（映射不启用）"
    else:
        out["price_ok"] = True
        out["reason"] = "ok"
    return out


def resolve_light_first_chain(
    *,
    visible_to: Optional[List[str]] = None,
    allow_unowned: bool = False,
    allow_owners: Optional[List[str]] = None,
) -> Optional[BaseProvider]:
    """第二季 V9：省档优先链 = [chat_light 选型] + [原聊天链]。

    映射未配/价格护栏不过/省档就是默认模型时返回 None（调用方回落原链，
    行为与未启用路由逐字一致）。构建逐项沿用 ``_chat_provider_chain`` 的
    可见性与 resolve 路径，不绕 Key 归属视角；省档或默认模型不可解析时
    返回 None，让原链按它自己的语义报错/回落，绝不静默换模型。
    """
    status = light_mapping_status(
        visible_to=visible_to,
        allow_unowned=allow_unowned,
        allow_owners=allow_owners,
    )
    if not (status["configured"] and status["price_ok"]):
        logger.info("cost routing inactive: %s", status["reason"])
        return None
    try:
        from src.ai.model_config import ModelConfigError, get_model_config_store

        store = get_model_config_store()
        records = _chat_chain_records(
            store,
            visible_to=visible_to,
            allow_unowned=allow_unowned,
            allow_owners=allow_owners,
        )
    except Exception:  # noqa: BLE001
        return None
    if not records:
        return None
    light_id = status["light_record_id"]
    if _record_label(records[0], "id") == light_id:
        logger.info("cost routing inactive: light model is already the default")
        return None

    providers_by_id: Dict[str, BaseProvider] = {}
    labels_by_id: Dict[str, str] = {}
    for record in records:
        record_id = _record_label(record, "id")
        try:
            cfg = store.resolve(
                record["id"],
                visible_to=visible_to,
                allow_unowned=allow_unowned,
                allow_owners=allow_owners,
            )
        except ModelConfigError:
            logger.info("cost routing: skipping unresolvable model %s", record_id)
            continue
        if not cfg:
            continue
        providers_by_id[record_id] = provider_from_config(cfg)
        labels_by_id[record_id] = _chat_chain_labels(record)

    if light_id not in providers_by_id or _record_label(records[0], "id") not in providers_by_id:
        return None
    ordered_ids = [light_id] + [_record_label(r, "id") for r in records
                                if _record_label(r, "id") != light_id]
    providers = [providers_by_id[i] for i in ordered_ids if i in providers_by_id]
    labels = [labels_by_id[i] for i in ordered_ids if i in labels_by_id]
    if len(providers) < 2:
        return None
    logger.info("cost routing: light-first chain: %s", " -> ".join(labels))
    return FailoverProvider(providers, labels=labels)


def _build_sensitive_local_provider(status, *, visible_to=None, allow_unowned=False, allow_owners=None):
    """Build ONLY a local Ollama provider for a sensitive task."""
    profiles = catalog_from_store(visible_to=visible_to, allow_unowned=allow_unowned, allow_owners=allow_owners)
    for prof in profiles.values():
        if prof.tier == ModelTier.LOCAL and str(prof.provider).lower() == ProviderType.OLLAMA:
            return resolve_provider(prof.model_id, visible_to=visible_to, allow_unowned=allow_unowned, allow_owners=allow_owners)
    model = status.models[0] if status.models else "qwen2.5:3b"
    return ProviderFactory.create_provider(ProviderType.OLLAMA, name="jarvis-assistant", model=model, api_key="[REDACTED]")


def provider_for_task(
    task_type: Optional[str] = None,
    *,
    model_id: Optional[str] = None,
    visible_to: Optional[List[str]] = None,
    allow_unowned: bool = False,
    allow_owners: Optional[List[str]] = None,
    light_first: bool = False,
    sensitivity: Any = None,
    metadata: Optional[Dict[str, Any]] = None,
    bot_card: Optional[Dict[str, Any]] = None,
    ollama_probe: Any = None,
) -> BaseProvider:
    """Provider for a **live** call, routed through model management.

    Precedence: explicit ``model_id`` (caller override) > task routing over the
    enabled models saved in model management > the configured default model.
    Any miss (no saved models, capability miss, unreadable store) falls back to
    the default, which is exactly the pre-routing behaviour -- so enabling this
    on the live path cannot change behaviour unless the operator saved models.

    ``visible_to`` / ``allow_owners`` 是 Key 归属视角（见 ``catalog_from_store``）；
    给定后未命中不再回退到 ``.env`` 的机器级 Key，而是明确 409。

    Every branch logs its decision and reason; ``JARVIS_MODEL_ROUTER=off``
    remains available as a rollout rollback.
    """
    # S3-3: sensitive rule outranks explicit/cost(V9 light_first)/default routing.
    from src.ai.sensitive_routing import SensitiveTaskHeldError, is_sensitive, probe_ollama, record_audit
    if is_sensitive(sensitivity, metadata, bot_card):
        status = ollama_probe() if callable(ollama_probe) else probe_ollama()
        if not status.available:
            record_audit({"event": "sensitive_task_held", "status": SensitiveTaskHeldError.status, "ollama_state": status.state.value, "task_type": task_type})
            raise SensitiveTaskHeldError(status)
        record_audit({"event": "sensitive_task_routed_local", "ollama_state": status.state.value, "model": status.models[0] if status.models else None, "task_type": task_type})
        return _build_sensitive_local_provider(status, visible_to=visible_to, allow_unowned=allow_unowned, allow_owners=allow_owners)
    if model_id:
        # router-check: 显式 model_id 垃圾拒绝，不静默回落默认
        # 模型（调用方以为在用指定模型）。
        from src.common import router_value as _rtv

        model_id = _rtv.label(model_id, "model_id")
        logger.info("model routing skipped: explicit model_id=%s", model_id)
        return resolve_provider(
            model_id,
            visible_to=visible_to,
            allow_unowned=allow_unowned,
            allow_owners=allow_owners,
        )

    if _routing_disabled():
        logger.info("model routing disabled by JARVIS_MODEL_ROUTER; using default model")
        return resolve_provider(
            visible_to=visible_to,
            allow_unowned=allow_unowned,
            allow_owners=allow_owners,
        )

    # 聊天必须与界面上「设为默认」一致：默认模型先跑，失败按顺序依次回落。
    # 以前这里走 ``prefer_tier=CLOUD``，会把用户设为默认的本地 Ollama 排到
    # 云端模型之后（且失败后不回落），"设为默认"因此成了装饰。
    if _is_chat_task(task_type):
        # 第二季 V9：调用方已判定本轮为 light 且路由开关开时，省档模型
        # 抢先、原聊天链作链尾（轻模型失败自动升档回默认）。light_first
        # 只由 gateway 在「开关开 + 本轮分级为 light」时传入；映射未配或
        # 价格护栏不过时 resolve 返回 None，逐字回落原链。
        # router-check: light_first 只有真 True 开省档链，
        # "false" 假值不开闸。
        if light_first is True and not _routing_disabled():
            light_chain = resolve_light_first_chain(
                visible_to=visible_to,
                allow_unowned=allow_unowned,
                allow_owners=allow_owners,
            )
            if light_chain is not None:
                return light_chain
        chained = _chat_provider_chain(
            visible_to=visible_to,
            allow_unowned=allow_unowned,
            allow_owners=allow_owners,
        )
        if chained is not None:
            return chained

    try:
        result = route_task_from_store(
            task_type,
            visible_to=visible_to,
            allow_unowned=allow_unowned,
            allow_owners=allow_owners,
        )
    except NoModelAvailableError as exc:
        logger.info(
            "model routing fallback: task=%s reason=%s -> default model",
            task_type or "default",
            exc,
        )
        return resolve_provider(
            visible_to=visible_to,
            allow_unowned=allow_unowned,
            allow_owners=allow_owners,
        )

    selected = result.selected_model
    provider = resolve_provider(
        selected.model_id,
        visible_to=visible_to,
        allow_unowned=allow_unowned,
        allow_owners=allow_owners,
    )
    # 非聊天任务以前只拿到单个路由结果：主模型一挂整个任务就挂。把路由
    # 自带的 fallback_models 也解析成 FailoverProvider 链（与聊天链同一套
    # 失败分类/熔断语义）；解析不了的备用项跳过并记日志，绝不因此让主
    # 路径失败。链构建异常时退回单 provider（原行为）。
    # 注意只限非聊天任务：聊天有自己的链构建（_chat_provider_chain），
    # 路由路径是它的兜底，必须保持「解析出单个 provider」的原契约。
    # fallback-check: 消费面清洗存量形状，裸串是一个、垃圾跳过、
    # 去重排除选中封顶，join 不崩主路。
    from src.common.fallback_value import model_ids_or_empty

    fallback_ids = model_ids_or_empty(
        getattr(result, "fallback_models", None),
        exclude=selected.model_id)
    if fallback_ids and not _is_chat_task(task_type):
        try:
            chain: List[BaseProvider] = [provider]
            labels: List[str] = [selected.model_name or selected.model_id]
            for fallback_id in fallback_ids:
                try:
                    fallback_provider = resolve_provider(
                        fallback_id,
                        visible_to=visible_to,
                        allow_unowned=allow_unowned,
                        allow_owners=allow_owners,
                    )
                except Exception as exc:  # noqa: BLE001 - 备用项不可解析只跳过
                    logger.info(
                        "model routing: skipping unresolvable fallback %s (%s)",
                        fallback_id, type(exc).__name__,
                    )
                    continue
                chain.append(fallback_provider)
                labels.append(
                    str(getattr(fallback_provider, "model", "") or fallback_id)
                )
            if len(chain) > 1:
                logger.info(
                    "model routing chain: task=%s %s",
                    task_type or "default", " -> ".join(labels),
                )
                return FailoverProvider(chain, labels=labels)
        except Exception as exc:  # noqa: BLE001 - 链构建失败退回单 provider
            logger.warning(
                "model routing: fallback chain build failed (%s); single provider",
                type(exc).__name__,
            )
    # provider 字段是协议适配器名（例如 openai 兼容协议），vendor 才是真实厂商；
    # 两者都记，排障时不再把 DeepSeek 误读成 OpenAI。
    logger.info(
        "model routing decision: task=%s model_id=%s provider=%s vendor=%s model=%s "
        "reason=%s fallbacks=%s",
        task_type or "default",
        selected.model_id,
        selected.provider,
        vendor_for(selected.provider, getattr(provider, "base_url", None)),
        selected.model_name,
        result.reason,
        ",".join(fallback_ids) or "-",
    )
    return provider


def get_provider_for_task(task_type: Optional[str] = None, **overrides: Any) -> BaseProvider:
    """Select a provider for a task.

    Default (router off): returns ``get_provider()`` — historical behaviour,
    unchanged. Router on: routes, then reuses the configured singleton when the
    routed provider matches it (avoids rebuilding), otherwise builds one via the
    factory. Missing credentials for a keyed provider fail closed.
    """
    if not _router_enabled():
        return get_provider()

    try:
        result = route_task(task_type, **overrides)
    except NoModelAvailableError as exc:
        logger.info(
            "model routing failed (%s); falling back to default provider", exc
        )
        return get_provider()

    # B23 env 兜底真清：路由选中的模型只从注册表取凭证；
    # 不在注册表即 fail-closed，绝不读 AI_PROVIDER_*_KEY 顶上。
    try:
        return resolve_provider(result.selected_model.model_id)
    except Exception as exc:
        raise RuntimeError(
            f"model router selected {result.selected_model.model_id!r} "
            "but it is not in the model registry; configure it in "
            "model management (fail-closed, no env key fallback)."
        ) from exc
