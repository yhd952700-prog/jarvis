"""Kafka bootstrap servers single exit (kafka-python, Apache-2.0).

Hughes 2026-12-30 global hot patrol6: kafka-python (5,902 stars,
Apache-2.0, wheel LICENSE read) was a missed hot house -- Jarvis
had no Kafka client organ at all.  Used directly as a library;
``kafka_bootstrap_check`` parses a bootstrap-servers list with the
upstream parser so Hughes can verify broker addresses from the
tools page without connecting anywhere.  Credentials/schemes are
rejected outright, never echoed.  Fail-closed: bad input -> None.
"""

from __future__ import annotations

import socket

__all__ = ["kafka_bootstrap_check"]

_MAX_LEN = 2048
_MAX_BROKERS = 32


def kafka_bootstrap_check(text: object) -> dict | None:
    """Parsed bootstrap broker summary, or ``None``."""
    if not isinstance(text, str) or not text.strip():
        return None
    text = text.strip()
    if len(text) > _MAX_LEN or "://" in text or "@" in text:
        return None
    parts = [p.strip() for p in text.split(",")]
    if not parts or len(parts) > _MAX_BROKERS or not all(parts):
        return None
    from kafka.cluster import get_ip_port_afi

    brokers = []
    for part in parts:
        try:
            host, port, afi = get_ip_port_afi(part)
        except Exception:
            return None
        if not host or not (1 <= port <= 65535):
            return None
        family = {socket.AF_INET: "ipv4",
                  socket.AF_INET6: "ipv6"}.get(afi, "unspec")
        brokers.append({"host": host, "port": port,
                        "family": family})
    return {"provider": "kafka-python",
            "broker_count": len(brokers), "brokers": brokers}
