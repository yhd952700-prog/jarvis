"""health-next9 guards: profile flag must not gate package import.

Profile 2026-12-29 (isolated 19053, lazy routes): first stage
mark "进入 src.gateway 包" elapsed 1.96s, health 200 at 17.0s,
ready 12.93s. Between T0 (startup_profile import) and that
first mark sat enable_from_env() -> env_parse.env_flag ->
bool_value sidecar judgement (isolated env_flag call 2.44s
wall under load): a diagnostic print flag spawning/waiting on
the dual-engine sidecar before uvicorn even imports. Same
precedent as _lazy_routes_enabled in main.py: read the env
directly with the documented exact word table
(1/true/yes/on), fail-closed default off -- shadow/garbage
spellings read OFF, never on. The executor fence and auth
core stay synchronous (guard-pinned by next8/next3).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE = (ROOT / "src/gateway/startup_profile.py").read_text(
    encoding="utf-8")


def _enable_body() -> str:
    return PROFILE.split("def enable_from_env", 1)[1].split(
        "\ndef ", 1)[0]


def test_enable_from_env_no_sidecar_judgement():
    body = _enable_body()
    assert "env_flag(" not in body
    assert "env_parse import" not in body
    assert "bool_value import" not in body
    assert "os.environ.get(" in body
    assert '"JARVIS_STARTUP_PROFILE"' in body


def test_enable_from_env_exact_table_fail_closed(monkeypatch):
    from src.gateway import startup_profile as sp

    for value in ("1", "true", "TRUE", " yes ", "on"):
        sp._ENABLED = False
        monkeypatch.setenv("JARVIS_STARTUP_PROFILE", value)
        sp.enable_from_env()
        assert sp.enabled() is True, value
    for value in ("0", "false", "off", "disabled", "garbage",
                  "true\u200b", "ｔｒｕｅ", ""):
        sp._ENABLED = False
        monkeypatch.setenv("JARVIS_STARTUP_PROFILE", value)
        sp.enable_from_env()
        assert sp.enabled() is False, value
    sp._ENABLED = False
    monkeypatch.delenv("JARVIS_STARTUP_PROFILE", raising=False)
    sp.enable_from_env()
    assert sp.enabled() is False


def test_package_import_still_enables_profile():
    init = (ROOT / "src/gateway/__init__.py").read_text(
        encoding="utf-8")
    assert "enable_from_env()" in init
    main = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")
    assert "attach_default_executor_fence()" in main
    assert "jarvis-lazy-fence" not in main
