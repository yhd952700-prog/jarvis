"""Provider error types (single authority).

Previously imported as bare ``error_types`` from several modules, but no
such module existed in the tree, so the gateway failed to start with
ModuleNotFoundError (found 2026-12-23 resident-gateway observation run).
"""
from __future__ import annotations

from typing import Optional


class ProviderError(RuntimeError):
    """A model/embedding provider fault; never fabricate a result."""

    def __init__(
        self,
        message: str,
        *,
        provider: Optional[str] = None,
        error_code: Optional[str] = None,
        severity: Optional[str] = None,
        detail: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.provider = provider
        self.error_code = error_code
        self.severity = severity
        self.detail = detail


class ProviderEmptyResponseError(ProviderError):
    """Provider returned no usable text; explicit failure, not success."""

    def __init__(self, label: str, *, detail: Optional[str] = None) -> None:
        super().__init__(
            f"provider {label!r} returned an empty response",
            provider=label,
            error_code="EMPTY_RESPONSE",
            severity="high",
            detail=detail,
        )
        self.label = label
