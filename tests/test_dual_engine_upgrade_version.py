"""Upgrade-version judgement sole authority is the TS core
(dual256 A): src/upgrade/versioning.py judges through
sidecar/src/upgrade-version-judgement.ts via the resident
test transport injected in conftest; only typed facts cross
IPC and a core outage fails closed.
"""
from __future__ import annotations

import pytest

import src.dual_engine.upgrade_version_judgement as contract
from src.upgrade.errors import VersionReadError
from src.upgrade.versioning import (
    is_newer,
    parse_version,
    read_current_version,
)


def _write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_parse_and_is_newer():
    assert str(parse_version(" 1.2.3 ")) == "1.2.3"
    assert is_newer("0.1.2.1", "0.1.2") is True
    assert is_newer("0.1.2", "0.1.2.1") is False
    with pytest.raises(VersionReadError):
        parse_version("not-a-version!!")
    with pytest.raises(VersionReadError):
        is_newer("bad!!", "also-bad!!")


def test_source_priority_and_validation(tmp_path):
    _write(tmp_path, "pyproject.toml",
           '[project]\nname = "x"\nversion = "9.9.9"\n')
    _write(tmp_path, "JARVIS_RELEASE.json", '{"version": "8.8.8"}')
    assert read_current_version(tmp_path) == ("9.9.9", "pyproject.toml")
    _write(tmp_path, "src/version.py", 'APP_VERSION = "1.0.0"\n')
    assert read_current_version(tmp_path) == ("1.0.0", "src/version.py")
    # Invalid src version refuses; it never falls through.
    _write(tmp_path, "src/version.py", 'APP_VERSION = "bad!!"\n')
    with pytest.raises(VersionReadError):
        read_current_version(tmp_path)


def test_release_marker_fallback(tmp_path):
    _write(tmp_path, "JARVIS_RELEASE.json", '{"version": " 2.0.0 "}')
    assert read_current_version(tmp_path) == (
        "2.0.0", "JARVIS_RELEASE.json")


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        parse_version("1.0.0")
    with pytest.raises(contract.SidecarUnavailableError):
        read_current_version(tmp_path)
