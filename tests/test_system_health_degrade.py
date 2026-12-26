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
