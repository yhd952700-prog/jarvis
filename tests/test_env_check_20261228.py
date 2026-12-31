"""env-check: whitespace shadow, shadow numerals, garbage defaults,
shadow env-file keys, garbage-prefix hiding, multiline line face."""
import pytest
from src.common.env_compat import get_env, resolve_config_key, legacy_env_name
from src.common.env_parse import (env_int, env_float, env_hour, env_flag,
    env_str, env_interval_seconds, env_failfast_int, env_clamped_float)
from src.common.env_file import parse_env_text, parse_env_line

def test_whitespace_new_does_not_shadow_legacy(monkeypatch):
    monkeypatch.setenv("JARVIS_X", " "); monkeypatch.setenv("LIUHAO_X", "real")
    assert get_env("JARVIS_X") == "real"
    monkeypatch.setenv("JARVIS_X", "\u00a0")
    assert get_env("JARVIS_X") == "real"
    monkeypatch.setenv("JARVIS_X", "x" * 200000)
    assert get_env("JARVIS_X") == "real"
    assert get_env(" JARVIS_X ") is None
    assert get_env("ＪＡＲＶＩＳ_X") is None
    with pytest.raises(ValueError):
        legacy_env_name(" JARVIS_X ")
    assert resolve_config_key({"jarvis.foo": "new", "liuhao.foo": "old"},
                              " jarvis.foo ") == "new"

def test_shadow_numerals_rejected(monkeypatch):
    for raw in ("１２", "1_000", "١٢", "+12", "012", "\u00a012"):
        monkeypatch.setenv("JARVIS_NUM", raw)
        assert env_int("JARVIS_NUM", 7) == 7, raw
    monkeypatch.setenv("JARVIS_NUM", "12"); assert env_int("JARVIS_NUM", 7) == 12
    monkeypatch.setenv("JARVIS_NUM", "-3"); assert env_int("JARVIS_NUM", 7) == -3
    monkeypatch.setenv("JARVIS_NUM", "0"); assert env_int("JARVIS_NUM", 7) == 0
    monkeypatch.setenv("JARVIS_H", "２３"); assert env_hour("JARVIS_H", 5) == 5
    monkeypatch.setenv("JARVIS_F", "-0.0")
    assert str(env_float("JARVIS_F", 1.0)) == "0.0"
    monkeypatch.setenv("JARVIS_F", "１.５"); assert env_float("JARVIS_F", 1.0) == 1.0

def test_garbage_defaults_and_bounds(monkeypatch):
    monkeypatch.delenv("JARVIS_NOPE", raising=False)
    assert env_int("JARVIS_NOPE", 10**400) == 0
    with pytest.raises(ValueError):
        env_interval_seconds("JARVIS_NOPE", 1, 10)
    with pytest.raises(ValueError):
        env_failfast_int("JARVIS_NOPE", 1, 10)
    with pytest.raises(ValueError):
        env_failfast_int("JARVIS_NOPE", 99, 1, maximum=10)
    assert env_clamped_float("JARVIS_NOPE", 1, 10) == 10.0
    assert env_flag("A=B", True) is False

def test_env_str_bidi_and_shadow_name(monkeypatch):
    monkeypatch.setenv("JARVIS_S", "a\u202eb")
    assert env_str("JARVIS_S", "d") == "d"
    monkeypatch.setenv("JARVIS_S", " ok ")
    assert env_str("JARVIS_S", "d") == "ok"
    assert env_str(" JARVIS_S ", "d") == "d"

def test_env_file_shadow_keys_and_case_duplicate():
    out = parse_env_text(
        "JARVIS_X=1\nＪＡＲＶＩＳ_X=2\n.JARVIS_X=3\nJARVIS_X,=4\n"
        "jarvis_x=5\nKEY-NAME=v\nKEY.NAME=w\nA=hello\u202eworld\n")
    assert out == {"JARVIS_X": "1", "KEY-NAME": "v", "KEY.NAME": "w"}

def test_env_file_garbage_prefix_and_multiline_line():
    text = "\n".join(f"K{i}=v" for i in range(10001)) + "\nREAL=1\n"
    out = parse_env_text(text)
    assert out.get("REAL") == "1" or len(out) == 10000
    # garbage rows before real rows must not hide them within scan cap
    text2 = "\n".join(f".BAD{i}=v" for i in range(5000)) + "\nREAL=1\n"
    assert parse_env_text(text2) == {"REAL": "1"}
    assert parse_env_line("A=1\nB=2") is None
    assert parse_env_line("A=1") == ("A", "1")
