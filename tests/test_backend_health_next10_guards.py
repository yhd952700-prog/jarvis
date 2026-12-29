"""health-next10 guards: port auto-switch flag must not gate bind.

Probe 2026-12-29 (isolated 19053, lazy routes): health 29.3s,
ready 24.50s, entry-import -> main segment 6.83s.
port_auto_switch_enabled() went through env_flag ->
bool_value sidecar judgement; isolated env_flag call measured
9.92s wall under load~10. A documented ``=0`` off-switch for
port stepping was spawning/waiting on the dual-engine sidecar
before the port was even probed. Same precedent as
_lazy_routes_enabled / startup_profile enable_from_env: read
the env directly. Default ON (env_flag default=True): only
the exact off word table (0/false/no/off/disabled) disables;
unset/empty/garbage/shadow spellings stay ON, never off.
Executor fence and auth core stay synchronous.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "src/gateway/__main__.py").read_text(encoding="utf-8")


def _body() -> str:
    return MAIN.split("def port_auto_switch_enabled", 1)[1].split(
        "\ndef ", 1)[0]


def test_port_auto_switch_no_sidecar_judgement():
    body = _body()
    assert "env_flag(" not in body
    assert "env_parse import" not in body
    assert "bool_value import" not in body
    assert "os.environ.get(" in body
    assert "PORT_AUTO_SWITCH_ENV" in body


def test_port_auto_switch_exact_off_table_default_on(monkeypatch):
    from src.gateway.__main__ import port_auto_switch_enabled

    for value in ("0", "false", "FALSE", " no ", "off", "disabled"):
        monkeypatch.setenv("JARVIS_PORT_AUTO_SWITCH", value)
        assert port_auto_switch_enabled() is False, value
    for value in ("1", "true", "yes", "on", "", "garbage",
                  "false\u200b", "ｆａｌｓｅ"):
        monkeypatch.setenv("JARVIS_PORT_AUTO_SWITCH", value)
        assert port_auto_switch_enabled() is True, value
    monkeypatch.delenv("JARVIS_PORT_AUTO_SWITCH", raising=False)
    assert port_auto_switch_enabled() is True


def test_fence_still_synchronous():
    main = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")
    assert "attach_default_executor_fence()" in main
    assert "jarvis-lazy-fence" not in main
