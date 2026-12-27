"""Local provider-class registry, resolved through the normalization core.

Provider-id canonicalization lives in exactly one place —
:mod:`src.model_gateway.provider_normalization`. This module only maps
canonical ids to the local adapter classes. Unknown ids fail closed
(:class:`UnknownProviderError`); they are never silently downgraded to
the mock provider.
"""

from __future__ import annotations

from typing import Dict

from src.model_gateway.provider_normalization import (
    PROVIDER_ID_ALIASES,
    UnknownProviderError,
    normalize_provider_id,
)

from .mock import MockRiskAssessmentProvider
from .openai import OpenAIStubProvider
from .self_host import SelfHostProvider

_PROVIDER_CLASSES: Dict[str, type] = {
    "mock": MockRiskAssessmentProvider,
    "openai": OpenAIStubProvider,
    "self_host": SelfHostProvider,
}

_PROVIDER_INSTANCES: Dict[str, object] = {}

# Provider-check 20261227: snapshots — tampering with the module
# tables must not swap in a fake provider class/instance or alias.
_EXPECTED_CLASSES: Dict[str, type] = dict(_PROVIDER_CLASSES)
_ALIAS_SNAPSHOT: Dict[str, str] = dict(PROVIDER_ID_ALIASES)


def get_provider(key: str = "mock") -> object:
    """Get a provider instance by key (aliases canonicalized by the core).

    Raises :class:`UnknownProviderError` for unknown ids and for known
    providers with no local adapter class.
    """
    canonical = normalize_provider_id(key)
    cls = _EXPECTED_CLASSES.get(canonical)
    if cls is None:
        raise UnknownProviderError(
            f"provider '{canonical}' has no local adapter; "
            f"supported: {', '.join(sorted(_EXPECTED_CLASSES))}"
        )
    if type(_PROVIDER_INSTANCES) is not dict:
        globals()["_PROVIDER_INSTANCES"] = {}
    instance = _PROVIDER_INSTANCES.get(canonical)
    if type(instance) is not cls:
        instance = cls()
        _PROVIDER_INSTANCES[canonical] = instance
    return instance


def registry() -> Dict[str, type]:
    """Return the alias-to-class mapping for locally available providers."""
    mapping = dict(_EXPECTED_CLASSES)
    for alias, canonical in _ALIAS_SNAPSHOT.items():
        if canonical in _EXPECTED_CLASSES:
            mapping[alias] = _EXPECTED_CLASSES[canonical]
    return mapping


__all__ = ["get_provider", "registry"]
