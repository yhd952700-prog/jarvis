"""Dual-engine 286th batch A: desktop about-page
judgement sole authority is the TS core
(desktop.about)."""
import json

import pytest

import src.desktop.about as about
from src.desktop.about import collect_about


def _no_package(monkeypatch):
    def missing(_name):
        raise about.metadata.PackageNotFoundError("jarvis-ai-os")

    monkeypatch.setattr(about.metadata, "version", missing)
    about._GIT_CACHE.clear()


def test_build_info_file_identity_wins(tmp_path, monkeypatch):
    _no_package(monkeypatch)
    (tmp_path / "build-info.json").write_text(json.dumps({
        "commit": "abc123", "build_time": "2026-12-24T00:00:00Z",
        "branch": "main", "dirty": False,
        "backend_version": "2.0.1", "frontend": "idx-hash",
        "migration_revision": "r9", "runtime": "node24",
    }), encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(
        'version = "9.9.9"\n', encoding="utf-8")
    info = collect_about(tmp_path)
    assert info["version"] == "9.9.9"
    assert info["commit"] == "abc123"
    assert info["build_time"] == "2026-12-24T00:00:00Z"
    assert info["build_time_source"] == "build_info_file"
    assert info["backend_version"] == "2.0.1"
    assert info["branch"] == "main"
    assert info["dirty"] is False
    assert info["data_dir"] == str(tmp_path / "data")
    assert info["log_dir"] == str(tmp_path / "logs")


def test_build_time_fallback_chain(tmp_path, monkeypatch):
    _no_package(monkeypatch)
    # build-info without identity keys: build_time_utc still
    # feeds the _build_time chain head.
    (tmp_path / "build-info.json").write_text(
        json.dumps({"build_time_utc": "2026-01-01T00:00:00Z"}),
        encoding="utf-8")
    info = collect_about(tmp_path)
    assert info["build_time"] == "2026-01-01T00:00:00Z"
    assert info["build_time_source"] == "build_info_file"
    (tmp_path / "build-info.json").write_text(
        "not json", encoding="utf-8")
    ui2 = tmp_path / "ui2-workbench"
    ui2.mkdir()
    (ui2 / "index.html").write_text("<html/>", encoding="utf-8")
    info = collect_about(tmp_path)
    assert info["build_time_source"] == "ui2_workbench"
    assert info["build_time"]
    assert info["commit"] is None
    assert info["version"] is None
    assert info["backend_version"] is None


def test_unknown_when_nothing_present(tmp_path, monkeypatch):
    _no_package(monkeypatch)
    info = collect_about(tmp_path)
    assert info["build_time"] is None
    assert info["build_time_source"] == "unknown"
    assert info["commit"] is None
    assert info["app"] == about.APP_NAME
    assert info["python_version"]
    assert info["platform"]


def test_package_version_metadata_wins(tmp_path, monkeypatch):
    monkeypatch.setattr(
        about.metadata, "version", lambda _name: "3.2.1")
    about._GIT_CACHE.clear()
    (tmp_path / "pyproject.toml").write_text(
        'version = "9.9.9"\n', encoding="utf-8")
    info = collect_about(tmp_path)
    assert info["version"] == "3.2.1"
    assert info["backend_version"] == "3.2.1"
    assert info["build_time_source"] == "pyproject_mtime"


def test_git_fields_parse_and_cache(tmp_path, monkeypatch):
    _no_package(monkeypatch)
    (tmp_path / ".git").mkdir()
    calls = []

    class Done:
        stdout = "deadbeef\x1f2026-12-20T10:00:00+00:00\n"

    def fake_run(*args, **kwargs):
        calls.append(args)
        return Done()

    monkeypatch.setattr(about.subprocess, "run", fake_run)
    info = collect_about(tmp_path)
    assert info["commit"] == "deadbeef"
    assert info["build_time"] == "2026-12-20T10:00:00+00:00"
    assert info["build_time_source"] == "git_commit"
    collect_about(tmp_path)
    assert len(calls) == 1  # cache gate holds


def test_core_outage_fails_closed(tmp_path, monkeypatch):
    import src.dual_engine.desktop_about_judgement as contract

    def down():
        raise contract.DesktopAboutContractError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.DesktopAboutContractError):
        collect_about(tmp_path)
