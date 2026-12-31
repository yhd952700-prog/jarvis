"""NATS server URL single exit (nats-py, Apache-2.0).

Hughes 2026-12-30 global hot patrol7: nats-py (1,277 stars,
Apache-2.0, wheel LICENSE read) was a missed hot house -- Jarvis
had no NATS client organ at all.  Used directly as a library;
``nats_url_check`` parses a server URL list with the upstream
client's own server-pool parser so Hughes can verify NATS
addresses from the tools page without connecting anywhere.
Credentials are never echoed, only whether they are present.
Fail-closed: bad input -> None.
"""

from __future__ import annotations
from src.common.policy_value import EMPTY_OR_ROOT_URL_PATHS

__all__ = ["nats_url_check"]

_MAX_LEN = 2048
_MAX_SERVERS = 32
_SCHEMES = ("nats", "tls", "ws", "wss")


def nats_url_check(text: object) -> dict | None:
    """Parsed NATS server summary, or ``None``."""
    if type(text) is not str or not text.strip():
        return None
    text = text.strip()
    if len(text) > _MAX_LEN:
        return None
    parts = [p.strip() for p in text.split(",")]
    if not parts or len(parts) > _MAX_SERVERS or not all(parts):
        return None
    if any("://" not in part for part in parts):
        return None
    from nats.aio.client import Client

    client = Client()
    try:
        client.set_server_pool(parts)
    except Exception:
        return None
    servers = []
    for srv in client.server_pool:
        uri = srv.uri
        if uri.scheme not in _SCHEMES or not uri.hostname:
            return None
        if uri.path not in EMPTY_OR_ROOT_URL_PATHS or uri.query or uri.fragment:
            return None
        try:
            port = uri.port
        except ValueError:
            return None
        if port is None or not (1 <= port <= 65535):
            return None
        servers.append({
            "scheme": uri.scheme,
            "host": uri.hostname,
            "port": port,
            "tls": uri.scheme in ("tls", "wss"),
            "has_credentials": bool(uri.username or uri.password),
        })
    schemes = {s["scheme"] for s in servers}
    if schemes & {"ws", "wss"} and schemes & {"nats", "tls"}:
        return None
    return {"provider": "nats-py",
            "server_count": len(servers), "servers": servers}
