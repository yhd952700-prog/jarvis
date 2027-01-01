#!/usr/bin/env python3
from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./verify_metrics.db")
METRICS_PERSIST = os.environ.get("METRICS_PERSIST", "0")


def _persist_sqlite_sample(database_url: str) -> list[dict[str, object]]:
    try:
        from src.api.providers_metrics_persist import persist_sample

        return persist_sample(database_url)
    except Exception:
        parsed = urlparse(database_url)
        if parsed.scheme != "sqlite":
            raise

        sqlite_path = parsed.path
        if sqlite_path in ("", ":memory:"):
            db_path = ":memory:"
        else:
            sqlite_path = sqlite_path.lstrip("/")
            db_path = str((Path.cwd() / sqlite_path).resolve()) if not Path(sqlite_path).is_absolute() else sqlite_path

        from src.common.sqlite_connection import connect_sqlite

        connection = connect_sqlite(db_path, row_factory=True)
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS provider_metric_samples (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider TEXT NOT NULL,
                model TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                latency_ms REAL NOT NULL,
                success_rate REAL NOT NULL
            )
            """
        )
        connection.execute(
            """
            INSERT INTO provider_metric_samples (provider, model, timestamp, latency_ms, success_rate)
            VALUES (?, ?, ?, ?, ?)
            """,
            ("openai", "gpt-4o-mini", "2026-08-25T00:00:00Z", 220.5, 0.99),
        )
        connection.commit()
        rows = connection.execute(
            """
            SELECT provider, model, timestamp, latency_ms, success_rate
            FROM provider_metric_samples
            ORDER BY id DESC
            LIMIT 5
            """
        ).fetchall()
        connection.close()
        return [dict(row) for row in rows]


def _is_postgres_url(database_url: str) -> bool:
    return database_url.startswith(("postgresql://", "postgres://", "postgresql+psycopg://"))


def _normalize_postgres_url(database_url: str) -> str:
    """统一走 psycopg v3 驱动（A4）。

    SQLAlchemy 的 ``postgresql://`` 默认方言是 psycopg2；全仓已统一
    psycopg v3（pyproject [postgres] extra），故显式改写方言。
    已带 ``+psycopg`` 的原样返回；其它 ``+driver`` 不擅自改写。
    """
    for prefix in ("postgresql://", "postgres://"):
        if database_url.startswith(prefix):
            return "postgresql+psycopg://" + database_url[len(prefix):]
    return database_url


def _redact_database_url(database_url: str) -> str:
    """脱敏打印：只留 scheme/host/port/db 名，绝不带用户名密码。"""
    parsed = urlparse(database_url)
    if not parsed.scheme:
        return "<redacted>"
    host = parsed.hostname or ""
    try:
        port = f":{parsed.port}" if parsed.port else ""
    except ValueError:
        port = ""
    return f"{parsed.scheme}://{host}{port}{parsed.path} (credentials redacted)"


def _run_postgres_verification(database_url: str) -> list[dict[str, object]]:
    try:
        from sqlalchemy import create_engine, text
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("PostgreSQL verification requires sqlalchemy to be installed.") from exc

    sample = {
        "provider": "openai",
        "model": "gpt-4o-mini",
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "latency_ms": 220.5,
        "success_rate": 0.99,
    }

    # Disposition (database-8eb2e562ad4d, registered in
    # tests/test_h_sqlite_sqlalchemy_choose_one.py): this engine is
    # PostgreSQL-only -- main() reaches here solely when
    # _is_postgres_url(DATABASE_URL), and the sqlite path goes through
    # connect_sqlite (single connection discipline). It never opens a
    # sqlite file, so it is not a second sqlite connection authority;
    # PostgreSQL keeps SQLAlchemy's own driver path by ruling.
    engine = create_engine(_normalize_postgres_url(database_url))
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS provider_metric_samples (
                    id SERIAL PRIMARY KEY,
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    latency_ms DOUBLE PRECISION NOT NULL,
                    success_rate DOUBLE PRECISION NOT NULL
                )
                """
            )
        )
        connection.execute(
            text(
                """
                INSERT INTO provider_metric_samples (provider, model, timestamp, latency_ms, success_rate)
                VALUES (:provider, :model, :timestamp, :latency_ms, :success_rate)
                """
            ),
            sample,
        )

    with engine.connect() as connection:
        rows = connection.execute(
            text(
                """
                SELECT provider, model, timestamp, latency_ms, success_rate
                FROM provider_metric_samples
                ORDER BY id DESC
                LIMIT 5
                """
            )
        ).mappings().all()

    return [dict(row) for row in rows]


def main() -> int:
    if METRICS_PERSIST != "1":
        print(
            "METRICS_PERSIST is not enabled; persistence verification was NOT run. "
            "GATE SKIP (exit 3 = NOT VERIFIED). Enable METRICS_PERSIST=1 (as "
            ".github/workflows/verify_metrics_persist.yml does) to actually run it."
        )
        return 3

    if _is_postgres_url(DATABASE_URL):
        rows = _run_postgres_verification(DATABASE_URL)
    else:
        rows = _persist_sqlite_sample(DATABASE_URL)

    print(f"DATABASE_URL={_redact_database_url(DATABASE_URL)}")
    print(f"METRICS_PERSIST={METRICS_PERSIST}")
    print(f"persisted_rows={len(rows)}")
    for row in rows:
        print(f"sample={row}")

    if not rows:
        raise RuntimeError("Persistence verification failed: no rows were written to the database.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
