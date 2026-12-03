"""改名兼容层测试：新名优先、旧名回退（旧名 → 新名）。

位置说明：tests/ 不属改名工人 A 的分片，故测试放在 src/common/ 内，
用显式路径运行（pyproject 的 testpaths 只含 tests/）：

    TMPDIR=/tmp ~/workspace/recovery/venv-v6/bin/python -m pytest \\
        src/common/test_env_compat.py -v

注意：本文件**不得**出现旧名的任何字面量（旧前缀/旧目录名/旧盘符路径
一律从 ``common.env_compat`` 的常量与 helper 取），否则机械改名脚本会
把它们改写成新名，测试的“旧名回退”断言就失去意义。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest  # noqa: E402

from common.env_compat import (  # noqa: E402
    LEGACY_CONFIG_PREFIX,
    LEGACY_ENV_PREFIX,
    LEGACY_POSIX_DATA_SUBDIR,
    NEW_CONFIG_PREFIX,
    NEW_ENV_PREFIX,
    get_env,
    legacy_config_key,
    legacy_env_name,
    legacy_live_data_dir,
    legacy_live_install_dir,
    live_data_dirs,
    live_install_dirs,
    platform_data_dir,
    resolve_config_key,
)

NEW_FOO = NEW_ENV_PREFIX + "FOO"
LEGACY_FOO = LEGACY_ENV_PREFIX + "FOO"
NEW_DATA_DIR = NEW_ENV_PREFIX + "DATA_DIR"
LEGACY_DATA_DIR = LEGACY_ENV_PREFIX + "DATA_DIR"


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for name in (NEW_DATA_DIR, LEGACY_DATA_DIR, NEW_FOO, LEGACY_FOO):
        monkeypatch.delenv(name, raising=False)


def test_new_env_name_preferred_over_legacy(monkeypatch):
    monkeypatch.setenv(NEW_FOO, "new")
    monkeypatch.setenv(LEGACY_FOO, "old")
    assert get_env(NEW_FOO) == "new"


def test_legacy_env_name_fallback_when_new_unset(monkeypatch):
    monkeypatch.setenv(LEGACY_FOO, "old")
    assert get_env(NEW_FOO) == "old"


def test_new_env_name_alone(monkeypatch):
    monkeypatch.setenv(NEW_FOO, "new")
    assert get_env(NEW_FOO) == "new"


def test_legacy_data_dir_env_fallback(monkeypatch, tmp_path):
    monkeypatch.setenv(LEGACY_DATA_DIR, str(tmp_path))
    assert platform_data_dir() == tmp_path.resolve()


def test_new_data_dir_env_preferred(monkeypatch, tmp_path):
    new_dir = tmp_path / "new"
    old_dir = tmp_path / "old"
    new_dir.mkdir()
    old_dir.mkdir()
    monkeypatch.setenv(NEW_DATA_DIR, str(new_dir))
    monkeypatch.setenv(LEGACY_DATA_DIR, str(old_dir))
    assert platform_data_dir() == new_dir.resolve()


def test_platform_data_dir_falls_back_to_legacy_dir(monkeypatch, tmp_path):
    """新目录不存在、旧目录存在时用旧目录（不丢数据）。"""
    fake_home = tmp_path / "home"
    legacy_dir = fake_home / ".local" / "share" / LEGACY_POSIX_DATA_SUBDIR
    legacy_dir.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    # os.name 在 Linux 上为 posix；new 目录不存在，legacy 存在 → 用旧目录。
    assert platform_data_dir() == legacy_dir.resolve()


def test_platform_data_dir_prefers_new_dir_when_both_exist(
    monkeypatch, tmp_path
):
    from common.env_compat import NEW_POSIX_DATA_SUBDIR

    fake_home = tmp_path / "home"
    new_dir = fake_home / ".local" / "share" / NEW_POSIX_DATA_SUBDIR
    legacy_dir = fake_home / ".local" / "share" / LEGACY_POSIX_DATA_SUBDIR
    new_dir.mkdir(parents=True)
    legacy_dir.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    assert platform_data_dir() == new_dir.resolve()


def test_config_key_new_preferred_and_legacy_fallback():
    new_key = NEW_CONFIG_PREFIX + "foo"
    legacy_key = LEGACY_CONFIG_PREFIX + "foo"
    mapping = {new_key: "new", legacy_key: "old"}
    assert resolve_config_key(mapping, new_key) == "new"
    assert resolve_config_key({legacy_key: "old"}, new_key) == "old"
    assert resolve_config_key({}, new_key, "dflt") == "dflt"
    assert legacy_config_key(new_key) == legacy_key
    assert legacy_env_name(NEW_FOO) == LEGACY_FOO


def test_live_dirs_cover_both_new_and_legacy():
    new_data, legacy_data = live_data_dirs()
    new_install, legacy_install = live_install_dirs()
    assert new_data in live_data_dirs()
    assert legacy_data in live_data_dirs()
    assert new_install in live_install_dirs()
    assert legacy_install in live_install_dirs()
    assert legacy_live_data_dir() == legacy_data
    assert legacy_live_install_dir() == legacy_install
    assert new_data != legacy_data
    assert new_install != legacy_install
