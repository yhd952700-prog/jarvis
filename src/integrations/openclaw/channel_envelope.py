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

from src.common import router_value as _rtv
from src.common.env_parse import env_flag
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
    return env_flag(ENABLED_ENV)


def _require_enabled() -> None:
    if not channel_enabled():
        raise OpenClawChannelDisabled(
            f"OpenClaw channel port is disabled (set {ENABLED_ENV}=1 to enable)"
        )


def _require_text(value: Any, field_name: str) -> str:
    return _rtv.route_id(value, field_name)


def _dedupe_key(channel_id: Any, channel_account_id: Any,
                external_message_id: Any):
    """去重键读面判定：垃圾读 None（不崩），空白与写面同归一。"""
    parts = [_rtv.route_id_or_none(v) for v in
             (channel_id, channel_account_id, external_message_id)]
    return tuple(parts) if all(parts) else None


def _entry_ok(entry: Any) -> bool:
    return (isinstance(entry, list) and len(entry) == 4
            and isinstance(entry[0], NormalizedInbound)
            and isinstance(entry[1], bool)
            and isinstance(entry[2], (int, float))
            and not isinstance(entry[2], bool)
            and (entry[3] is None or (isinstance(entry[3], (int, float))
                                      and not isinstance(entry[3], bool))))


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

    def __post_init__(self) -> None:
        # router-check-b: 直构同判定，容器不 repr 成身份、
        # duplicate="false" 不读真、裸串附件是一个。
        for name in ("employee_id", "session_id", "request_id",
                     "channel_id", "external_message_id"):
            object.__setattr__(self, name,
                               _rtv.route_id(getattr(self, name), name))
        object.__setattr__(self, "text", _rtv.message_text(self.text))
        object.__setattr__(self, "attachment_refs",
                           _rtv.attachment_refs(self.attachment_refs))
        if not isinstance(self.duplicate, bool):
            raise ValueError("duplicate must be a boolean")
        object.__setattr__(self, "conversation_id",
                           _rtv.route_id_or_empty(self.conversation_id,
                                                  "conversation_id"))
        object.__setattr__(self, "space_id",
                           _rtv.route_id_or_empty(self.space_id, "space_id"))


@dataclass(frozen=True)
class OutboundEnvelope:
    employee_id: str
    session_id: str
    request_id: str
    channel_id: str
    text: str
    attachment_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("employee_id", "session_id", "request_id",
                     "channel_id"):
            object.__setattr__(self, name,
                               _rtv.route_id(getattr(self, name), name))
        object.__setattr__(self, "text", _rtv.message_text(self.text))
        object.__setattr__(self, "attachment_refs",
                           _rtv.attachment_refs(self.attachment_refs))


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

    def __post_init__(self) -> None:
        self.max_seen = _rtv.max_seen(self.max_seen)

    def _evict_completed(self) -> None:
        if self.max_seen <= 0:
            return
        while len(self._seen) > self.max_seen:
            for key, entry in self._seen.items():
                if _entry_ok(entry) and entry[1]:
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
        key = _dedupe_key(channel_id, channel_account_id,
                          external_message_id)
        entry = self._seen.get(key) if key else None
        if not _entry_ok(entry):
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
        key = _dedupe_key(channel_id, channel_account_id,
                          external_message_id)
        entry = self._seen.get(key) if key else None
        if not _entry_ok(entry) or entry[1]:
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
            _rtv.route_id_or_empty(conversation_id, "conversation_id"),
            _require_text(external_sender_key, "external_sender_key"),
        )
        employee_id = _require_text(employee_id, "employee_id")
        space_id = _rtv.route_id_or_empty(space_id, "space_id")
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
        if metadata is not None:
            if not isinstance(metadata, Mapping):
                raise ValueError("metadata must be a mapping")
            for key in metadata:
                if not isinstance(key, str):
                    raise ValueError("metadata keys must be text")
                if any(marker in key.lower() for marker in _SECRET_MARKERS):
                    raise ValueError(
                        "metadata key looks like a secret; channel "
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
        attachment_refs = _rtv.attachment_refs(attachment_refs)
        text = _rtv.message_text(text)
        if not text and not attachment_refs:
            raise ValueError("inbound message needs text or an attachment")
        conversation_id = _rtv.route_id_or_empty(
            conversation_id, "conversation_id")
        ttl_seconds = _rtv.ttl_or_none(ttl_seconds)
        now = _rtv.epoch_or_none(now)
        dedupe_key = (channel_id, channel_account_id, external_message_id)
        seen_entry = self._seen.get(dedupe_key)
        if seen_entry is not None and not _entry_ok(seen_entry):
            # 存量垃圾行 fail-closed 当重复，不重触发不崩。
            return NormalizedInbound(
                employee_id="unknown", session_id="unknown",
                request_id="req-corrupt", channel_id=channel_id,
                external_message_id=external_message_id, text="",
                duplicate=True, conversation_id=conversation_id)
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
        if not (isinstance(route, tuple) and len(route) == 4
                and all(isinstance(v, str) for v in route)):
            raise UnboundRouteError(
                "external sender is not bound to an employee session; "
                "register for audit only, do not execute")
        employee_id, session_id = route[0], route[1]
        normalized = NormalizedInbound(
            employee_id=employee_id,
            session_id=session_id,
            request_id=f"req-{uuid.uuid4().hex}",
            channel_id=channel_id,
            external_message_id=external_message_id,
            text=text,
            attachment_refs=attachment_refs,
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
        key = (_require_text(channel_id, "channel_id"),
               _require_text(channel_account_id, "channel_account_id"),
               _require_text(external_message_id, "external_message_id"))
        if key in self._seen:
            return
        completed = (_rtv.epoch(completed_at, "completed_at")
                     if completed_at else time.time())
        self._seen[key] = [
            NormalizedInbound(
                employee_id=employee_id, session_id=session_id,
                request_id="req-warmup", channel_id=key[0],
                external_message_id=key[2], text="",
                conversation_id=conversation_id, space_id=space_id),
            True, completed, _rtv.ttl_or_none(ttl_seconds)]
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
        attachment_refs = _rtv.attachment_refs(attachment_refs)
        text = _rtv.message_text(text)
        if not text and not attachment_refs:
            raise ValueError("outbound message needs text or an attachment")
        return OutboundEnvelope(
            employee_id=employee_id, session_id=session_id,
            request_id=request_id, channel_id=channel_id,
            text=text, attachment_refs=attachment_refs,
        )

    def record_delivery(self, request_id: str, status: str) -> str:
        """Record a delivery receipt; confirmed requires a prior submit."""
        _require_enabled()
        request_id = _require_text(request_id, "request_id")
        if not isinstance(status, str) or status not in _DELIVERY_STATES:
            raise ValueError("unknown delivery status")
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
        cleaned = _rtv.route_id_or_none(request_id)
        if cleaned is None:
            return DELIVERY_UNKNOWN
        status = self._delivery.get(cleaned, DELIVERY_UNKNOWN)
        return status if status in _DELIVERY_STATES else DELIVERY_UNKNOWN


def check_reply_lock(
    expected: tuple[str, str, str], actual: tuple[str, str, str]
) -> None:
    """Async replies stay locked to employee + session + request.

    A late reply for another employee/session must be dropped and
    audited, never filed into the currently open chat.
    """
    _require_enabled()

    def _triple(value: Any):
        if not isinstance(value, (list, tuple)) or len(value) != 3:
            return None
        parts = [_rtv.route_id_or_none(v) for v in value]
        return tuple(parts) if all(parts) else None

    if _triple(expected) is None or _triple(expected) != _triple(actual):
        raise LockMismatchError(
            "reply lock mismatch: employee/session/request do not match")
