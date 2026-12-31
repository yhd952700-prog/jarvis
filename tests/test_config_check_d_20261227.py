"""config-check-d guards: residual config shapes fail-closed."""
import pytest

from src.common.env_file import parse_env_line, parse_env_text
from src.computer.terminal.config import TerminalConfig
from src.config_manager import ConfigManager
from src.kernels.retention.config import RetentionConfig, RetentionMode


def _cm(final):
    cm = object.__new__(ConfigManager)
    cm._final_config = final
    return cm


def test_tampered_final_config_never_crashes_or_substring_matches():
    for final in ("ai_provider_type", ["x"], None, 123):
        cm = _cm(final)
        assert cm.get("ai_provider_type") is None
        assert ("ai_provider_type" in cm) is False
        assert cm.get_all() == {}


def test_get_and_get_all_return_judged_copies():
    cm = _cm({"a": {"n": [1]}})

    class Evil:
        def __deepcopy__(self, memo):
            raise RuntimeError("SECRETXYZ")

    cm._final_config["evil"] = Evil()
    got = cm.get("a")
    got["n"].append(99)
    assert cm._final_config["a"] == {"n": [1]}
    assert cm.get_all() == {"a": {"n": [1]}}
    assert cm.get("evil") is None


def test_env_parse_judged_bounds_and_types():
    assert parse_env_text(None) == {}
    assert parse_env_text(123) == {}
    assert parse_env_line(["SECRETXYZ"]) is None
    assert parse_env_text("K=" + "x" * 2_000_000) == {}
    assert parse_env_line("K=" + "x" * 100_000) is None
    assert parse_env_text("A=1\nB=2\n") == {"A": "1", "B": "2"}


def test_terminal_backend_never_echoes_garbage():
    with pytest.raises(ValueError) as exc:
        TerminalConfig(backend=["SECRETXYZ"])
    assert "SECRETXYZ" not in str(exc.value)


def test_retention_config_direct_construction_judged():
    assert RetentionConfig(mode="DELETE_AFTER_DAYS").mode is RetentionMode.NO_DELETE
    assert RetentionConfig(mode=None).as_dict()["mode"] == "NO_DELETE"
    assert RetentionConfig(
        protect_immutable_originals="false").protect_immutable_originals is True
    assert RetentionConfig(delete_after_days=-5).delete_after_days is None
    assert RetentionConfig(
        mode=RetentionMode.DELETE_AFTER_DAYS,
        delete_after_days=30).delete_after_days == 30
    cfg = RetentionConfig(cold_storage_root=["SECRETXYZ"], note="x" * 100_000)
    assert "SECRETXYZ" not in str(cfg.as_dict())
    assert len(cfg.note) <= 512


def test_json_config_duplicate_keys_and_unbounded_rejected(tmp_path, monkeypatch):
    import src.config_manager as mod

    (tmp_path / "a.json").write_text('{"x": 1, "x": 2}', encoding="utf-8")
    (tmp_path / "b.json").write_text(
        '{"y": "' + "z" * 2_000_000 + '"}', encoding="utf-8")
    (tmp_path / "c.json").write_text('{"ok": true}', encoding="utf-8")
    cm = object.__new__(ConfigManager)
    cm._file_configs = {}
    monkeypatch.setattr(mod, "CONFIG_DIR", tmp_path)
    cm._load_config_files()
    assert cm._file_configs == {"c": {"ok": True}}
