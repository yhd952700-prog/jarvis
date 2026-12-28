"""V1.0.0 FIX1 regressions: A1 compose/nginx/teardown, A2 audit/fence, A3 metrics token."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def read(p):
    return (ROOT / p).read_text(encoding="utf-8")


# --- A1: compose / nginx / teardown ---------------------------------------
def test_compose_no_fixed_names_or_ports():
    s = read("docker-compose.prod.yml")
    assert "container_name:" not in s
    assert "name: jarvis-network" not in s
    assert "${JARVIS_HOST_PORT:-8080}:8080" in s
    assert "${JARVIS_NGINX_HOST_PORT:-80}:80" in s
    # nginx must wait for a healthy api, not merely a started one
    assert "condition: service_healthy" in s


def test_nginx_runtime_dns_resolution():
    s = read("nginx.conf/jarvis.conf")
    assert "resolver 127.0.0.11" in s
    assert "set $jarvis_api_upstream api:8080;" in s
    assert "upstream jarvis_api" not in s
    assert s.count("proxy_pass http://$jarvis_api_upstream;") == 4


def test_closure_write_env_host_ports(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "closure", ROOT / "scripts/verify_deployed_product_closure.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.set_host_port(18000)
    env = mod.write_env(tmp_path, "pw").read_text(encoding="utf-8")
    assert "JARVIS_HOST_PORT=18000" in env
    assert "JARVIS_NGINX_HOST_PORT=18001" in env


def test_workflow_teardown_env_and_project_cleanup():
    s = read(".github/workflows/deployed-stack-verification.yml")
    assert "JWT_SECRET_KEY: teardown-only-not-a-real-secret" in s
    assert "down -v --remove-orphans" in s
    assert "jarvis-closure-" in s


# --- A2: audit temp DB + fence fail-closed (workflow face) -----------------
def test_workflow_audit_and_fence_env():
    s = read(".github/workflows/deployed-stack-verification.yml")
    assert "AUDIT_DB_PATH: /tmp/jarvis-obs-audit/audit_store.db" in s
    assert "AUDIT_DB_BACKUP_PATH: /tmp/jarvis-obs-audit/audit_store.db.backup" in s
    assert 'JARVIS_EXECUTOR_FENCE: "on"' in s
    assert 'JARVIS_REQUIRE_EXECUTOR_FENCE: "1"' in s
    assert "mkdir -p /tmp/jarvis-obs-audit" in s
    # prod compose already carried these; keep them pinned
    c = read("docker-compose.prod.yml")
    assert "AUDIT_DB_PATH=/app/data/audit_store.db" in c
    assert "JARVIS_REQUIRE_EXECUTOR_FENCE=1" in c


# --- A3: metrics token chain ------------------------------------------------
def test_metrics_token_deployment_surfaces():
    wf = read(".github/workflows/deployed-stack-verification.yml")
    assert wf.count("JARVIS_METRICS_TOKEN: ci-observability-scrape-token") == 2
    assert 'Authorization: Bearer ci-observability-scrape-token' in wf
    assert 'grep -q "^# HELP"' in wf
    assert "JARVIS_METRICS_TOKEN=${JARVIS_METRICS_TOKEN:-}" in read("docker-compose.prod.yml")
    assert "JARVIS_METRICS_TOKEN=" in read(".env.example")
    for cfg in ("infra/observability/prometheus.docker.yml",
                "infra/observability/prometheus.local.yml",
                "configs/observability/prometheus.yml"):
        s = read(cfg)
        assert "type: Bearer" in s and "credentials_file:" in s, cfg
    assert ".metrics_token:/etc/prometheus/metrics_token:ro" in read(
        "infra/observability/docker-compose.yml")
    assert ":/etc/prometheus/metrics_token:ro" in read(
        "docker-compose.observability.yml")


def _load_observability():
    """Load real src/gateway/observability.py with stubbed heavy deps."""
    import importlib.util
    import sys
    import types

    def mod(name, **attrs):
        m = types.ModuleType(name)
        for k, v in attrs.items():
            setattr(m, k, v)
        return m

    class HTTPException(Exception):
        def __init__(self, status_code=None, detail=None):
            self.status_code, self.detail = status_code, detail

    class Router:
        def __init__(self, **kw):
            pass

        def get(self, *a, **kw):
            return lambda f: f

    class Resp:
        def __init__(self, **kw):
            self.kw = kw

    stubs = {
        "fastapi": mod("fastapi", APIRouter=Router, Depends=lambda f: f,
                       HTTPException=HTTPException, Request=object,
                       Response=Resp,
                       status=types.SimpleNamespace(
                           HTTP_403_FORBIDDEN=403, HTTP_404_NOT_FOUND=404,
                           HTTP_200_OK=200, HTTP_503_SERVICE_UNAVAILABLE=503)),
        "fastapi.responses": mod("fastapi.responses", JSONResponse=Resp),
        "src": mod("src"), "src.gateway": mod("src.gateway"),
        "src.observability": mod("src.observability"),
        "src.observability.production": mod(
            "src.observability.production", PROMETHEUS_ENV="JARVIS_PROMETHEUS_METRICS",
            ProductionError=type("ProductionError", (Exception,), {}),
            check_subsystems=lambda: None, prometheus_enabled=lambda: True,
            prometheus_response=lambda: ("", "text/plain"),
            validate_production_config=lambda: None),
        "src.observability.alerts": mod("src.observability.alerts"),
        "src.observability.alerts.store": mod(
            "src.observability.alerts.store", AlertStore=object),
        "src.gateway.health": mod(
            "src.gateway.health",
            ProbeTimeout=type("ProbeTimeout", (Exception,), {}),
            _run_probe=lambda f, timeout=None: f(),
            _busy_response=lambda *a: Resp()),
        "src.gateway.display": mod(
            "src.gateway.display", decorate_alert=lambda x: x,
            decorate_finding=lambda x: x, severity_label=str,
            status_label=str, subsystem_label=str,
            subsystem_user_message=lambda *a: "", technical_detail=lambda x: {}),
        "src.gateway.policy": mod(
            "src.gateway.policy", require_admin_principal=lambda: None,
            require_human_principal=lambda: None),
    }
    saved = {k: sys.modules.get(k) for k in stubs}
    sys.modules.update(stubs)
    try:
        spec = importlib.util.spec_from_file_location(
            "src.gateway.observability", ROOT / "src/gateway/observability.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m, HTTPException
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


def test_metrics_authorize_no_wrong_right_token(monkeypatch):
    obs, HTTPException = _load_observability()

    class Req:
        def __init__(self, headers):
            self.headers = headers

    monkeypatch.delenv("JARVIS_METRICS_TOKEN", raising=False)
    try:
        obs._authorize_metrics(Req({}))
        raise AssertionError("no configured token must fail closed")
    except HTTPException as e:
        assert e.status_code == 403

    monkeypatch.setenv("JARVIS_METRICS_TOKEN", "s3cret-token-0123456789")
    for bad in ({}, {"authorization": "Bearer wrong"}):
        try:
            obs._authorize_metrics(Req(bad))
            raise AssertionError("bad token accepted: %r" % bad)
        except HTTPException as e:
            assert e.status_code == 403
    obs._authorize_metrics(Req({"authorization": "Bearer s3cret-token-0123456789"}))
    obs._authorize_metrics(Req({"x-jarvis-metrics-token": "s3cret-token-0123456789"}))


def test_verify_loop_scrape_sends_bearer(monkeypatch):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "obsloop", ROOT / "scripts/verify_observability_loop.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    seen = {}

    def fake_http_text(url, timeout=10.0, headers=None):
        seen["url"], seen["headers"] = url, headers
        return True, "# TYPE jarvis_up gauge\njarvis_up 1\n", "HTTP 200"

    monkeypatch.setattr(mod, "http_text", fake_http_text)
    monkeypatch.setenv("JARVIS_METRICS_TOKEN", "tok-123")
    ok, names, _ = mod.scrape_metric_names("http://127.0.0.1:8010")
    assert ok and "jarvis_up" in names
    assert seen["headers"] == {"Authorization": "Bearer tok-123"}
    monkeypatch.delenv("JARVIS_METRICS_TOKEN", raising=False)
    assert mod.metrics_headers() == {}
