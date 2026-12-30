"""AMQP URL single exit (pika, BSD-3-Clause).

Hughes 2026-12-30 global hot patrol5: pika (3,904 stars,
BSD-3-Clause, wheel LICENSE read) was a missed hot house --
Jarvis had no AMQP/RabbitMQ client organ at all.  Used directly
as a library; ``amqp_url_check`` parses an AMQP URL with the
upstream parser so Hughes can verify a message-queue connection
string from the tools page without connecting anywhere.
Credentials are never echoed: only whether they were present.
Fail-closed: bad input returns None.
"""

from __future__ import annotations

__all__ = ["amqp_url_check"]

_MAX_LEN = 2048


def amqp_url_check(url: object) -> dict | None:
    """Parsed AMQP URL summary (no secrets), or ``None``."""
    if not isinstance(url, str) or not url.strip():
        return None
    url = url.strip()
    if len(url) > _MAX_LEN:
        return None
    scheme = None
    for prefix in ("amqps://", "amqp://"):
        if url.startswith(prefix):
            scheme = prefix[:-3]
            break
    if scheme is None:
        return None
    authority = url.split("://", 1)[1].split("/", 1)[0]
    hostport = authority.rsplit("@", 1)[-1]
    if not hostport or hostport.startswith(":"):
        return None
    import pika

    try:
        params = pika.URLParameters(url)
    except Exception:
        return None
    if not params.host:
        return None
    return {
        "provider": "pika",
        "scheme": scheme,
        "host": params.host,
        "port": params.port,
        "virtual_host": params.virtual_host,
        "tls": params.ssl_options is not None,
        "heartbeat": params.heartbeat,
        "has_credentials": "@" in authority,
    }
