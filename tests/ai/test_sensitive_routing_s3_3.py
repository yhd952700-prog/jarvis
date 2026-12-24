"""S3-3: sensitive tasks -> local Ollama only; held (never cloud) when unavailable."""
import pytest
from src.ai import model_router as mr
from src.ai import sensitive_routing as sr

def _status(state, models=()):
    return sr.OllamaStatus(state, tuple(models))
AVAIL = lambda: _status(sr.OllamaState.AVAILABLE, ("qwen2.5:3b",))

class Counter:
    def __init__(self): self.cloud=0; self.local=0
    def cloud_fn(self, *a, **k): self.cloud+=1; return object()
    def local_fn(self, *a, **k): self.local+=1; return "LOCAL_PROVIDER"

@pytest.fixture
def counted(monkeypatch):
    c=Counter()
    # every cloud-capable path in provider_for_task is counted
    monkeypatch.setattr(mr, "_chat_provider_chain", c.cloud_fn)
    monkeypatch.setattr(mr, "resolve_light_first_chain", c.cloud_fn)
    monkeypatch.setattr(mr, "route_task_from_store", c.cloud_fn)
    monkeypatch.setattr(mr, "resolve_provider", c.cloud_fn)
    monkeypatch.setattr(mr, "_build_sensitive_local_provider", lambda status, **k: c.local_fn())
    sr.clear_audit()
    return c

@pytest.mark.parametrize("src_kwargs", [
    {"sensitivity":"sensitive"}, {"metadata":{"sensitivity":"sensitive"}},
    {"metadata":{"sensitive":True}}, {"bot_card":{"sensitivity":"sensitive"}},
    {"bot_card":{"profile":{"data_sensitivity":"sensitive"}}}])
def test_sensitivity_sources(counted, src_kwargs):
    assert mr.provider_for_task("chat", ollama_probe=AVAIL, **src_kwargs) == "LOCAL_PROVIDER"
    assert counted.local==1 and counted.cloud==0

def test_default_is_non_sensitive():
    assert sr.resolve_sensitivity() is None and sr.resolve_sensitivity(metadata={}) is None

@pytest.mark.parametrize("state", [sr.OllamaState.NOT_INSTALLED, sr.OllamaState.INSTALLED_NOT_RUNNING, sr.OllamaState.RUNNING_NO_MODEL])
def test_sensitive_unavailable_holds_cloud_zero(counted, state):
    with pytest.raises(sr.SensitiveTaskHeldError) as e:
        mr.provider_for_task("chat", sensitivity="sensitive", ollama_probe=lambda: _status(state))
    assert counted.cloud==0 and counted.local==0
    assert e.value.status=="sensitive_pending_local_model"
    assert "不会改走云端" in e.value.message and "敏感任务已暂停" in e.value.message
    assert sr.audit_records()[-1]["event"]=="sensitive_task_held"

def test_sensitive_beats_cost_routing(counted):
    # V9 light_first would pick a cheap cloud model; sensitive must win both ways
    assert mr.provider_for_task("chat", sensitivity="sensitive", light_first=True, ollama_probe=AVAIL)=="LOCAL_PROVIDER"
    assert counted.cloud==0
    with pytest.raises(sr.SensitiveTaskHeldError):
        mr.provider_for_task("chat", sensitivity="sensitive", light_first=True, ollama_probe=lambda: _status(sr.OllamaState.INSTALLED_NOT_RUNNING))
    assert counted.cloud==0

def test_non_sensitive_baseline_unchanged(counted, monkeypatch):
    sentinel=object(); monkeypatch.setattr(mr, "_chat_provider_chain", lambda **k: sentinel)
    assert mr.provider_for_task("chat", light_first=False) is sentinel

def test_probe_three_states():
    assert sr.probe_ollama(installed=False, fetch=lambda u: (_ for _ in ()).throw(ConnectionError())).state==sr.OllamaState.NOT_INSTALLED
    assert sr.probe_ollama(installed=True, fetch=lambda u: (_ for _ in ()).throw(ConnectionError())).state==sr.OllamaState.INSTALLED_NOT_RUNNING
    assert sr.probe_ollama(installed=True, fetch=lambda u: []).state==sr.OllamaState.RUNNING_NO_MODEL
    s=sr.probe_ollama(installed=True, fetch=lambda u: ["qwen2.5:3b"]); assert s.state==sr.OllamaState.AVAILABLE and s.available

def test_status_payload_human_no_error_code():
    for st in sr.OllamaState:
        pl=_status(st, ("m",) if st==sr.OllamaState.AVAILABLE else ()).payload()
        assert pl["label"] and pl["message"] and "code" not in str(pl).lower()

def test_default_fetch_http_never_builds_ssl_context(monkeypatch):
    # L06 freeze (2026-12-24 run 51649606731): urllib urlopen built a
    # default HTTPS context for a plain-http loopback probe; on Windows
    # that enumerates the cert store in native code holding the GIL and
    # froze the whole gateway. The http path must not touch ssl at all.
    import http.server
    import ssl as ssl_mod
    import threading

    def _boom(*a, **k):
        raise AssertionError("ssl context built for http probe")

    monkeypatch.setattr(ssl_mod, "create_default_context", _boom)

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = b'{"models": [{"name": "qwen2.5:3b"}]}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        models = sr._default_fetch(f"http://127.0.0.1:{srv.server_port}")
    finally:
        srv.shutdown()
    assert models == ["qwen2.5:3b"]
