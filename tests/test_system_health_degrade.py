"""健康端点降级：子测量失败/超时不 500（产品升级登记项）。"""
import asyncio

from src.gateway import system_health as sh


def test_safe_status_degrades_on_exception():
    def boom():
        raise RuntimeError("preload storm")

    out = sh._safe_status("x", boom)
    assert out == {"status": "degraded", "error": "RuntimeError"}


def test_safe_status_passthrough_dict():
    assert sh._safe_status("x", lambda: {"status": "ok"}) == {"status": "ok"}


def test_system_health_probe_timeout_degrades(monkeypatch):
    async def timeout_probe(fn):
        raise sh.ProbeTimeout("probe pool busy")

    monkeypatch.setattr(sh, "_run_probe", timeout_probe)
    monkeypatch.setattr(sh, "_disk", lambda: (50.0, 10.0))
    monkeypatch.setattr(sh, "_gateway_port", lambda: 8080)

    async def degraded(request):
        return "degraded"

    monkeypatch.setattr(sh, "_readiness_overall", degraded)
    monkeypatch.setattr(sh, "_go_engine_status", lambda: (_ for _ in ()).throw(OSError("x")))
    monkeypatch.setattr(sh, "_backend_suggest_a_status", lambda: {"status": "ok"})

    out = asyncio.run(sh.system_health(request=None))
    assert out["cpu_percent"] == -1.0
    assert out["memory_percent"] == -1.0
    assert out["gateway_status"] == "degraded"
    assert out["go_engine"]["status"] == "degraded"
    assert out["backend_suggest_a"] == {"status": "ok"}
    assert "sidecar" in out


def test_contract_status_cached_by_file_stamp(tmp_path, monkeypatch):
    """openapi 全量解析约 8.5s：stamp 不变绝不重解析（health 慢 9s 根因）。"""
    from src.common import backend_suggest_a as bsa

    spec = tmp_path / "openapi.yaml"
    spec.write_text("openapi: 3.0.0\npaths:\n  /a:\n    get: {}\n", encoding="utf-8")
    bsa._CONTRACT_CACHE.clear()
    first = bsa.contract_status(spec)
    assert first == {"available": True, "operations": 1, "paths": 1}

    def boom(*a, **k):
        raise AssertionError("stamp unchanged must not re-parse")

    monkeypatch.setattr(bsa, "generate_ts_client", boom)
    assert bsa.contract_status(spec) == first
    # 文件变化（size 变）自动失效重算
    spec.write_text(
        "openapi: 3.0.0\npaths:\n  /a:\n    get: {}\n  /b:\n    post: {}\n",
        encoding="utf-8")
    monkeypatch.undo()
    assert bsa.contract_status(spec)["paths"] == 2


def test_backup_drill_status_ttl_cached(tmp_path, monkeypatch):
    """integrity_check 全库扫描 60s 内不重扫。"""
    from src.common import backend_suggest_a as bsa

    bsa._DRILL_CACHE.clear()
    calls = []
    real = bsa._backup_drill_status_uncached

    def counting(data_dir):
        calls.append(1)
        return real(data_dir)

    monkeypatch.setattr(bsa, "_backup_drill_status_uncached", counting)
    bsa.backup_drill_status(tmp_path)
    bsa.backup_drill_status(tmp_path)
    assert len(calls) == 1


def test_safe_status_offloop_timeout_degrades():
    import time as _time

    out = asyncio.run(sh._safe_status_offloop("x", lambda: _time.sleep(3)))
    assert out["status"] == "degraded"
