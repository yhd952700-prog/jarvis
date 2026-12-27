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

_SEPARATORS = re.compile(r"[\s\-.]+" )

# Provider-check 20261227: private snapshots — tampering with the
# public tables must not remap identity (mock -> openai) or widen
# the canonical set.
_CANONICAL_SNAPSHOT = frozenset(CANONICAL_PROVIDER_IDS)
_ALIAS_SNAPSHOT = dict(PROVIDER_ID_ALIASES)


def _fold(raw: str) -> str:
    return _SEPARATORS.sub("_", raw.strip().lower()).strip("_")


def normalize_provider_id(raw: Any) -> str:
    """Canonicalize a provider id, or raise :class:`UnknownProviderError`.

    Folding: surrounding whitespace, case, and ``-``/space/``.``
    separators are insignificant (``Self-Host`` -> ``self_host``);
    known aliases resolve to their canonical id (``gemini`` ->
    ``google``). Anything else fails closed. The raw value is never
    echoed: a container/secret-shaped id must not ride into logs.
    """
    supported = ", ".join(sorted(_CANONICAL_SNAPSHOT))
    if not isinstance(raw, str) or not raw.strip() or len(raw) > 128:
        raise UnknownProviderError(
            f"unknown provider id; supported: {supported}")
    folded = _fold(raw)
    canonical = _ALIAS_SNAPSHOT.get(folded, folded)
    if canonical not in _CANONICAL_SNAPSHOT:
        raise UnknownProviderError(
            f"unknown provider id; supported: {supported}")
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


def _judged_pricing(pricing: Any) -> Optional[tuple]:
    """Exact Pricing with finite non-negative fields, else None.

    A tampered/subclass pricing (NaN, negative) reads unpriced,
    never a NaN or negative cost.
    """
    if type(pricing) is not Pricing:
        return None
    input_price = _pv.price_or_none(pricing.input_per_1k)
    output_price = _pv.price_or_none(pricing.output_per_1k)
    if input_price is None or output_price is None:
        return None
    return input_price, output_price


def estimate_cost(
    pricing: Optional[Pricing], *, input_tokens: int, output_tokens: int
) -> float:
    """Cost of a request; unpriced raises instead of returning 0."""
    judged = _judged_pricing(pricing)
    if judged is None:
        raise UnpricedModelError(
            "no pricing configured; refusing to cost an unpriced model as 0"
        )
    return (
        _pv.token_count_or_raise(input_tokens, "input_tokens")
        / 1000.0 * judged[0]
        + _pv.token_count_or_raise(output_tokens, "output_tokens")
        / 1000.0 * judged[1]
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
        if _judged_pricing(self.pricing) is None:
            self.pricing = None

    @property
    def name(self) -> str:
        """Registry key (Hermes core keys providers by ``.name``).

        Judged on every read: a tampered provider_id never rides
        as a container/secret repr.
        """
        try:
            return normalize_provider_id(self.provider_id)
        except UnknownProviderError:
            return "unknown"

    @property
    def has_credential(self) -> bool:
        return _pv.credential_ref_or_none(self.credential_ref) is not None

    def public_dict(self) -> Dict[str, Any]:
        """Frontend-safe view: no credential ref, unpriced stays ``None``.

        Every field is re-judged on read, so post-construction
        tamper cannot ride into the frontend view.
        """
        judged = _judged_pricing(self.pricing)
        try:
            space_id = _normalize_scope(self.space_id)
        except Exception:
            space_id = None
        return {
            "provider_id": self.name,
            "space_id": space_id,
            "has_credential": self.has_credential,
            "model": _pv.model_or_none(self.model),
            "base_url": _pv.base_url_or_none(self.base_url),
            "pricing": (
                None
                if judged is None
                else {
                    "input_per_1k": judged[0],
                    "output_per_1k": judged[1],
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
            if type(self._providers) is not dict:
                self._providers = {}
            return self._providers
        if type(self._scoped_providers) is not dict:
            self._scoped_providers = {}
        if create:
            table = self._scoped_providers.get(scope)
            if type(table) is not dict:
                table = {}
                self._scoped_providers[scope] = table
            return table
        table = self._scoped_providers.get(scope, {})
        return table if type(table) is dict else {}

    @staticmethod
    def _valid(obj: Any, key: str,
               scope: Optional[str]) -> Optional[ProviderRegistration]:
        """Exact registration whose judged identity matches its slot.

        Tampered rows (garbage object, other provider/Space) read
        as absent, never as a usable registration.
        """
        if type(obj) is not ProviderRegistration:
            return None
        try:
            if normalize_provider_id(obj.provider_id) != key:
                return None
            if _normalize_scope(obj.space_id) != scope:
                return None
        except Exception:
            return None
        return obj

    def _bump(self, scope: Optional[str]) -> None:
        scope = _normalize_scope(scope)
        if scope is None:
            self._generation = _pv.generation_or_zero(self._generation) + 1
        else:
            if type(self._scoped_generations) is not dict:
                self._scoped_generations = {}
            self._scoped_generations[scope] = (
                _pv.generation_or_zero(
                    self._scoped_generations.get(scope, 0)) + 1
            )

    def register(self, registration: ProviderRegistration) -> None:
        """Register (or replace) a provider in its own Space/global slot."""
        if type(registration) is not ProviderRegistration:
            raise TypeError(
                "register() expects a ProviderRegistration instance")
        # Re-judge identity: a tampered registration must not land
        # under a garbage/other slot key.
        key = normalize_provider_id(registration.provider_id)
        scope = _normalize_scope(registration.space_id)
        registration.provider_id = key
        registration.space_id = scope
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
                scoped = self._valid(
                    self._target(scope, create=False).get(key), key, scope)
                if scoped is not None:
                    return scoped
            return self._valid(
                self._target(None, create=False).get(key), key, None)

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
            merged: Dict[str, ProviderRegistration] = {}
            for key, obj in list(
                    self._target(None, create=False).items()):
                valid = self._valid(obj, key, None) \
                    if isinstance(key, str) else None
                if valid is not None:
                    merged[key] = valid
            if scope is not None:
                for key, obj in list(
                        self._target(scope, create=False).items()):
                    valid = self._valid(obj, key, scope) \
                        if isinstance(key, str) else None
                    if valid is not None:
                        merged[key] = valid
        return [merged[key] for key in sorted(merged)]

    def registry_generation(
        self, *, space_id: Optional[str] = None
    ) -> tuple:
        """Cache fingerprint ``(global_generation, scoped_generation)``."""
        scope = _normalize_scope(space_id)
        with self._lock:
            scoped = 0
            if scope is not None and type(self._scoped_generations) is dict:
                scoped = _pv.generation_or_zero(
                    self._scoped_generations.get(scope, 0))
            return _pv.generation_or_zero(self._generation), scoped

    def snapshot_registration(
        self, provider_id: Any, *, space_id: Optional[str] = None
    ) -> Optional[ProviderRegistration]:
        """Exact-slot lookup (no global fallback), for ownership checks."""
        key = normalize_provider_id(provider_id)
        scope = _normalize_scope(space_id)
        with self._lock:
            return self._valid(
                self._target(scope, create=False).get(key), key, scope)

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
        if previous is not None and self._valid(previous, key, scope) is None:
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
            self._providers = {}
            self._scoped_providers = {}
            self._scoped_generations = {}
            self._generation = _pv.generation_or_zero(self._generation) + 1
