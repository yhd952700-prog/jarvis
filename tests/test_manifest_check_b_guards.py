"""manifest-check-b guards: install/startup manifest shape judgement."""
import json

import pytest

from src.common.install_manifest import (
    InstallManifestError,
    build_install_manifest,
    load_install_manifest,
    manifest_digest,
    short_sha,
    verify_install_hashes,
)
from src.common.install_manifest import _check_relpath
from src.common.startup_manifest import StartupThread, startup_thread

SHA = "a" * 64


def test_relpath_rejects_dot_and_empty_segments():
    for bad in ["..", ".", "./a.txt", "a//b.txt", "a/./b.txt", "a.txt/", " a.txt", "a.txt ", "a/../b", "/a.txt", "C:a.txt", ["a.txt"], "", None]:
        with pytest.raises(InstallManifestError):
            _check_relpath(bad, context="x")
    assert _check_relpath("a/b.txt", context="x") == "a/b.txt"
    assert _check_relpath("a\\b.txt", context="x") == "a/b.txt"


def test_build_rejects_garbage_before_hashing(tmp_path):
    (tmp_path / "a.txt").write_text("hi")
    for required, version in [("a.txt", "1"), ([], "1"), (["a.txt", "a.txt"], "1"), (["../a.txt"], "1"), (["a.txt"], ["1"]), (["a.txt"], ""), (["a.txt"], None), ([["a.txt"]], "1")]:
        with pytest.raises(InstallManifestError):
            build_install_manifest(tmp_path, required, version)


def test_verify_bare_string_and_empty_not_complete(tmp_path):
    result = verify_install_hashes(tmp_path, "a.txt")
    assert result["complete"] is False and result["entries"] == []
    result = verify_install_hashes(tmp_path, [])
    assert result["complete"] is False
    result = verify_install_hashes(tmp_path, ["../outside.txt"])
    assert result["complete"] is False and result["entries"] == []


def test_digest_and_short_sha_judged():
    with pytest.raises(InstallManifestError):
        manifest_digest([{"path": ["a"], "sha256": SHA, "size": 1}])
    with pytest.raises(InstallManifestError):
        manifest_digest([{"path": "a.txt", "sha256": "x" * 64, "size": 1}])
    with pytest.raises(InstallManifestError):
        manifest_digest([{"path": "a.txt", "sha256": SHA, "size": True}])
    with pytest.raises(InstallManifestError):
        manifest_digest("abc")
    assert len(manifest_digest([{"path": "a.txt", "sha256": SHA, "size": 1}])) == 64
    assert short_sha(["a"]) == "" and short_sha(None) == "" and short_sha(SHA) == SHA[:12]


def test_load_version_container_corrupt(tmp_path):
    manifest = {"schema": "jarvis.install-manifest/1", "version": {"x": 1}, "algorithm": "sha256",
                "files": [{"path": "a.txt", "sha256": SHA, "size": 2}]}
    (tmp_path / "install-manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(InstallManifestError):
        load_install_manifest(tmp_path)
    manifest["version"] = "1.0"
    (tmp_path / "install-manifest.json").write_text(json.dumps(manifest))
    assert load_install_manifest(tmp_path)["version"] == "1.0"


def test_startup_thread_shape():
    with pytest.raises(ValueError):
        StartupThread("k", "n", "false", "p", "o")
    with pytest.raises(ValueError):
        StartupThread(["k"], "n", True, "p", "o")
    with pytest.raises(ValueError):
        StartupThread("k", "", True, "p", "o")
    assert startup_thread("metrics_evaluator").daemon is True
    with pytest.raises(KeyError):
        startup_thread(["metrics_evaluator"])
