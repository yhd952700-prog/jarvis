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
Wired as the inbound dedupe registry in src/ai/channels.py
deliver_inbound (default ON since 2026-12-19 core fusion, explicit
0/false/no/off rolls back; fail-open to pre-wire delivery on port
error; whitelist authorization there remains the sole authority).
Dedupe is a bounded LRU claim table (claim/complete/release, only
completed entries evict); durable inbox dedupe in channels.py is
the restart second line. No new channel, no network, no second
scheduler; channels themselves stay closed until Hughes opens them.
"""

from __future__ import annotations

import os
import time
import uuid
from collections import OrderedDict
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
    """Default ON (2026-12-19 core fusion); explicit 0/false/no/off
    is the rollback to pre-wire behaviour."""
    return (os.environ.get(ENABLED_ENV) or "").strip().lower() not in {
        "0",
        "false",
        "no",
        "off",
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
    # Identity口径 (2026-12-19 fusion2): sender is the actual user,
    # conversation is the chat/group; employee/space come from the
    # route binding and never from the conversation id.
    conversation_id: str = ""
    space_id: str = ""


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
    """Routing-key -> (employee_id, session_id) map with dedupe.

    Dedupe is a bounded LRU claim table (2026-12-19 core fusion,
    replacing the caller's whole-table reset): normalize_inbound
    *claims* an external message id, complete_inbound marks the
    handling finished, release_inbound rolls a failed claim back so
    a channel retry can still deliver. Eviction only removes the
    oldest *completed* entries -- a claimed (in-flight) entry is
    never evicted, so concurrent redelivery cannot slip past, and
    the table never forgets recent ids all at once. Routes are
    bounded by the same cap. ``max_seen`` <= 0 means unbounded
    (tests only; production keeps the default cap).
    """

    max_seen: int = 10000
    _routes: OrderedDict = field(default_factory=OrderedDict)
    # dedupe key -> [NormalizedInbound, completed, completed_at, ttl]
    _seen: OrderedDict = field(default_factory=OrderedDict)
    _delivery: dict[str, str] = field(default_factory=dict)

    def _evict_completed(self) -> None:
        if self.max_seen <= 0:
            return
        while len(self._seen) > self.max_seen:
            for key, entry in self._seen.items():
                if entry[1]:
                    del self._seen[key]
                    break
            else:
                # Everything is claimed/in-flight: exceed the cap
                # rather than reopen a duplicate window. Claimed
                # count is bounded by delivery concurrency.
                return

    def complete_inbound(
        self, channel_id: str, channel_account_id: str,
        external_message_id: str,
    ) -> bool:
        """Mark a claimed id handled; only completed ids evict."""
        _require_enabled()
        entry = self._seen.get(
            (channel_id, channel_account_id, external_message_id))
        if entry is None:
            return False
        entry[1] = True
        entry[2] = time.time()
        self._evict_completed()
        return True

    def release_inbound(
        self, channel_id: str, channel_account_id: str,
        external_message_id: str,
    ) -> bool:
        """Roll back a *claimed* id after failed handling.

        A completed id is never released: redelivery of a handled
        message stays a duplicate.
        """
        _require_enabled()
        key = (channel_id, channel_account_id, external_message_id)
        entry = self._seen.get(key)
        if entry is None or entry[1]:
            return False
        del self._seen[key]
        return True

    def bind_route(
        self,
        *,
        channel_id: str,
        channel_account_id: str,
        external_sender_key: str,
        employee_id: str,
        session_id: str,
        conversation_id: str = "",
        space_id: str = "",
    ) -> None:
        _require_enabled()
        # Route key includes conversation + sender: members of one
        # group never share a route, and one sender in two groups
        # never inherits the other group's identity.
        key = (
            _require_text(channel_id, "channel_id"),
            _require_text(channel_account_id, "channel_account_id"),
            str(conversation_id or "").strip(),
            _require_text(external_sender_key, "external_sender_key"),
        )
        employee_id = _require_text(employee_id, "employee_id")
        space_id = str(space_id or "").strip()
        existing = self._routes.get(key)
        if existing is not None and (
            existing[0] != employee_id or existing[3] != space_id
        ):
            # Rebinding a live route to another employee/Space would
            # silently cross identities; refuse (fail-closed).
            raise ValueError(
                "route identity mismatch: already bound to "
                f"employee={existing[0]!r} space={existing[3]!r}")
        self._routes[key] = (
            employee_id,
            _require_text(session_id, "session_id"),
            key[2],
            space_id,
        )
        self._routes.move_to_end(key)
        if self.max_seen > 0:
            while len(self._routes) > self.max_seen:
                self._routes.popitem(last=False)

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
        conversation_id: str = "",
        ttl_seconds: float | None = None,
        now: float | None = None,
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
        conversation_id = str(conversation_id or "").strip()
        dedupe_key = (channel_id, channel_account_id, external_message_id)
        seen_entry = self._seen.get(dedupe_key)
        if (
            seen_entry is not None and seen_entry[1]
            and seen_entry[3] is not None
            and (now if now is not None else time.time()) - seen_entry[2]
            > seen_entry[3]
        ):
            # Windowed (no-id fingerprint) entry expired: a legit
            # repeat after the window is a new message, not a dup.
            del self._seen[dedupe_key]
            seen_entry = None
        if seen_entry is not None:
            # A redelivery refreshes recency: ids the channel keeps
            # retrying stay in the dedupe window longest.
            self._seen.move_to_end(dedupe_key)
            original = seen_entry[0]
            return NormalizedInbound(
                employee_id=original.employee_id,
                session_id=original.session_id,
                request_id=original.request_id,
                channel_id=original.channel_id,
                external_message_id=original.external_message_id,
                text=original.text,
                attachment_refs=original.attachment_refs,
                duplicate=True,
                conversation_id=original.conversation_id,
                space_id=original.space_id,
            )
        route_key = (
            channel_id, channel_account_id, conversation_id,
            external_sender_key)
        route = self._routes.get(route_key)
        if route is not None:
            self._routes.move_to_end(route_key)
        if route is None:
            raise UnboundRouteError(
                "external sender is not bound to an employee session; "
                "register for audit only, do not execute"
            )
        employee_id, session_id = route[0], route[1]
        normalized = NormalizedInbound(
            employee_id=employee_id,
            session_id=session_id,
            request_id=f"req-{uuid.uuid4().hex}",
            channel_id=channel_id,
            external_message_id=external_message_id,
            text=text.strip(),
            attachment_refs=tuple(attachment_refs),
            conversation_id=conversation_id,
            space_id=route[3],
        )
        self._seen[dedupe_key] = [normalized, False, 0.0, ttl_seconds]
        self._evict_completed()
        return normalized

    def seed_completed(
        self, channel_id: str, channel_account_id: str,
        external_message_id: str, *, employee_id: str, session_id: str,
        conversation_id: str = "", space_id: str = "",
        completed_at: float = 0.0, ttl_seconds: float | None = None,
    ) -> None:
        """Warmup: restore a persisted dedupe key as completed.

        Upstream persistent-dedupe warmup semantics: after restart
        the memory table starts from the durable window instead of
        empty, so redelivery short-circuits before execution.
        """
        _require_enabled()
        key = (channel_id, channel_account_id, external_message_id)
        if key in self._seen:
            return
        self._seen[key] = [
            NormalizedInbound(
                employee_id=employee_id, session_id=session_id,
                request_id="req-warmup", channel_id=channel_id,
                external_message_id=external_message_id, text="",
                conversation_id=conversation_id, space_id=space_id),
            True, completed_at or time.time(), ttl_seconds]
        self._evict_completed()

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
        if self.max_seen > 0:
            while len(self._delivery) > self.max_seen:
                self._delivery.pop(next(iter(self._delivery)))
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
