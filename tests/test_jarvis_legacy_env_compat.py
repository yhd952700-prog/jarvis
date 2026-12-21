"""Rename compat tests: old LIUHAO_* / liuhao.* names still readable, new JARVIS_* wins.

Contract under test (owner: worker A, ``src/common/env_compat.py``):
new name preferred, old name falls back. This file lives in worker C's
shard (tests/) and tests that contract from the outside; the layer itself
is NOT re-implemented here.

If worker A's layer has not landed yet, the whole module skips with a
clear reason instead of failing collection (``pytest.importorskip``).
If the layer is present, every test below runs for real.
"""

import pytest

env_compat = pytest.importorskip(
    "src.common.env_compat",
    reason="worker A compat layer (src/common/env_compat.py) not yet landed",
)

get_env = env_compat.get_env
resolve_config_key = env_compat.resolve_config_key
platform_data_dir = env_compat.platform_data_dir
legacy_env_name = env_compat.legacy_env_name
new_env_name = env_compat.new_env_name
live_data_dirs = env_compat.live_data_dirs
live_install_dirs = env_compat.live_install_dirs


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for name in (
        "JARVIS_DATA_DIR",
        "LIUHAO_DATA_DIR",
        "JARVIS_FOO",
        "LIUHAO_FOO",
        "JARVIS_DEMO_SEED",
        "LIUHAO_DEMO_SEED",
    ):
        monkeypatch.delenv(name, raising=False)


def test_new_env_name_preferred_over_legacy(monkeypatch):
    monkeypatch.setenv("JARVIS_FOO", "new")
    monkeypatch.setenv("LIUHAO_FOO", "old")
    assert get_env("JARVIS_FOO") == "new"


def test_legacy_env_name_fallback_when_new_unset(monkeypatch):
    monkeypatch.setenv("LIUHAO_FOO", "old")
    assert get_env("JARVIS_FOO") == "old"


def test_new_env_name_alone(monkeypatch):
    monkeypatch.setenv("JARVIS_FOO", "new")
    assert get_env("JARVIS_FOO") == "new"


def test_empty_new_env_name_falls_back_to_legacy(monkeypatch):
    monkeypatch.setenv("JARVIS_FOO", "")
    monkeypatch.setenv("LIUHAO_FOO", "old")
    assert get_env("JARVIS_FOO") == "old"


def test_neither_name_returns_default(monkeypatch):
    assert get_env("JARVIS_FOO") is None
    assert get_env("JARVIS_FOO", "dflt") == "dflt"


def test_legacy_demo_seed_still_readable(monkeypatch):
    monkeypatch.setenv("LIUHAO_DEMO_SEED", "1")
    assert get_env("JARVIS_DEMO_SEED") == "1"


def test_env_name_mapping_round_trip():
    assert legacy_env_name("JARVIS_DATA_DIR") == "LIUHAO_DATA_DIR"
    assert new_env_name("LIUHAO_DATA_DIR") == "JARVIS_DATA_DIR"
    assert legacy_env_name("JARVIS_DEMO_SEED") == "LIUHAO_DEMO_SEED"
    assert new_env_name("LIUHAO_DEMO_SEED") == "JARVIS_DEMO_SEED"


def test_config_key_new_preferred_over_legacy():
    mapping = {"jarvis.foo": "new", "liuhao.foo": "old"}
    assert resolve_config_key(mapping, "jarvis.foo") == "new"


def test_config_key_legacy_fallback():
    mapping = {"liuhao.foo": "old"}
    assert resolve_config_key(mapping, "jarvis.foo") == "old"


def test_config_key_neither_returns_default():
    assert resolve_config_key({}, "jarvis.foo") is None
    assert resolve_config_key({}, "jarvis.foo", "dflt") == "dflt"


def test_platform_data_dir_new_env_preferred(monkeypatch, tmp_path):
    new_dir = tmp_path / "new"
    old_dir = tmp_path / "old"
    new_dir.mkdir()
    old_dir.mkdir()
    monkeypatch.setenv("JARVIS_DATA_DIR", str(new_dir))
    monkeypatch.setenv("LIUHAO_DATA_DIR", str(old_dir))
    assert platform_data_dir() == new_dir.resolve()


def test_platform_data_dir_legacy_env_fallback(monkeypatch, tmp_path):
    monkeypatch.setenv("LIUHAO_DATA_DIR", str(tmp_path))
    assert platform_data_dir() == tmp_path.resolve()


def test_live_dirs_cover_both_names():
    data = [str(p) for p in live_data_dirs()]
    assert any("JarvisData" in p for p in data)
    assert any("LiuHaoData" in p for p in data)
    install = [str(p) for p in live_install_dirs()]
    assert any(p.endswith("Jarvis") for p in install)
    assert any(p.endswith("LiuHao") for p in install)


def test_platform_data_dir_falls_back_to_legacy_dir(monkeypatch, tmp_path):
    """新目录不存在、旧目录存在时用旧目录（不丢数据）。

    Merged from src/common/test_env_compat.py (orphan cleanup 2026-12-19):
    the other seven tests there duplicated this file; these two POSIX
    directory-fallback cases were the unique coverage.
    """
    fake_home = tmp_path / "home"
    legacy_dir = fake_home / ".local" / "share" / env_compat.LEGACY_POSIX_DATA_SUBDIR
    legacy_dir.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.delenv("JARVIS_DATA_DIR", raising=False)
    monkeypatch.delenv("LIUHAO_DATA_DIR", raising=False)
    assert platform_data_dir() == legacy_dir.resolve()


def test_platform_data_dir_prefers_new_dir_when_both_exist(monkeypatch, tmp_path):
    fake_home = tmp_path / "home"
    new_dir = fake_home / ".local" / "share" / env_compat.NEW_POSIX_DATA_SUBDIR
    legacy_dir = fake_home / ".local" / "share" / env_compat.LEGACY_POSIX_DATA_SUBDIR
    new_dir.mkdir(parents=True)
    legacy_dir.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.delenv("JARVIS_DATA_DIR", raising=False)
    monkeypatch.delenv("LIUHAO_DATA_DIR", raising=False)
    assert platform_data_dir() == new_dir.resolve()
