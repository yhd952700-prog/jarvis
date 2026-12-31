"""CodeQL path 推广负测：weights/skill_install 守卫收敛唯一权威。"""
import hashlib
import json
import os

import pytest

from src.gateway import skill_install as si
from src.model_hub.weights import LocalWeightsManager, WeightsError


def _manager(tmp_path, filename):
    root = tmp_path / "weights"
    root.mkdir(exist_ok=True)
    (root / "registry.json").write_text(json.dumps({"weights": [{
        "id": "w1", "filename": filename, "status": "available",
        "sha256": hashlib.sha256(b"weights").hexdigest(), "space_id": None, "size_bytes": 1,
    }]}), encoding="utf-8")
    return LocalWeightsManager(root=root), root


def test_weights_tampered_registry_escape_rejected(tmp_path):
    outside = tmp_path / "outside.gguf"
    outside.write_bytes(b"secret")
    mgr, _ = _manager(tmp_path, "../outside.gguf")
    listed = mgr.list()
    assert listed[0]["status"] == "missing" and not listed[0]["available"]
    with pytest.raises(WeightsError):
        mgr.verify("w1")
    with pytest.raises(WeightsError):
        mgr.delete("w1")
    assert outside.read_bytes() == b"secret"


def test_weights_absolute_and_symlink_escape_rejected(tmp_path):
    mgr, root = _manager(tmp_path, "/etc/passwd")
    with pytest.raises(WeightsError):
        mgr.delete("w1")
    outside = tmp_path / "outside.gguf"
    outside.write_bytes(b"x")
    try:
        os.symlink(outside, root / "link.gguf")
    except (OSError, NotImplementedError):
        pytest.skip("symlink unavailable")
    mgr2, _ = _manager(tmp_path, "link.gguf")
    # registry rewritten by helper in same root
    with pytest.raises(WeightsError):
        mgr2.verify("w1")


def test_weights_inside_still_works(tmp_path):
    mgr, root = _manager(tmp_path, "model.gguf")
    (root / "model.gguf").write_bytes(b"weights")
    assert mgr.verify("w1")["status"] == "available"
    assert mgr.delete("w1")["deleted"] is True
    assert not (root / "model.gguf").exists()


def test_skill_install_guarded_strictly_inside(tmp_path):
    root = str(tmp_path)
    assert si._guarded(root, "a/b.txt") == str((tmp_path / "a/b.txt").resolve())
    assert si._guarded(root, "../outside") is None
    assert si._guarded(root, "/etc/passwd") is None
    assert si._guarded(root, "") is None
    assert si._guarded(root, ".") is None
    assert si._guarded(root, "\\\\server\\share\\x") is None


def test_skill_install_symlink_escape_rejected(tmp_path):
    outside = tmp_path.parent / "skill-outside.txt"
    outside.write_text("secret")
    try:
        os.symlink(outside, tmp_path / "link.txt")
    except (OSError, NotImplementedError):
        pytest.skip("symlink unavailable")
    assert si._guarded(str(tmp_path), "link.txt") is None


def test_skill_uninstall_escape_no_delete(monkeypatch, tmp_path):
    monkeypatch.setattr(si, "packages_dir", lambda: str(tmp_path / "pkgs"))
    (tmp_path / "pkgs").mkdir()
    victim = tmp_path / "victim"
    victim.mkdir()
    assert si.uninstall("../victim") is False
    assert victim.is_dir()
    assert si.installed_dir(".") is None
