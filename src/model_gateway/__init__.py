"""Model Gateway for Jarvis AI OS — Phase 4

Implements:
- Provider Adapter: Wraps various AI model providers
- Model Registry: Tracks registered models with capabilities
- Model Router: Routes requests to appropriate models
- Usage & Cost Tracking
- Streaming Support
- Structured Output
- Tool Calling
"""

from .provider_adapter import ProviderAdapter, GatewayProviderType, GatewayProviderCapabilities
from .provider_normalization import (
    Pricing,
    ProviderNotAvailableError,
    ProviderRegistration,
    ProviderRegistryCore,
    UnknownProviderError,
    UnpricedModelError,
    estimate_cost,
    normalize_provider_id,
)
from .model_registry import GatewayModelRegistry, GatewayRegisteredModel
from .model_router import ModelRouter, RoutingRule, RouteResult

__all__ = [
    "ProviderAdapter",
    "GatewayProviderType",
    "GatewayProviderCapabilities",
    "GatewayModelRegistry",
    "GatewayRegisteredModel",
    "ModelRouter",
    "RoutingRule",
    "RouteResult",
    "Pricing",
    "ProviderNotAvailableError",
    "ProviderRegistration",
    "ProviderRegistryCore",
    "UnknownProviderError",
    "UnpricedModelError",
    "estimate_cost",
    "normalize_provider_id",
]
