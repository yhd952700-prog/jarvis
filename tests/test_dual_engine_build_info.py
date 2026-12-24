"""Dual-engine 247A: build-info judgement TS sole authority."""
from __future__ import annotations

import json

import pytest

from src import build_info as mod
from src.dual_engine.build_info_judgement import build_request


def test_contract_shape():
    request = build_request("build_info", "global_legacy",
                            {"phase": "select_file"})
    assert request["method"] == "build_info"
    assert request["space_id"] == "global_legacy"


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.setattr(mod, "_CACHE", None)
    for name in ("JARVIS_BUILD_INFO_FILE", "JARVIS_BUILD_COMMIT",
                 "JARVIS_BUILD_TIME", "JARVIS_BUILD_VERSION",
                 "JARVIS_BUILD_BRANCH", "JARVIS_BUILD_INFO_NO_GIT"):
        monkeypatch.delenv(name, raising=False)
    yield
    mod._CACHE = None


def test_file_source_and_mismatch(monkeypatch, tmp_path):
    payload = {"version": "0.0.1", "commit": "abc123",
               "build_time": "2026-12-23T00:00:00Z", "branch": "main",
               "dirty": False, "extra": "dropped"}
    path = tmp_path / "build-info.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setenv("JARVIS_BUILD_INFO_FILE", f"  {path}  ")
    info = mod.build_info()
    assert info["source"] == "build_info_file"
    assert info["commit"] == "abc123"
    assert info["version"] == mod.APP_VERSION
    assert info["version_mismatch"] == "0.0.1"
    assert "extra" not in info
    # Cached: second call does not re-read.
    path.write_text("{}", encoding="utf-8")
    assert mod.build_info()["commit"] == "abc123"
    refreshed = mod.build_info(refresh=True)
    assert refreshed["source"] != "build_info_file"


def test_env_source_strip_or_none(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_BUILD_INFO_FILE",
                       str(tmp_path / "missing.json"))
    monkeypatch.setenv("JARVIS_BUILD_COMMIT", "  deadbeef  ")
    monkeypatch.setenv("JARVIS_BUILD_TIME", "   ")
    monkeypatch.setenv("JARVIS_BUILD_BRANCH", "  dev ")
    info = mod.build_info()
    assert info["source"] == "environment"
    assert info["commit"] == "deadbeef"
    assert info["build_time"] is None
    assert info["branch"] == "dev"
    assert info["version_mismatch"] is None


def test_unknown_and_line(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_BUILD_INFO_FILE",
                       str(tmp_path / "missing.json"))
    monkeypatch.setenv("JARVIS_BUILD_INFO_NO_GIT", "1")
    info = mod.build_info()
    assert info["source"] == "unknown"
    assert info["commit"] is None
    line = mod.build_info_line()
    assert f"version={mod.APP_VERSION}" in line
    assert "commit=unknown" in line
    assert "build_source=unknown" in line


def test_git_source_and_branch(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_BUILD_INFO_FILE",
                       str(tmp_path / "missing.json"))
    root = tmp_path / "app"
    (root / ".git").mkdir(parents=True)
    (root / ".git" / "HEAD").write_text(
        "ref: refs/heads/feature/x\n", encoding="utf-8")
    monkeypatch.setattr(mod, "_app_root", lambda: root)
    commit = "a" * 40

    class Proc:
        returncode = 0
        stdout = f"{commit}\x1f2026-12-23T01:02:03+00:00\n"

    monkeypatch.setattr(mod.subprocess, "run",
                        lambda *a, **k: Proc())
    info = mod.build_info()
    assert info["source"] == "git_checkout"
    assert info["commit"] == commit
    assert info["branch"] == "feature/x"
    assert info["build_time"] == "2026-12-23T01:02:03+00:00"
