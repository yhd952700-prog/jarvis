"""Provider normalization / resolver core — the single authority for
provider-id canonicalization and Space-scoped provider resolution.

Upstream core
-------------
The scoped-registry engine (global map + per-scope maps, lock,
re-registration, snapshot/restore, generation fingerprints) is adapted
from Hermes Agent ``agent/provider_registry.py`` at commit
``f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785`` (MIT, Copyright (c) 2025
Nous Research; license text in ``src/integrations/hermes/LICENSE.txt``,
registration in ``src/integrations/hermes/THIRD_PARTY_NOTICES.md``).
OpenClaw's provider normalization (``66c4daa``, MIT) was the other
candidate; it is TypeScript, so adopting it would mean a cross-language
rewrite rather than a port of a mature core.

JARVIS layer on top of the upstream core
---------------------------------------
* ``scope`` is a JARVIS Space id. A registration made in one Space is
  invisible and unusable from any other Space (fail-closed); only an
  explicitly global registration (``space_id=None``) is visible
  everywhere, and a Space registration shadows it inside that Space.
  The no-Space view sees global registrations only.
* Provider ids are canonicalized through one alias table. Unknown ids
  raise :class:`UnknownProviderError` — they never silently become
  ``mock`` (the old ``src/providers/registry.py`` behaviour, removed).
* Registrations carry an opaque ``credential_ref`` only, never key
  material. The ref is redacted from ``repr`` and from
  :meth:`ProviderRegistration.public_dict`; error messages never
  include it. Resolving a provider grants no approval: sensitive
  actions keep their existing always-ask gate elsewhere.
* Pricing is explicit: ``pricing=None`` means *unpriced* and
  :func:`estimate_cost` raises :class:`UnpricedModelError` instead of
  costing the request as 0. An explicitly configured 0 price is a
  different, legitimate state.
"""

from __future__ import annotations

import logging
import math
import re
import threading
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.common import provider_value as _pv
from src.common.input_guard import (
    normalize_optional_space_id as _normalize_scope,
)

logger = logging.getLogger(__name__)

__all__ = [
    "CANONICAL_PROVIDER_IDS",
    "PROVIDER_ID_ALIASES",
    "Pricing",
    "ProviderNotAvailableError",
    "ProviderRegistration",
    "ProviderRegistryCore",
    "UnknownProviderError",
    "UnpricedModelError",
    "estimate_cost",
    "normalize_provider_id",
]


class UnknownProviderError(ValueError):
    """A provider id that does not canonicalize to a known provider."""


class ProviderNotAvailableError(LookupError):
    """A known provider with no registration usable from this Space."""


class UnpricedModelError(ValueError):
    """Cost was requested for a model/provider with no pricing configured."""


#: Canonical provider ids. This is the one table; preset/adapter tables
#: elsewhere (vendor presets, Model Hub adapter defaults) describe
#: endpoints/protocols for these ids, they do not re-define identity.
CANONICAL_PROVIDER_IDS = frozenset(
    {
        "anthropic",
        "custom_endpoint",
        "deepseek",
        "google",
        "lm_studio",
        "local_weights",
        "mock",
        "moonshot",
        "nvidia",
        "ollama",
        "openai",
        "openai_compatible",
        "openrouter",
        "self_host",
        "vllm",
    }
)

#: Alias (already separator-folded) -> canonical id.
PROVIDER_ID_ALIASES: Dict[str, str] = {
    "claude": "anthropic",
    "custom": "custom_endpoint",
    "deep_seek": "deepseek",
    "gemini": "google",
    "google_gemini": "google",
    "kimi": "moonshot",
    "lmstudio": "lm_studio",
    "moonshot_ai": "moonshot",
    "nemotron": "nvidia",
    "open_ai": "openai",
    "openaicompatible": "openai_compatible",
    "open_router": "openrouter",
    "selfhost": "self_host",
}

_SEPARATORS = re.compile(r"[\s\-.]+")


def _fold(raw: str) -> str:
    return _SEPARATORS.sub("_", raw.strip().lower()).strip("_")


def normalize_provider_id(raw: Any) -> str:
    """Canonicalize a provider id, or raise :class:`UnknownProviderError`.

    Folding: surrounding whitespace, case, and ``-``/space/``.``
    separators are insignificant (``Self-Host`` -> ``self_host``);
    known aliases resolve to their canonical id (``gemini`` ->
    ``google``). Anything else fails closed.
    """
    if not isinstance(raw, str) or not raw.strip():
        raise UnknownProviderError(f"unknown provider id: {raw!r}")
    folded = _fold(raw)
    canonical = PROVIDER_ID_ALIASES.get(folded, folded)
    if canonical not in CANONICAL_PROVIDER_IDS:
        raise UnknownProviderError(
            f"unknown provider id: {raw!r}; "
            f"supported: {', '.join(sorted(CANONICAL_PROVIDER_IDS))}"
        )
    return canonical


@dataclass(frozen=True)
class Pricing:
    """Explicit per-1k-token pricing. ``None`` pricing means unpriced."""

    input_per_1k: float
    output_per_1k: float

    def __post_init__(self) -> None:
        for name, value in (
            ("input_per_1k", self.input_per_1k),
            ("output_per_1k", self.output_per_1k),
        ):
            if (
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not math.isfinite(value)
                or value < 0
            ):
                raise ValueError(f"pricing {name} must be a finite number >= 0")


def estimate_cost(
    pricing: Optional[Pricing], *, input_tokens: int, output_tokens: int
) -> float:
    """Cost of a request; unpriced raises instead of returning 0."""
    if not isinstance(pricing, Pricing):
        raise UnpricedModelError(
            "no pricing configured; refusing to cost an unpriced model as 0"
        )
    return (
        _pv.token_count_or_raise(input_tokens, "input_tokens")
        / 1000.0 * pricing.input_per_1k
        + _pv.token_count_or_raise(output_tokens, "output_tokens")
        / 1000.0 * pricing.output_per_1k
    )


@dataclass
class ProviderRegistration:
    """One provider made available globally or inside one Space.

    ``credential_ref`` is an opaque vault reference, never key material;
    it is redacted from ``repr`` and public views.
    """

    provider_id: str
    space_id: Optional[str] = None
    credential_ref: Optional[str] = field(default=None, repr=False)
    pricing: Optional[Pricing] = None
    model: Optional[str] = None
    base_url: Optional[str] = None

    def __post_init__(self) -> None:
        self.provider_id = normalize_provider_id(self.provider_id)
        self.space_id = _normalize_scope(self.space_id)
        # provider-check: garbage fields drop to None (unpriced /
        # no credential / no endpoint), never ride into public views.
        self.credential_ref = _pv.credential_ref_or_none(self.credential_ref)
        self.model = _pv.model_or_none(self.model)
        self.base_url = _pv.base_url_or_none(self.base_url)
        if not isinstance(self.pricing, Pricing):
            self.pricing = None

    @property
    def name(self) -> str:
        """Registry key (Hermes core keys providers by ``.name``)."""
        return self.provider_id

    @property
    def has_credential(self) -> bool:
        return bool(self.credential_ref)

    def public_dict(self) -> Dict[str, Any]:
        """Frontend-safe view: no credential ref, unpriced stays ``None``."""
        return {
            "provider_id": self.provider_id,
            "space_id": self.space_id,
            "has_credential": self.has_credential,
            "model": self.model,
            "base_url": self.base_url,
            "pricing": (
                None
                if self.pricing is None
                else {
                    "input_per_1k": self.pricing.input_per_1k,
                    "output_per_1k": self.pricing.output_per_1k,
                }
            ),
        }


class ProviderRegistryCore:
    """Global + per-Space provider registry.

    Adapted from Hermes ``ProviderRegistry`` (see module docstring):
    same lock/snapshot/restore/generation mechanics, with scope bound
    to JARVIS Space semantics — a Space registration never leaks into
    another Space or into the no-Space view.
    """

    def __init__(self) -> None:
        self._providers: Dict[str, ProviderRegistration] = {}
        self._scoped_providers: Dict[str, Dict[str, ProviderRegistration]] = {}
        self._generation = 0
        self._scoped_generations: Dict[str, int] = {}
        self._lock = threading.Lock()

    # -- Hermes core mechanics -------------------------------------------
    def _target(
        self, scope: Optional[str], *, create: bool
    ) -> Dict[str, ProviderRegistration]:
        scope = _normalize_scope(scope)
        if scope is None:
            return self._providers
        if create:
            return self._scoped_providers.setdefault(scope, {})
        return self._scoped_providers.get(scope, {})

    def _bump(self, scope: Optional[str]) -> None:
        scope = _normalize_scope(scope)
        if scope is None:
            self._generation += 1
        else:
            self._scoped_generations[scope] = (
                self._scoped_generations.get(scope, 0) + 1
            )

    def register(self, registration: ProviderRegistration) -> None:
        """Register (or replace) a provider in its own Space/global slot."""
        if not isinstance(registration, ProviderRegistration):
            raise TypeError(
                "register() expects a ProviderRegistration instance, "
                f"got {type(registration).__name__}"
            )
        key = registration.provider_id  # already canonical
        scope = registration.space_id
        with self._lock:
            target = self._target(scope, create=True)
            existing = target.get(key)
            target[key] = registration
            self._bump(scope)
        logger.debug(
            "provider '%s' %sregistered (space=%s)",
            key,
            "re-" if existing is not None else "",
            scope or "<global>",
        )

    def get(
        self, provider_id: Any, *, space_id: Optional[str] = None
    ) -> Optional[ProviderRegistration]:
        """Registration usable from ``space_id`` (Space slot, else global)."""
        try:
            key = normalize_provider_id(provider_id)
        except UnknownProviderError:
            return None
        scope = _normalize_scope(space_id)
        with self._lock:
            if scope is not None:
                scoped = self._scoped_providers.get(scope, {}).get(key)
                if scoped is not None:
                    return scoped
            return self._providers.get(key)

    def resolve(
        self, provider_id: Any, *, space_id: Optional[str] = None
    ) -> ProviderRegistration:
        """Like :meth:`get` but fail-closed with a typed error."""
        key = normalize_provider_id(provider_id)  # unknown id raises
        registration = self.get(key, space_id=space_id)
        if registration is None:
            raise ProviderNotAvailableError(
                f"provider '{key}' is not available in this space"
            )
        return registration

    def list_providers(
        self, *, space_id: Optional[str] = None
    ) -> List[ProviderRegistration]:
        """All registrations usable from ``space_id``, sorted by id."""
        scope = _normalize_scope(space_id)
        with self._lock:
            merged = dict(self._providers)
            if scope is not None:
                merged.update(self._scoped_providers.get(scope, {}))
        return [merged[key] for key in sorted(merged)]

    def registry_generation(
        self, *, space_id: Optional[str] = None
    ) -> tuple:
        """Cache fingerprint ``(global_generation, scoped_generation)``."""
        scope = _normalize_scope(space_id)
        with self._lock:
            return self._generation, self._scoped_generations.get(scope, 0)

    def snapshot_registration(
        self, provider_id: Any, *, space_id: Optional[str] = None
    ) -> Optional[ProviderRegistration]:
        """Exact-slot lookup (no global fallback), for ownership checks."""
        key = normalize_provider_id(provider_id)
        with self._lock:
            return self._target(space_id, create=False).get(key)

    def restore_registration(
        self,
        provider_id: Any,
        current: ProviderRegistration,
        previous: Optional[ProviderRegistration],
        *,
        space_id: Optional[str] = None,
    ) -> bool:
        """Restore *previous* only when *current* is still installed."""
        key = normalize_provider_id(provider_id)
        scope = _normalize_scope(space_id)
        # provider-check: a registration from another provider/Space
        # must never be restored into this slot (cross-Space leak).
        if previous is not None and (
            not isinstance(previous, ProviderRegistration)
            or previous.provider_id != key
            or previous.space_id != scope
        ):
            return False
        with self._lock:
            target = self._target(scope, create=True)
            if target.get(key) is not current:
                return False
            if previous is None:
                target.pop(key, None)
            else:
                target[key] = previous
            self._bump(scope)
            if scope is not None and not target:
                self._scoped_providers.pop(scope, None)
        return True

    def reset_for_tests(self) -> None:
        """Clear every registration. **Test-only.**"""
        with self._lock:
            self._providers.clear()
            self._scoped_providers.clear()
            self._scoped_generations.clear()
            self._generation += 1
