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
