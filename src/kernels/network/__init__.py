"""Network Kernel — Protocol Adapters + Communication Bus

The Network Kernel provides protocol adaptation and communication bus
for inter-kernel and inter-agent messaging.

依据 Definition Lock §112: Network Kernel 必须能够
- Route messages between kernels/agents
- Adapt protocols (see REALITY CHECK below for what actually ships)
- Maintain correlation IDs across protocol boundaries
- Support message serialization/deserialization
- Handle protocol-specific error mapping

REALITY CHECK — protocol surface (do not overstate):
  * Internal  — REAL in-process transport (registered, works).
  * HTTP      — REAL transport via httpx (registered, works).
  * WebSocket — registered, but ``send()`` is an HONEST refusal
                (marks the message FAILED and returns False; no WS client
                dependency ships).
  * A2A / MCP / GRPC — declared in :class:`ProtocolType` but have NO
                transport adapter registered in this kernel. Messages tagged
                with these protocols are downgraded to Internal and the
                downgrade is recorded in ``message.metadata`` (never silently
                dropped). The AI gateway layer provides local-delivery
                A2A/MCP adapters whose ``send()`` returns False rather than
                fabricate success; real wire transports are NOT implemented.
                Treat A2A/MCP/GRPC as PLANNED / not-implemented here.
"""
from __future__ import annotations
from src.kernels._base import Kernel, KernelLifecycle, is_servable

from dataclasses import dataclass, field
from datetime import datetime
from src._time import utc_now
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import json
import logging
import os
import threading
import uuid

from src.common.atomic_write import exclusive_file_lock
from src.kernels._crosscutting import (
    kernel_action,
    mark_action_denied,
    mark_action_failed,
)

logger = logging.getLogger("jarvis.kernel.network")


class ProtocolType(str, Enum):
    """Declared communication protocols.

    NOTE: membership here is a DECLARATION, not a claim that a transport
    adapter exists. Only INTERNAL, HTTP and WEBSOCKET are registered as
    working adapters in :meth:`NetworkBus._register_builtin_adapters`.
    A2A / MCP / GRPC have NO transport in this kernel -- they are declared
    for compatibility (the AI gateway and tests reference them) but are
    PLANNED / not-implemented as real transports.
    """
    A2A = "a2a"           # PLANNED / not implemented: no transport adapter
    MCP = "mcp"           # PLANNED / not implemented: no transport adapter
    GRPC = "grpc"         # PLANNED / not implemented: no transport adapter
    HTTP = "http"         # HTTP/REST — REAL transport (httpx)
    WEBSOCKET = "websocket"  # WebSocket — registered; send() is honest refusal
    INTERNAL = "internal"  # In-process — REAL transport


class MessageStatus(str, Enum):
    """Message delivery status."""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    ACKNOWLEDGED = "acknowledged"
    EXPIRED = "expired"


class MessagePriority(str, Enum):
    """Message priority."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Message:
    """Unified message structure across protocols."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    type: str = ""  # Message type/category
    content: Any = None
    source: str = ""
    destination: str = ""
    protocol: ProtocolType = ProtocolType.INTERNAL
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    causation_id: Optional[str] = None
    priority: MessagePriority = MessagePriority.NORMAL
    status: MessageStatus = MessageStatus.PENDING
    headers: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    retry_count: int = 0
    max_retries: int = 3

    def __post_init__(self):
        # router-check-d: shapes judged by router_value sole authority;
        # containers never ride as destination/headers, value-string
        # enums normalize instead of late .value crashes.
        from src.common import router_value as _rv

        self.id = _rv.route_id(self.id, "id")
        self.type = _rv.route_id_or_empty(self.type, "type")
        self.source = _rv.route_id_or_empty(self.source, "source")
        self.destination = _rv.route_id_or_empty(
            self.destination, "destination")
        self.protocol = _rv.enum_member(
            self.protocol, ProtocolType, "protocol")
        self.correlation_id = _rv.route_id(
            self.correlation_id, "correlation_id")
        self.causation_id = _rv.route_id_or_empty(
            self.causation_id, "causation_id") or None
        self.priority = _rv.enum_member(
            self.priority, MessagePriority, "priority")
        self.status = _rv.enum_member(self.status, MessageStatus, "status")
        self.headers = _rv.headers(self.headers)
        self.metadata = _rv.metadata(self.metadata)
        self.retry_count = _rv.retry_count(self.retry_count, "retry_count")
        self.max_retries = _rv.retry_count(self.max_retries, "max_retries")
        for _field in ("created_at", "sent_at", "delivered_at",
                       "expires_at"):
            _value = getattr(self, _field)
            if _value is not None and not isinstance(_value, datetime):
                raise ValueError(f"{_field} must be a datetime or None")
        if self.causation_id is None:
            self.causation_id = self.correlation_id
        # network-check-c: secret-shaped identities never become
        # source/destination/correlation (they would ride history,
        # stats and the wire projection).
        from src.common.network_value import judged_identity_or_empty

        for _name in ("id", "type", "source", "destination",
                      "correlation_id", "causation_id"):
            if judged_identity_or_empty(getattr(self, _name)) is None:
                raise ValueError(f"{_name} is not a valid identity")

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary (judged projection).

        network-check-c: fields read from the instance dict by
        network_value (tampered property/to_dict hooks never run),
        sensitive keys and secret-shaped values stripped,
        non-finite numbers read None.
        """
        from src.common.network_value import message_projection

        return message_projection(
            self, ProtocolType, MessagePriority, MessageStatus)[1]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        """Deserialize from dictionary (exact mapping only).

        network-check-c: evil dict hooks never run, payload fields
        are cleaned at ingress (sensitive keys / secret-shaped
        values stripped), timestamps are bounded ISO text.
        """
        if type(data) is not dict:
            raise ValueError("message data must be a mapping")
        from src.common.network_value import judged_payload

        cleaned = {}
        for _name in ("content", "headers", "metadata"):
            _ok, _value = judged_payload(dict.get(data, _name))
            if not _ok:
                raise ValueError(f"{_name} payload is not bounded")
            cleaned[_name] = _value
        msg = cls(
            id=dict.get(data, "id", str(uuid.uuid4())[:8]),
            type=dict.get(data, "type", ""),
            content=cleaned["content"],
            source=dict.get(data, "source", ""),
            destination=dict.get(data, "destination", ""),
            protocol=dict.get(data, "protocol", "internal"),
            correlation_id=dict.get(
                data, "correlation_id", str(uuid.uuid4())),
            causation_id=dict.get(data, "causation_id"),
            priority=dict.get(data, "priority", "normal"),
            status=dict.get(data, "status", "pending"),
            headers=cleaned["headers"] or {},
            metadata=cleaned["metadata"] or {},
            retry_count=dict.get(data, "retry_count", 0),
            max_retries=dict.get(data, "max_retries", 3),
        )
        for field_name in ["created_at", "sent_at", "delivered_at",
                           "expires_at"]:
            raw = dict.get(data, field_name)
            if raw is not None:
                if type(raw) is not str or len(raw) > 64:
                    raise ValueError(
                        f"{field_name} must be an ISO timestamp")
                try:
                    parsed = datetime.fromisoformat(raw)
                except ValueError:
                    raise ValueError(
                        f"{field_name} must be an ISO timestamp") from None
                # network-check-d: future created/sent/delivered
                # stamps are fabricated; expiry may lie ahead.
                from src.common.network_value import judged_timestamp

                if judged_timestamp(
                        parsed,
                        allow_future=field_name == "expires_at") is None:
                    raise ValueError(
                        f"{field_name} must be an ISO timestamp")
                setattr(msg, field_name, parsed)
        # network-check-f: expiry before creation is fabricated.
        if msg.expires_at is not None and msg.created_at is not None:
            from datetime import timezone as _tz

            def _aware(value):
                return value if value.tzinfo else value.replace(
                    tzinfo=_tz.utc)

            if _aware(msg.expires_at) < _aware(msg.created_at):
                raise ValueError(
                    "expires_at must not precede created_at")
        return msg


# Valid L0-L7 scopes (same hierarchy as resource/capability/security kernels).
_VALID_SCOPES = {f"L{i}" for i in range(8)}


def _is_valid_scope(scope: str) -> bool:
    """Return True iff ``scope`` is a valid L0-L7 scope label."""
    from src.common.router_value import scope_or_none

    return scope_or_none(scope) is not None


def _scope_rank(scope: str) -> int:
    """Numeric rank for the L0-L7 scope hierarchy (L0=0 … L7=7)."""
    return int(scope[1:])


@dataclass
class Route:
    """Message routing rule."""
    id: str
    pattern: str  # Destination pattern (supports wildcards)
    protocol: ProtocolType
    adapter: str  # Adapter name to use
    priority: int = 0  # Higher = more specific
    scope: str = "L1"  # Authorized scope ceiling for this route (L0-L7)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        from src.common import router_value as _rv

        self.id = _rv.route_id(self.id, "id")
        self.pattern = _rv.route_id(self.pattern, "pattern")
        self.protocol = _rv.enum_member(
            self.protocol, ProtocolType, "protocol")
        self.adapter = _rv.route_id(self.adapter, "adapter")
        self.priority = _rv.priority(self.priority)
        if _rv.scope_or_none(self.scope) is None:
            raise ValueError("Invalid route scope (must be L0-L7)")
        self.metadata = _rv.metadata(self.metadata)
        from src.common.network_value import judged_identity

        for _name in ("id", "pattern", "adapter"):
            if judged_identity(getattr(self, _name)) is None:
                raise ValueError(f"{_name} is not a valid identity")


@dataclass
class AdapterConfig:
    """Protocol adapter configuration."""
    name: str
    protocol: ProtocolType
    endpoint: str
    config: Dict[str, Any] = field(default_factory=dict)
    enabled: bool = True

    def __post_init__(self):
        from src.common import router_value as _rv

        self.name = _rv.route_id(self.name, "name")
        self.protocol = _rv.enum_member(
            self.protocol, ProtocolType, "protocol")
        # endpoint is a URL judged by judged_endpoint below;
        # route_id (identity judgement) refuses every URL (ci39).
        self.config = _rv.metadata(self.config, "config")
        self.enabled = _rv.outcome_flag(self.enabled, "enabled")
        from src.common.network_value import (
            judged_endpoint, judged_identity)

        if judged_identity(self.name) is None:
            raise ValueError("name is not a valid identity")
        # network-check-f: endpoint scheme must match the
        # protocol; javascript:/space-host/query/secret-path
        # endpoints never become a transport target.
        endpoint = judged_endpoint(self.endpoint, self.protocol.value)
        if endpoint is None:
            raise ValueError("endpoint is not valid for protocol")
        self.endpoint = endpoint


class ProtocolAdapter:
    """Base class for protocol adapters."""

    def __init__(self, config: AdapterConfig):
        self.config = config
        self.name = config.name
        self.protocol = config.protocol

    def send(self, message: Message) -> bool:
        """Send message via this protocol. Override in subclasses."""
        raise NotImplementedError

    def receive(self) -> Optional[Message]:
        """Receive message via this protocol. Override in subclasses."""
        raise NotImplementedError

    def is_available(self) -> bool:
        """Whether this adapter can actually send/receive in this build.

        Callers may check this up front to avoid attempting a send that is
        known to be unsupported. Defaults to True; adapters that are present
        but not functional (e.g. an unimplemented protocol) override this.
        """
        return True

    def serialize(self, message: Message) -> bytes:
        """Serialize message for transport (bounded, judged shape).

        network-check-c: the judged projection is built by
        network_value, never by a tampered subclass ``to_dict``;
        over-budget payloads (shared-reference DAGs, giant ints)
        and non-finite numbers refuse instead of expanding.
        """
        from src.common.network_value import MAX_PAYLOAD, message_projection

        if not isinstance(message, Message):
            raise ValueError("message must be a Message")
        ok, projected = message_projection(
            message, ProtocolType, MessagePriority, MessageStatus)
        if not ok:
            raise ValueError("message payload too large")
        raw = json.dumps(projected, allow_nan=False).encode("utf-8")
        if len(raw) > MAX_PAYLOAD:
            raise ValueError("message payload too large")
        return raw

    def deserialize(self, data: bytes) -> Message:
        """Deserialize message from transport (strict, bounded).

        network-check-c: exact bytes only (evil subclass length
        hooks never run), duplicate keys and NaN/Infinity
        constants rejected via atomic_value.strict_json_loads.
        """
        from src.common.atomic_value import strict_json_loads
        from src.common.network_value import MAX_PAYLOAD

        if type(data) not in (bytes, bytearray) \
                or len(data) > MAX_PAYLOAD:
            raise ValueError("payload must be bounded bytes")
        try:
            text = bytes(data).decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("payload must be UTF-8") from None
        ok, parsed = strict_json_loads(text)
        if not ok or type(parsed) is not dict:
            raise ValueError("payload must be a mapping")
        return Message.from_dict(parsed)


class InternalAdapter(ProtocolAdapter):
    """In-process message adapter (direct function calls)."""

    def __init__(self):
        super().__init__(AdapterConfig(
            name="internal",
            protocol=ProtocolType.INTERNAL,
            endpoint="inproc://",
        ))
        self._handlers: Dict[str, Callable[[Message], None]] = {}

    def register_handler(self, destination: str, handler: Callable[[Message], None]):
        """Register a message handler for a destination."""
        from src.common.network_value import clean_handlers
        from src.common.router_value import route_id_or_none

        dest = route_id_or_none(destination)
        if not dest or not callable(handler):
            raise ValueError("invalid handler registration")
        self._handlers = clean_handlers(self._handlers)
        self._handlers[dest] = handler

    def send(self, message: Message) -> bool:
        """Deliver message directly to handler."""
        from src.common.network_value import clean_handlers

        from src.common.network_value import _field, judged_identity

        if not isinstance(message, Message):
            return False
        destination = judged_identity(_field(message, "destination"))
        if destination is None:
            return False
        self._handlers = clean_handlers(
            object.__getattribute__(self, "__dict__").get("_handlers"))
        handler = self._handlers.get(destination)
        if handler:
            message.status = MessageStatus.DELIVERED
            message.delivered_at = utc_now()
            try:
                handler(message)
                return True
            except Exception:
                message.status = MessageStatus.FAILED
                return False
        return False

    def receive(self) -> Optional[Message]:
        """Not applicable for internal adapter."""
        return None


class HTTPAdapter(ProtocolAdapter):
    """HTTP/REST protocol adapter (real synchronous client).

    Performs a genuine synchronous HTTP POST to ``config.endpoint`` using the
    declared ``httpx`` dependency. A message is reported DELIVERED only when the
    server answers with a 2xx status. Any failure — connection error, timeout,
    non-2xx, or serialization error — marks the message FAILED, records the
    reason in ``message.metadata["error"]`` and returns False. There is no
    silent-success path: a False return always means the message was NOT
    delivered.

    This adapter is a client only; it never listens for inbound requests, so
    ``receive()`` always returns None by design.
    """

    def __init__(self, config: AdapterConfig):
        super().__init__(config)
        # Timeout is configurable via config.config["timeout"] (seconds).
        from src.common.http_value import http_timeout_or_raise

        try:
            self._timeout = http_timeout_or_raise(
                config.config.get("timeout", 5.0))
        except (ValueError, TypeError):
            self._timeout = 5.0
        # ``httpx`` is imported lazily and the client is built on first send.
        # A top-level ``import httpx`` made *the whole kernel* unimportable
        # when the dependency was missing, even for callers that only ever
        # use the internal adapter. Now the failure is deferred to the point
        # where an HTTP client is genuinely needed, and it is reported as a
        # FAILED message rather than an ImportError escaping ``route()``.
        self._client = None

    def _ensure_client(self):
        """Build (once) and return the underlying httpx client."""
        if self._client is None:
            try:
                __import__("httpx")  # noqa: PLC0415  (availability probe, lazy by design)
            except ImportError as exc:  # pragma: no cover - env dependent
                raise RuntimeError(
                    "HTTPAdapter requires the 'httpx' package (declared in "
                    "requirements.txt); install it or route over another adapter"
                ) from exc
            from src.common.http_client import httpx_client

            self._client = httpx_client(timeout=self._timeout)
        return self._client

    def send(self, message: Message) -> bool:
        """POST the message to ``config.endpoint``; return True only on 2xx."""
        if not isinstance(message, Message):
            return False
        if not isinstance(message.metadata, dict):
            message.metadata = {}
        # network-check-f: re-judge the endpoint at send time;
        # a post-construction tampered endpoint (javascript:,
        # userinfo, space host) never reaches the client.
        from src.common.network_value import _field, judged_endpoint

        _config = _field(self, "config")
        _endpoint = judged_endpoint(
            _field(_config, "endpoint"), ProtocolType.HTTP.value)
        if _endpoint is None:
            message.status = MessageStatus.FAILED
            message.metadata["error"] = "http adapter unavailable"
            return False
        try:
            payload = self.serialize(message)
        except Exception as exc:  # Serialization failure must not be silent.
            message.status = MessageStatus.FAILED
            message.metadata["error"] = f"serialization failed: {type(exc).__name__}"
            return False

        try:
            client = self._ensure_client()
        except RuntimeError:
            # Missing dependency: honest failure, never a silent success.
            message.status = MessageStatus.FAILED
            message.metadata["error"] = "http adapter unavailable"
            return False

        try:
            response = client.post(
                _endpoint,
                content=payload,
                headers={"Content-Type": "application/json"},
            )
        except Exception as exc:
            message.status = MessageStatus.FAILED
            message.metadata["error"] = f"request failed: {type(exc).__name__}"
            return False

        code = getattr(response, "status_code", None)
        if isinstance(code, int) and not isinstance(code, bool) \
                and 200 <= code < 300:
            message.status = MessageStatus.SENT
            message.sent_at = utc_now()
            message.status = MessageStatus.DELIVERED
            message.delivered_at = utc_now()
            return True

        message.status = MessageStatus.FAILED
        message.metadata["error"] = "server returned non-2xx"
        return False

    def receive(self) -> Optional[Message]:
        """Not supported — this adapter is an HTTP client, not a server.

        It never listens for inbound requests; callers should not expect to
        receive messages through this adapter.
        """
        return None

    def close(self) -> None:
        """Release the underlying httpx client and its connections.

        The reference is dropped before closing so a later ``send()``
        rebuilds a fresh client instead of posting on the closed one
        (which always raises ``RuntimeError: client has been closed``).
        ``NetworkBus.shutdown()`` closes adapters and ``initialize()``
        can return the bus to READY, so close must not brick the
        channel. Idempotent, mirroring the intel/provider clients.
        """
        client, self._client = self._client, None
        if client is not None:
            client.close()


class WebSocketAdapter(ProtocolAdapter):
    """WebSocket protocol adapter (send not implemented — honest refusal).

    The project deliberately ships without a WebSocket client dependency
    (``websockets`` is not declared, and adding third-party deps is guarded by
    a four-place sync requirement). Rather than fake a successful send, this
    adapter reports its unavailability truthfully: ``send()`` always marks the
    message FAILED with an actionable reason and returns False, and
    ``is_available()`` returns False so callers can detect the dead end up
    front instead of discovering it only after a send attempt.

    The adapter is intentionally still registered (see ``_register_builtin_adapters``)
    so that "WS unsupported" is observable at runtime rather than silently absent.
    """

    supports_send = False

    def __init__(self, config: AdapterConfig):
        super().__init__(config)
        self._connections: Dict[str, Any] = {}

    def is_available(self) -> bool:
        """WebSocket send is not implemented in this build."""
        return False

    def send(self, message: Message) -> bool:
        """Refuse to send: no WebSocket client dependency is available.

        Marks the message FAILED with an actionable reason and returns False,
        so callers never receive a false DELIVERED status.
        """
        if not isinstance(message, Message):
            return False
        if not isinstance(message.metadata, dict):
            message.metadata = {}
        message.status = MessageStatus.FAILED
        message.metadata["error"] = (
            "WebSocket send not implemented: missing WS client dependency"
        )
        return False

    def receive(self) -> Optional[Message]:
        """Not supported — no WebSocket client/server is available in this build."""
        return None


class NetworkBus(Kernel):
    """Unified network communication bus."""
    lifecycle: KernelLifecycle = KernelLifecycle.UNINITIALIZED

    def __init__(self, history_path: Optional[str] = None):
        """Create a bus.

        ``history_path`` optionally persists the message history as JSON Lines
        so it survives a restart. It defaults to ``None`` -- i.e. the previous
        in-memory-only behaviour -- so nothing changes for existing callers.
        """
        self._adapters: Dict[ProtocolType, ProtocolAdapter] = {}
        self._routes: List[Route] = []
        self._message_history: List[Message] = []
        self._max_history = 10000
        self._lock = threading.RLock()
        from src.common.network_value import judged_history_path
        self._history_path = judged_history_path(history_path)
        # Persistence failures are recorded, never swallowed silently: they
        # are surfaced through ``stats()["history_persist_errors"]``.
        self._history_errors: List[str] = []

        # Register built-in adapters
        self._register_builtin_adapters()
        if self._history_path:
            self._load_history()

    # ------------------------------------------------------------------
    # Optional history persistence (JSON Lines, opt-in)
    # ------------------------------------------------------------------

    def _normalize(self) -> None:
        from src.common import network_value as _nv
        self._routes = _nv.clean_routes(
            getattr(self, "_routes", None), Route, ProtocolType)
        self._adapters = _nv.clean_adapters(
            getattr(self, "_adapters", None), ProtocolType)
        self._message_history = _nv.clean_history(
            getattr(self, "_message_history", None),
            Message, ProtocolType, MessageStatus)
        self._max_history = _nv.judged_max_history(
            getattr(self, "_max_history", None))
        self._history_errors = _nv.clean_errors(
            getattr(self, "_history_errors", None))
        self._history_path = _nv.judged_history_path(
            getattr(self, "_history_path", None))

    def _record_history_error(self, text: str) -> None:
        from src.common.network_value import MAX_ERRORS, clean_errors

        errors = clean_errors(getattr(self, "_history_errors", None))
        errors.append(text[:200])
        self._history_errors = errors[-MAX_ERRORS:]

    def _load_history(self) -> None:
        """Replay persisted history (bounded by ``_max_history``).

        network-check-c: symlinks / non-regular files are never
        followed, lines parse strict (duplicate keys and
        NaN/Infinity rejected), and load errors are capped.
        """
        import stat as _stat

        from src.common.atomic_value import strict_json_loads

        try:
            info = os.lstat(self._history_path)
        except FileNotFoundError:
            return
        except Exception as exc:  # noqa: BLE001
            self._record_history_error(f"load: {type(exc).__name__}")
            return
        if not _stat.S_ISREG(info.st_mode):
            self._record_history_error("load: not a regular file")
            return
        if info.st_size > 16 * 1024 * 1024:
            self._record_history_error("load: oversized")
            return
        try:
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
            with os.fdopen(os.open(self._history_path, flags),
                           "r", encoding="utf-8") as handle:
                for line in handle:
                    if len(line) > 1024 * 1024:
                        continue
                    line = line.strip()
                    if not line:
                        continue
                    ok, parsed = strict_json_loads(line)
                    if not ok or type(parsed) is not dict:
                        self._record_history_error("load: invalid line")
                        continue
                    try:
                        self._message_history.append(
                            Message.from_dict(parsed))
                    except Exception as exc:  # noqa: BLE001
                        self._record_history_error(
                            f"load: {type(exc).__name__}")
            self._message_history = self._message_history[
                -self._max_history:]
        except Exception as exc:  # noqa: BLE001
            self._record_history_error(f"load: {type(exc).__name__}")

    def _append_history(self, message: Message) -> None:
        """Append one message to the history file (no-op when disabled).

        network-check-c: an existing symlink / non-regular file is
        never followed or overwritten; the judged projection is
        written as strict JSON.
        """
        import stat as _stat

        if not self._history_path:
            return
        try:
            try:
                info = os.lstat(self._history_path)
                if not _stat.S_ISREG(info.st_mode):
                    self._record_history_error(
                        "append: not a regular file")
                    return
            except FileNotFoundError:
                pass
            from src.common.network_value import message_projection

            ok, projected = message_projection(
                message, ProtocolType, MessagePriority, MessageStatus)
            if not ok:
                self._record_history_error("append: payload too large")
                return
            line = json.dumps(projected, allow_nan=False) + "\n"
            with exclusive_file_lock(
                    f"{self._history_path}.lock", description="网络历史"):
                flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND \
                    | getattr(os, "O_NOFOLLOW", 0)
                fd = os.open(self._history_path, flags, 0o600)
                with os.fdopen(fd, "a", encoding="utf-8") as handle:
                    handle.write(line)
        except Exception as exc:  # noqa: BLE001
            self._record_history_error(f"append: {type(exc).__name__}")

    def _rewrite_history(self) -> None:
        """Rewrite the file from memory after trimming (keeps it bounded).

        network-check-c: atomic_write replaces the path itself
        (a pre-placed ``.tmp`` symlink or a symlinked history path
        is never followed into its target).
        """
        if not self._history_path:
            return
        try:
            from src.common.atomic_write import atomic_write_text
            from src.common.network_value import message_projection

            lines = []
            for entry in self._message_history:
                ok, projected = message_projection(
                    entry, ProtocolType, MessagePriority, MessageStatus)
                if ok:
                    lines.append(json.dumps(projected, allow_nan=False))
            with exclusive_file_lock(
                    f"{self._history_path}.lock", description="网络历史"):
                atomic_write_text(
                    self._history_path,
                    "".join(line + "\n" for line in lines))
        except Exception as exc:  # noqa: BLE001
            self._record_history_error(f"rewrite: {type(exc).__name__}")

    def _register_builtin_adapters(self):
        """Register built-in protocol adapters."""
        # Internal adapter (always available)
        internal = InternalAdapter()
        self._adapters[ProtocolType.INTERNAL] = internal

        # HTTP adapter
        http = HTTPAdapter(AdapterConfig(
            name="http",
            protocol=ProtocolType.HTTP,
            endpoint="http://localhost:8080",
        ))
        self._adapters[ProtocolType.HTTP] = http

        # WebSocket adapter
        ws = WebSocketAdapter(AdapterConfig(
            name="websocket",
            protocol=ProtocolType.WEBSOCKET,
            endpoint="ws://localhost:8081",
        ))
        self._adapters[ProtocolType.WEBSOCKET] = ws

        # Default routes. Each built-in adapter gets a catch-all at the
        # SAME priority, so that a caller-requested protocol is actually
        # reachable: _match_route breaks priority ties in favour of the
        # route whose protocol matches the message. Before the HTTP /
        # WebSocket entries existed, every message -- whatever protocol the
        # caller asked for -- collapsed onto the single internal catch-all
        # and had its protocol silently rewritten (see
        # docs/kernel-spec/network.md).
        self.add_route(Route(
            id="internal_default",
            pattern="*",
            protocol=ProtocolType.INTERNAL,
            adapter="internal",
            priority=100,
        ))
        self.add_route(Route(
            id="http_default",
            pattern="*",
            protocol=ProtocolType.HTTP,
            adapter="http",
            priority=100,
        ))
        self.add_route(Route(
            id="websocket_default",
            pattern="*",
            protocol=ProtocolType.WEBSOCKET,
            adapter="websocket",
            priority=100,
        ))

    @kernel_action("network.register_adapter")
    def register_adapter(self, adapter: ProtocolAdapter) -> None:
        """Register a protocol adapter."""
        from src.common import router_value as _rv

        from src.common.network_value import _field, adapter_send_or_none

        protocol = _rv.enum_member(
            _field(adapter, "protocol"), ProtocolType, "protocol")
        if adapter_send_or_none(adapter) is None:
            raise ValueError("adapter must provide send()")
        with self._lock:
            self._normalize()
            self._adapters[protocol] = adapter

    def get_adapter(self, protocol: ProtocolType) -> Optional[ProtocolAdapter]:
        """Get adapter by protocol."""
        from src.common import router_value as _rv

        try:
            protocol = _rv.enum_member(protocol, ProtocolType, "protocol")
        except ValueError:
            return None
        with self._lock:
            self._normalize()
            return self._adapters.get(protocol)

    @kernel_action("network.add_route")
    def add_route(self, route: Route) -> None:
        """Add a routing rule (scope-validated: route scope must be L0-L7)."""
        from src.common.network_value import clean_routes
        if not clean_routes([route], Route, ProtocolType):
            raise ValueError("Invalid route scope (must be L0-L7)")
        with self._lock:
            self._normalize()
            self._routes.append(route)
            # Sort by priority (highest first)
            self._routes.sort(key=lambda r: r.priority, reverse=True)

    @kernel_action("network.remove_route")
    def remove_route(self, route_id: str) -> bool:
        """Remove a routing rule."""
        from src.common.router_value import route_id_or_none

        judged = route_id_or_none(route_id)
        if judged is None:
            return False
        with self._lock:
            self._normalize()
            for i, route in enumerate(self._routes):
                if route.id == judged:
                    self._routes.pop(i)
                    return True
        return False

    def _match_route(self, destination: str,
                     protocol: Optional[ProtocolType] = None) -> Optional[Route]:
        """Find matching route for ``destination``, honouring the caller's protocol.

        Selection is **priority first, protocol second**: among the routes
        whose pattern matches ``destination`` the highest ``priority`` still
        wins (so a specific ``svc.*`` route beats the ``*`` catch-alls), and
        only *within the same priority* does a route whose ``protocol``
        equals the requested one take precedence.

        Why protocol is a tie-break rather than a hard filter:
        ``Message.protocol`` defaults to ``ProtocolType.INTERNAL``, so
        "unspecified" and "explicitly internal" are indistinguishable in the
        field's value. Making protocol a hard filter would therefore send
        every defaulted message onto the internal catch-all and silently
        ignore more specific routes. The tie-break gives an explicitly
        requested protocol its effect exactly where that is unambiguous --
        among equally-specific routes -- without disturbing priority.
        """
        from src.common.network_value import _field

        candidates = [
            route for route in self._routes
            if self._pattern_match(_field(route, "pattern"), destination)
        ]
        if not candidates:
            return None
        if protocol is not None:
            from src.common.network_value import _field

            candidates.sort(
                key=lambda r: (
                    _field(r, "priority")
                    if type(_field(r, "priority")) is int else 0,
                    type(_field(r, "protocol")) is ProtocolType
                    and _field(r, "protocol") is protocol),
                reverse=True,
            )
        return candidates[0]

    def _pattern_match(self, pattern: str, destination: str) -> bool:
        """Match destination against pattern (supports * wildcard)."""
        if type(pattern) is not str or type(destination) is not str:
            return False
        if pattern == "*":
            return True
        if pattern.endswith("*"):
            prefix = pattern[:-1]
            return destination.startswith(prefix)
        if pattern.startswith("*"):
            suffix = pattern[1:]
            return destination.endswith(suffix)
        return pattern == destination

    @kernel_action("network.route")
    def route(self, message: Message) -> Message:
        """Route a message to its destination (scope-enforced).

        The message scope (read from ``message.metadata["scope"]``, default
        L1) must be a valid L0-L7 label and must not exceed the matched
        route's authorized scope ceiling. Out-of-scope messages are marked
        FAILED with an explanatory error instead of being delivered.
        """
        with self._lock:
            self._normalize()
            # router-check-d: post-construction mutation garbage fails
            # closed as FAILED, never crashes route() unhashable/attr.
            from src.common.network_value import _field, judged_identity

            _destination = _field(message, "destination") \
                if isinstance(message, Message) else None
            _metadata = _field(message, "metadata") \
                if isinstance(message, Message) else None
            _headers = _field(message, "headers") \
                if isinstance(message, Message) else None
            _protocol = _field(message, "protocol") \
                if isinstance(message, Message) else None
            if not isinstance(message, Message) \
                    or judged_identity(_destination) is None \
                    or type(_metadata) is not dict \
                    or type(_headers) is not dict \
                    or type(_protocol) is not ProtocolType:
                if isinstance(message, Message):
                    _data = object.__getattribute__(message, "__dict__")
                    if type(_metadata) is not dict:
                        _metadata = {}
                        _data["metadata"] = _metadata
                    _data["status"] = MessageStatus.FAILED
                    _metadata["error"] = "invalid message shape"
                    mark_action_denied(_metadata["error"])
                return message
            _data = object.__getattribute__(message, "__dict__")
            # Lifecycle gate: PAUSED / STOPPED must actually refuse traffic.
            # Previously ``pause()`` only flipped the flag and routing carried
            # on, so "paused" was a label, not a behaviour. This is the
            # reference implementation the other kernels were aligned to;
            # ``is_servable`` is the single source of truth for the state
            # matrix (see ``src/kernels/_base.py``).
            if not is_servable(self):
                _data["status"] = MessageStatus.FAILED
                _state = getattr(self, "lifecycle", None)
                _label = _state.value if type(_state) is KernelLifecycle \
                    else "invalid"
                _metadata["error"] = (
                    f"network bus is {_label}; route()/send() "
                    "are refused while paused or stopped"
                )
                mark_action_denied(_metadata["error"])
                return message

            # Find route (protocol-aware: see _match_route).
            requested_protocol = _protocol
            route = self._match_route(_destination, requested_protocol)
            if not route:
                _data["status"] = MessageStatus.FAILED
                _metadata["error"] = "No route found for destination"
                mark_action_denied(_metadata["error"])
                return message

            # Scope enforcement (Permissioned): the message may only be
            # routed if its scope is valid and within the route's ceiling.
            from src.common.network_value import judged_scope_or_none

            msg_scope = judged_scope_or_none(
                dict.get(_metadata, "scope", "L1")
                if type(_metadata) is dict else None)
            if msg_scope is None:
                _data["status"] = MessageStatus.FAILED
                _metadata["error"] = "Invalid message scope"
                mark_action_denied(_metadata["error"])
                return message
            if _scope_rank(msg_scope) > _scope_rank(
                    judged_scope_or_none(
                        object.__getattribute__(
                            route, "__dict__").get("scope")) or "L0"):
                _data["status"] = MessageStatus.FAILED
                _metadata["error"] = (
                    f"Message scope {msg_scope} exceeds route scope {_field(route, "scope")}"
                )
                mark_action_denied(_metadata["error"])
                return message

            # Get adapter
            adapter = self._adapters.get(_field(route, "protocol"))
            if not adapter:
                _data["status"] = MessageStatus.FAILED
                _metadata["error"] = f"No adapter for protocol {_field(route, "protocol")}"
                mark_action_denied(_metadata["error"])
                return message

            # Update message with route info. The route's protocol is the
            # transport actually used. When the caller asked for a protocol
            # that has NO route for this destination, the swap used to be
            # invisible; record it so it can never again pass as success.
            _data["protocol"] = _field(route, "protocol")
            # network-check-f: caller-preset route/downgrade
            # markers (any case spelling) are spoofed audit
            # records; strip before writing the real ones.
            for _key in list(dict.keys(_headers)):
                if type(_key) is str and _key.casefold() in (
                        "x-route-id", "x-adapter",
                        "x-protocol-downgraded"):
                    del _headers[_key]
            for _key in list(dict.keys(_metadata)):
                if type(_key) is str and _key.casefold() == \
                        "protocol_downgraded":
                    del _metadata[_key]
            _headers["x-route-id"] = _field(route, "id")
            _headers["x-adapter"] = _field(route, "adapter")
            if _field(route, "protocol") != requested_protocol and not any(
                self._pattern_match(_field(r, "pattern"), _destination)
                and _field(r, "protocol") is requested_protocol
                for r in self._routes
            ):
                downgrade = f"{requested_protocol.value} -> {_field(route, "protocol").value}"
                _headers["x-protocol-downgraded"] = downgrade
                _metadata["protocol_downgraded"] = downgrade

            # Store in history
            self._message_history.append(message)
            self._append_history(message)
            if len(self._message_history) > self._max_history:
                self._message_history = self._message_history[-self._max_history:]
                self._rewrite_history()

            # Send via adapter
            _data["status"] = MessageStatus.SENT
            _data["sent_at"] = utc_now()
            try:
                from src.common.network_value import adapter_send_or_none

                _send = adapter_send_or_none(adapter)
                success = _send(message) if _send else False
            except Exception as exc:  # noqa: BLE001
                success = False
                _metadata["error"] = (
                    f"adapter failed: {type(exc).__name__}")
            if success is True:
                _data["status"] = MessageStatus.DELIVERED
                _data["delivered_at"] = utc_now()
            else:
                _data["status"] = MessageStatus.FAILED
                # Audit truthfulness: the route matched and the body ran, but the
                # delivery did not complete. Previously this fell through to
                # outcome="success" -- a message that was never delivered read as a
                # successful routing. Signal the failure so the chain records
                # outcome="failed" instead of a false success.
                mark_action_failed(
                    f"route {_field(route, "id")!r} adapter {_field(route, "adapter")!r} "
                    f"send() returned False (message not delivered)"
                )

            return message

    def send(
        self,
        type: str,
        content: Any,
        source: str,
        destination: str,
        protocol: Optional[ProtocolType] = None,
        correlation_id: Optional[str] = None,
        priority: MessagePriority = MessagePriority.NORMAL,
        headers: Optional[Dict[str, str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Message:
        """Send a message (convenience method)."""
        message = Message(
            type=type,
            content=content,
            source=source,
            destination=destination,
            protocol=protocol or ProtocolType.INTERNAL,
            correlation_id=correlation_id or str(uuid.uuid4()),
            priority=priority,
            headers=headers or {},
            metadata=metadata or {},
        )
        return self.route(message)

    def register_internal_handler(self, destination: str, handler: Callable[[Message], None]) -> None:
        """Register an internal message handler."""
        with self._lock:
            self._normalize()
            internal = self._adapters.get(ProtocolType.INTERNAL)
        if isinstance(internal, InternalAdapter):
            internal.register_handler(destination, handler)

    def get_message_history(
        self,
        correlation_id: Optional[str] = None,
        source: Optional[str] = None,
        destination: Optional[str] = None,
        limit: int = 100
    ) -> List[Message]:
        """Get message history with filters."""
        from src.common.network_value import judged_filter, judged_limit
        with self._lock:
            self._normalize()
            messages = self._message_history
            for value, attr in ((correlation_id, "correlation_id"),
                                (source, "source"),
                                (destination, "destination")):
                judged = judged_filter(value)
                if judged is not None:
                    from src.common.network_value import _field

                    messages = [m for m in messages
                                if _field(m, attr) == judged]
            limit = judged_limit(limit)
            return messages[-limit:] if limit else []

    def get_correlation_chain(self, correlation_id: str) -> List[Message]:
        """Get all messages in a correlation chain."""
        from src.common.network_value import judged_filter
        with self._lock:
            self._normalize()
            judged = judged_filter(correlation_id)
            if not judged:
                return []
            from src.common.network_value import _field

            return [m for m in self._message_history
                    if _field(m, "correlation_id") == judged]

    def stats(self) -> Dict[str, Any]:
        """Get bus statistics."""
        with self._lock:
            self._normalize()
            by_protocol = {}
            by_status = {}
            from src.common.network_value import _field

            for msg in self._message_history:
                _p = _field(msg, "protocol")
                _s = _field(msg, "status")
                p = _p.value if type(_p) is ProtocolType else "invalid"
                s = _s.value if type(_s) is MessageStatus else "invalid"
                by_protocol[p] = by_protocol.get(p, 0) + 1
                by_status[s] = by_status.get(s, 0) + 1

            return {
                "total_messages": len(self._message_history),
                "by_protocol": by_protocol,
                "by_status": by_status,
                "routes": len(self._routes),
                "adapters": len(self._adapters),
                # Persistence is opt-in; a non-empty list here means history
                # is NOT being fully persisted and must be looked at.
                "history_persist_errors": list(self._history_errors),
            }

    def shutdown(self) -> None:
        self.lifecycle = KernelLifecycle.STOPPED
        # Release whatever the adapters hold (e.g. the httpx connection pool).
        # Skipping this leaked sockets every time a bus was shut down.
        # shutdown-check: garbage registry crashes nothing, garbage
        # adapters are skipped, close errors log type name only.
        from src.common.shutdown_value import (
            adapter_items, close_callable_or_none)

        for label, adapter in adapter_items(
                getattr(self, "_adapters", None)):
            close = close_callable_or_none(adapter)
            if close is None:
                continue
            try:
                close()
            except Exception as exc:  # noqa: BLE001 - never mask shutdown
                logger.warning(
                    "failed to close %s adapter: %s",
                    label, type(exc).__name__)


# Global network bus instance
_global_bus: Optional[NetworkBus] = None
_global_lock = threading.Lock()


def get_network_bus() -> NetworkBus:
    """Get or create the global network bus."""
    global _global_bus
    if _global_bus is None:
        with _global_lock:
            if _global_bus is None:
                _global_bus = NetworkBus()
                _global_bus.initialize()  # 存在即 READY：构造完成即视为就绪
    return _global_bus


# Convenience functions
def send_message(
    type: str,
    content: Any,
    source: str,
    destination: str,
    protocol: Optional[ProtocolType] = None,
    correlation_id: Optional[str] = None,
    priority: MessagePriority = MessagePriority.NORMAL,
) -> Message:
    """Send a message via the network bus."""
    return get_network_bus().send(type, content, source, destination, protocol, correlation_id, priority)


def register_internal_handler(destination: str, handler: Callable[[Message], None]) -> None:
    """Register an internal message handler."""
    get_network_bus().register_internal_handler(destination, handler)


def route_message(message: Message) -> Message:
    """Route a message."""
    return get_network_bus().route(message)


def get_message_chain(correlation_id: str) -> List[Message]:
    """Get message chain for correlation ID."""
    return get_network_bus().get_correlation_chain(correlation_id)
