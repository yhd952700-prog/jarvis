"""PostgreSQL DSN single exit (asyncpg, Apache-2.0).

Hughes 2026-12-30 global hot patrol3: asyncpg (8,141 stars,
Apache-2.0, wheel LICENSE read) was a missed hot house -- Jarvis
had no PostgreSQL driver organ at all (psycopg is LGPL-3.0, not
taken).  Used directly as a library; ``postgres_dsn_check``
parses a DSN with the upstream parser so Hughes can verify a
Postgres connection string from the tools page without
connecting anywhere.  Credentials are never echoed: only
whether they were present.  Fail-closed: bad input returns None.
"""

from __future__ import annotations

__all__ = ["postgres_dsn_check"]

_MAX_LEN = 2048


def postgres_dsn_check(dsn: object) -> dict | None:
    """Parsed Postgres DSN summary (no secrets), or ``None``."""
    if not isinstance(dsn, str) or not dsn.strip():
        return None
    dsn = dsn.strip()
    if len(dsn) > _MAX_LEN:
        return None
    if not dsn.startswith(("postgresql://", "postgres://")):
        return None
    from asyncpg.connect_utils import _parse_connect_dsn_and_args

    try:
        addrs, params = _parse_connect_dsn_and_args(
            dsn=dsn, host=None, port=None, user=None, password=None,
            passfile=None, database=None, ssl=None, service=None,
            servicefile=None, direct_tls=None, server_settings=None,
            target_session_attrs=None, krbsrvname=None, gsslib=None)
    except Exception:
        return None
    if not addrs:
        return None
    authority = dsn.split("://", 1)[1].split("/", 1)[0]
    if not authority.rsplit("@", 1)[-1]:
        return None
    return {
        "provider": "asyncpg",
        "scheme": "postgresql",
        "hosts": [[addr[0], addr[1]] if isinstance(addr, tuple)
                  else [str(addr), None] for addr in addrs],
        "database": params.database,
        "sslmode": str(params.sslmode.name)
        if params.sslmode is not None else None,
        "has_credentials": bool(params.user),
    }
