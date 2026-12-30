"""MongoDB connection-string single exit (pymongo, Apache-2.0).

Hughes 2026-12-30 global hot patrol2: pymongo (4,362 stars,
Apache-2.0, wheel LICENSE read) was a missed hot house -- Jarvis
had no MongoDB organ at all.  Used directly as a library;
``mongo_uri_check`` parses a connection string with the upstream
parser so Hughes can verify a Mongo URI from the tools page
without connecting anywhere.  Credentials are never echoed: only
whether they were present.  Fail-closed: bad input returns None.
"""

from __future__ import annotations

__all__ = ["mongo_uri_check"]

_MAX_LEN = 2048


def mongo_uri_check(uri: object) -> dict | None:
    """Parsed Mongo URI summary (no secrets), or ``None``."""
    if not isinstance(uri, str) or not uri.strip():
        return None
    uri = uri.strip()
    if len(uri) > _MAX_LEN:
        return None
    if not uri.startswith(("mongodb://", "mongodb+srv://")):
        return None
    from pymongo.errors import InvalidURI
    from pymongo.uri_parser import parse_uri

    try:
        parsed = parse_uri(uri)
    except (InvalidURI, ValueError):
        return None
    if not parsed["nodelist"]:
        return None
    return {
        "provider": "pymongo",
        "scheme": "mongodb+srv" if uri.startswith("mongodb+srv://")
        else "mongodb",
        "hosts": [[host, port] for host, port in parsed["nodelist"]],
        "database": parsed["database"],
        "option_keys": sorted(parsed["options"]),
        "has_credentials": bool(parsed["username"]),
    }
