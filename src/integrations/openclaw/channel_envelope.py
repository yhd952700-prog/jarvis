"""Unified channel envelope + session lock, design-ported for Jarvis.

Provenance
----------
Upstream project : OpenClaw (openclaw/openclaw)
Upstream basis   : multi-channel inbound/outbound abstraction and
                   session routing, as registered in the F-line
                   preparation docs; upstream source was NOT checked
                   out or copied (see THIRD_PARTY_NOTICES.md).
License          : MIT, Copyright (c) 2026 OpenClaw Foundation
                   (full text in THIRD_PARTY_NOTICES.md)

What was ported (design / contract, re-implemented for Jarvis; no
upstream code copied verbatim and no upstream code executed):
  * one normalized message shape across channels (contract module 1):
    inbound routing keys are channel_id + channel_account_id +
    external_message_id; the external sender identity is only a
    routing key -- it never auto-creates an employee and never widens
    authorization;
  * normalization locks employee_id + session_id + request_id
    (internal session_id keeps its single system-wide meaning; the
    routing-key -> session mapping is owned by this module);
  * a repeated external_message_id is idempotently dropped: it does
    not re-trigger the agent and does not re-request approval;
  * outbound delivery is reported per receipt -- submitted is not
    delivered, and no receipt means "unknown", never "delivered".

Jarvis adaptation: in-memory routing/dedupe/receipt bookkeeping only.
Wired only as the inbound dedupe registry in src/ai/channels.py
deliver_inbound (flag default OFF, fail-open to pre-wire delivery;
whitelist authorization there remains the sole authority). No new
channel, no network, no second scheduler.
Behind a feature flag, default OFF.
"""

from __future__ import annotations

import os
import uuid
from dataclasses import dataclass, field
from typing import Any, Mapping

ENABLED_ENV = "JARVIS_OPENCLAW_CHANNEL_ENABLED"

DELIVERY_SUBMITTED = "submitted"
DELIVERY_CONFIRMED = "confirmed"
DELIVERY_FAILED = "failed"
DELIVERY_UNKNOWN = "unknown"
_DELIVERY_STATES = {DELIVERY_SUBMITTED, DELIVERY_CONFIRMED, DELIVERY_FAILED}

_SECRET_MARKERS = ("secret", "api_key", "apikey", "token", "password", "credential")


class OpenClawChannelDisabled(RuntimeError):
    """Raised when the channel port is used while its flag is off."""


class UnboundRouteError(RuntimeError):
    """Inbound sender has no route binding; never auto-create/authorize."""


class LockMismatchError(RuntimeError):
    """Reply triple does not match the originating lock; drop + audit."""


def channel_enabled() -> bool:
    return (os.environ.get(ENABLED_ENV) or "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _require_enabled() -> None:
    if not channel_enabled():
        raise OpenClawChannelDisabled(
            f"OpenClaw channel port is disabled (set {ENABLED_ENV}=1 to enable)"
        )


def _require_text(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} is required")
    return value.strip()


@dataclass(frozen=True)
class NormalizedInbound:
    employee_id: str
    session_id: str
    request_id: str
    channel_id: str
    external_message_id: str
    text: str
    attachment_refs: tuple[str, ...] = ()
    duplicate: bool = False


@dataclass(frozen=True)
class OutboundEnvelope:
    employee_id: str
    session_id: str
    request_id: str
    channel_id: str
    text: str
    attachment_refs: tuple[str, ...] = ()


@dataclass
class ChannelRouter:
    """Routing-key -> (employee_id, session_id) map with dedupe."""

    _routes: dict[tuple[str, str, str], tuple[str, str]] = field(
        default_factory=dict
    )
    _seen: dict[tuple[str, str, str], NormalizedInbound] = field(
        default_factory=dict
    )
    _delivery: dict[str, str] = field(default_factory=dict)

    def bind_route(
        self,
        *,
        channel_id: str,
        channel_account_id: str,
        external_sender_key: str,
        employee_id: str,
        session_id: str,
    ) -> None:
        _require_enabled()
        key = (
            _require_text(channel_id, "channel_id"),
            _require_text(channel_account_id, "channel_account_id"),
            _require_text(external_sender_key, "external_sender_key"),
        )
        self._routes[key] = (
            _require_text(employee_id, "employee_id"),
            _require_text(session_id, "session_id"),
        )

    def normalize_inbound(
        self,
        *,
        channel_id: str,
        channel_account_id: str,
        external_message_id: str,
        external_sender_key: str,
        text: str,
        attachment_refs: tuple[str, ...] = (),
        metadata: Mapping[str, Any] | None = None,
    ) -> NormalizedInbound:
        _require_enabled()
        if metadata:
            for key in metadata:
                if any(marker in str(key).lower() for marker in _SECRET_MARKERS):
                    raise ValueError(
                        f"metadata key {key!r} looks like a secret; channel "
                        "envelopes never carry secret material"
                    )
        channel_id = _require_text(channel_id, "channel_id")
        channel_account_id = _require_text(channel_account_id, "channel_account_id")
        external_message_id = _require_text(
            external_message_id, "external_message_id"
        )
        external_sender_key = _require_text(
            external_sender_key, "external_sender_key"
        )
        if not isinstance(text, str) or (not text.strip() and not attachment_refs):
            raise ValueError("inbound message needs text or an attachment")
        dedupe_key = (channel_id, channel_account_id, external_message_id)
        original = self._seen.get(dedupe_key)
        if original is not None:
            return NormalizedInbound(
                employee_id=original.employee_id,
                session_id=original.session_id,
                request_id=original.request_id,
                channel_id=original.channel_id,
                external_message_id=original.external_message_id,
                text=original.text,
                attachment_refs=original.attachment_refs,
                duplicate=True,
            )
        route = self._routes.get(
            (channel_id, channel_account_id, external_sender_key)
        )
        if route is None:
            raise UnboundRouteError(
                "external sender is not bound to an employee session; "
                "register for audit only, do not execute"
            )
        employee_id, session_id = route
        normalized = NormalizedInbound(
            employee_id=employee_id,
            session_id=session_id,
            request_id=f"req-{uuid.uuid4().hex}",
            channel_id=channel_id,
            external_message_id=external_message_id,
            text=text.strip(),
            attachment_refs=tuple(attachment_refs),
        )
        self._seen[dedupe_key] = normalized
        return normalized

    def build_outbound(
        self,
        *,
        employee_id: str,
        session_id: str,
        request_id: str,
        channel_id: str,
        text: str,
        attachment_refs: tuple[str, ...] = (),
    ) -> OutboundEnvelope:
        _require_enabled()
        if not isinstance(text, str) or (not text.strip() and not attachment_refs):
            raise ValueError("outbound message needs text or an attachment")
        return OutboundEnvelope(
            employee_id=_require_text(employee_id, "employee_id"),
            session_id=_require_text(session_id, "session_id"),
            request_id=_require_text(request_id, "request_id"),
            channel_id=_require_text(channel_id, "channel_id"),
            text=text.strip(),
            attachment_refs=tuple(attachment_refs),
        )

    def record_delivery(self, request_id: str, status: str) -> str:
        """Record a delivery receipt; confirmed requires a prior submit."""
        _require_enabled()
        request_id = _require_text(request_id, "request_id")
        if status not in _DELIVERY_STATES:
            raise ValueError(f"unknown delivery status: {status!r}")
        current = self._delivery.get(request_id)
        if status == DELIVERY_CONFIRMED and current != DELIVERY_SUBMITTED:
            raise ValueError(
                "delivery cannot be confirmed before it is submitted"
            )
        if current in {DELIVERY_CONFIRMED, DELIVERY_FAILED}:
            raise ValueError(f"delivery for {request_id} is already final")
        self._delivery[request_id] = status
        return status

    def delivery_status(self, request_id: str) -> str:
        """No receipt means unknown -- never reported as delivered."""
        _require_enabled()
        return self._delivery.get(request_id, DELIVERY_UNKNOWN)


def check_reply_lock(
    expected: tuple[str, str, str], actual: tuple[str, str, str]
) -> None:
    """Async replies stay locked to employee + session + request.

    A late reply for another employee/session must be dropped and
    audited, never filed into the currently open chat.
    """
    _require_enabled()
    if tuple(expected) != tuple(actual):
        raise LockMismatchError(
            "reply lock mismatch: expected employee/session/request "
            f"{tuple(expected)!r}, got {tuple(actual)!r}"
        )
