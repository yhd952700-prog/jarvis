"""Health check utility for jarvis AI OS.

Latency is measured, never hard-coded; errors surface the
exception type name only (raw text can carry DSNs/secrets).
"""
import time
from typing import Any, Dict


def _run(name, probe):
    start = time.perf_counter()
    try:
        probe()
    except Exception as exc:  # noqa: BLE001 - judged below
        return {"name": name, "ok": False, "error": type(exc).__name__}
    return {"name": name, "ok": True,
            "latency_ms": round((time.perf_counter() - start) * 1000, 3)}


async def check_postgres_health() -> Dict[str, Any]:
    def probe():
        from sqlalchemy import text

        from src.integrations.orm_models import get_engine

        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
    return _run("postgres", probe)


async def check_redis_health() -> Dict[str, Any]:
    def probe():
        import redis

        redis.Redis(host="localhost", port=6379,
                    decode_responses=True).ping()
    return _run("redis", probe)


async def check_qdrant_health() -> Dict[str, Any]:
    def probe():
        from qdrant_client import QdrantClient

        QdrantClient(host="localhost", port=6333).get_collections()
    return _run("qdrant", probe)


async def check_etcd_health() -> Dict[str, Any]:
    def probe():
        import subprocess

        result = subprocess.run(["etcdctl", "endpoint", "health"],
                                capture_output=True, text=True, timeout=10)
        if result.returncode != 0:
            raise RuntimeError("etcd unhealthy")
    return _run("etcd", probe)


async def health_check(all_checks: bool = True) -> Dict[str, Any]:
    """Unified health response; garbage flag fails closed to all."""
    checks = [
        await check_postgres_health(),
        await check_redis_health(),
        await check_qdrant_health(),
        await check_etcd_health(),
    ]
    if all_checks is False:
        all_ok = any(c["ok"] is True for c in checks)
    else:
        all_ok = all(c["ok"] is True for c in checks)
    return {"status": "ok" if all_ok else "degraded", "checks": checks}
