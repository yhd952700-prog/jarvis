"""SQLite 即建即关存储的并发安全回归测试。

第 9 轮修复了 audit store（全局长连接单例）的跨线程缺陷。本轮排查其余 SQLite 使用点：
- ProviderMetricsRepository 采用 ``with sqlite3.connect(...)``
  即建即关模式（每次操作独立连接），本身线程安全；但显式加 ``check_same_thread=False``
  防御（风格与已修复的 audit 一致），本测试验证多线程并发读写不抛异常。
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from src.api.providers_metrics import ProviderMetric, ProviderMetricsRepository


def test_metrics_repo_concurrent_record_and_query(tmp_path):
    db = str(tmp_path / "metrics.db")
    repo = ProviderMetricsRepository(database_url=f"sqlite:///{db}")
    errors: list[BaseException] = []

    def worker(i: int) -> None:
        try:
            repo.record(
                ProviderMetric(
                    provider="ollama",
                    model="qwen2.5:3b",
                    timestamp=f"2026-09-09T00:{i:02d}:00",
                    latency_ms=float(i),
                    success_rate=1.0,
                )
            )
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(worker, range(40)))

    assert not errors, f"并发写 metrics 失败：{errors!r}"
    assert len(repo.list_recent(limit=100)) == 40


