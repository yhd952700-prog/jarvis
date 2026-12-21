"""Public-CI slice B regressions (2026-12-21).

Mirror-liveness run 50611568995 and deployed-stack run 50614740055, both on
public head 5ba4ac04. Each test pins one root cause:

* observability-loop L3: the Prometheus credentials file was chmod 0600
  (host uid) while the container runs as nobody -> "unable to read
  authorization credentials", L4-L6 cascading.
* deployed-product-closure: login bodies used ``password`` where
  LoginRequest requires ``secret`` (422, not fail-closed evidence), and the
  CRITICAL-posture check ran unauthenticated against an endpoint that
  requires a human principal (401 by design). Superseded 2026-12-21
  (run 50857039785): the register/login routes were deleted by design
  (legacy batch1+2), so the closure now pins the deleted surface as
  404 and takes its session token from the loopback local session.
* bootstrap eligibility: the running gateway's IdentityManager singleton
  never re-read the registry store, so a human registered by the documented
  operator CLI in another process stayed invisible until restart.
* mirror-liveness workflow: bash -e killed the step before rc capture.
"""
import importlib.util
import os
import pathlib
import stat

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_mirror_workflow_captures_probe_rc_under_bash_e():
    s = (ROOT / ".github/workflows/mirror-liveness.yml").read_text(encoding="utf-8")
    assert "|| rc=$?" in s
    assert "rc=0" in s


def test_observability_token_file_readable_by_prometheus_container(tmp_path, monkeypatch):
    mod = _load("obsloop_b", "scripts/verify_observability_loop.py")
    compose = tmp_path / "docker-compose.yml"
    compose.write_text("services: {}\n", encoding="utf-8")
    monkeypatch.setattr(mod, "COMPOSE_FILE", str(compose))
    monkeypatch.setenv("JARVIS_METRICS_TOKEN", "ci-scrape-token")

    class _Proc:
        returncode = 0

    monkeypatch.setattr(mod.subprocess, "run", lambda *a, **kw: _Proc())
    assert mod.run_compose() is True
    token_file = tmp_path / ".metrics_token"
    mode = stat.S_IMODE(os.stat(token_file).st_mode)
    # Prometheus runs as nobody (65534): owner-only 0600 is unreadable there.
    assert mode & 0o444 == 0o444, oct(mode)


def test_closure_pins_deleted_login_surface_and_local_session():
    s = (ROOT / "scripts/verify_deployed_product_closure.py").read_text(encoding="utf-8")
    # Deleted register/login surface is asserted 404, never driven as a
    # session path; the only token source is the loopback local session.
    assert '"/v1/auth/local-session"' in s
    assert '"Origin": BASE_URL' in s
    assert "login_eligible_humans" not in s
    assert "login_http" not in s


def test_closure_fail_closed_checks_deleted_surface(monkeypatch):
    mod = _load("closure_fc", "scripts/verify_deployed_product_closure.py")
    routes = {("GET", "/v1/auth/config"): (404, {"detail": "Not Found"}),
              ("POST", "/v1/auth/login"): (404, {"detail": "Not Found"}),
              ("GET", "/v1/policy/enforcement"): (401, {"detail": "unauthorized"})}
    monkeypatch.setattr(mod, "http_json",
                        lambda method, path, **kw: routes[(method, path)])
    rep = mod.Report()
    assert mod.assert_fail_closed_before_bootstrap(rep, "pw") is True
    assert not rep.failed
    # A resurrected password login must turn the gate red again.
    routes[("POST", "/v1/auth/login")] = (200, {"access_token": "x"})
    rep2 = mod.Report()
    assert mod.assert_fail_closed_before_bootstrap(rep2, "pw") is False
    assert rep2.failed


def test_closure_posture_check_uses_local_session_token(monkeypatch):
    mod = _load("closure_b", "scripts/verify_deployed_product_closure.py")
    seen = {}

    def fake_http_json(method, path, token=None, body=None, timeout=30.0,
                       headers=None):
        seen.update(method=method, path=path, token=token)
        return 200, {"spec": "CRITICAL", "enabled": True,
                     "enforced_actions": ["kernel.action"], "config_error": None}

    monkeypatch.setattr(mod, "http_json", fake_http_json)
    rep = mod.Report()
    assert mod.assert_posture(rep, "session-token") is True
    assert seen == {"method": "GET", "path": "/v1/policy/enforcement",
                    "token": "session-token"}
    # And main() must run it after the local session, not before bootstrap.
    src = (ROOT / "scripts/verify_deployed_product_closure.py").read_text(encoding="utf-8")
    assert src.index("local session returns a JWT") < src.index("assert_posture(rep, token)")


def test_external_registry_write_visible_without_restart(tmp_path, monkeypatch):
    """Operator CLI (another process) registers a human; the already-running
    gateway's manager must see them on next read, same singleton object."""
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_DB", str(tmp_path / "human.sqlite3"))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY",
                       "test-integrity-key-0123456789")
    monkeypatch.delenv("JARVIS_HUMAN_IDENTITIES_BACKEND", raising=False)
    monkeypatch.delenv("JARVIS_HUMAN_IDENTITIES_FILE", raising=False)

    from src.kernels import identity as identity_module
    from src.kernels.identity import get_identity_manager, is_human_identity
    from src.kernels.identity._persistence import resolve_human_identity_store

    manager = get_identity_manager()
    assert manager.get_identity_by_principal("deploy-closure-operator") is None

    # External writer: direct store upsert, bypassing the manager entirely
    # (what scripts/register_human_identity.py does in its own process).
    store = resolve_human_identity_store()
    assert store.upsert({
        "principal": "deploy-closure-operator",
        "display_name": "Deploy Closure Operator",
        "permissions": ["admin"],
        "scope": "L0",
        "registered_at": "2026-12-21T00:00:00+00:00",
        "source": "cli",
    })

    again = get_identity_manager()
    assert again is manager  # merge-refresh, not a rebuild
    ident = again.get_identity_by_principal("deploy-closure-operator")
    assert ident is not None and is_human_identity(ident)
    root = again.account_root()
    assert root is not None and root.principal == "deploy-closure-operator"
    assert identity_module._global_manager is manager
