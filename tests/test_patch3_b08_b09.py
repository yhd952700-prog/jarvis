"""补丁重叠续清分片3：B09 restic 二进制随包 + B08 Pipecat 转 C 登记守卫。

B09：restic 0.20.0 官方归档 sha256 钉版（packaging/restic-manifest.json），
stage_payload.copy_restic 校验后解出单 exe 进 runtime-restic/，缺失/哈希
不符 fail-closed；运行期 restic_engine 优先认随包路径。
B08：Pipecat 与现有语音唯一权威（session/turns/vad/providers）重复，
登记转 C（used: no + 触发条件），守卫钉住未装未引、不冒充。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load_stage():
    spec = importlib.util.spec_from_file_location(
        "stage_payload_patch3", ROOT / "packaging" / "stage_payload.py")
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules["stage_payload_patch3"] = module
    spec.loader.exec_module(module)
    return module


def test_b09_manifest_pinned_official_hashes():
    manifest = json.loads(
        (ROOT / "packaging" / "restic-manifest.json").read_text("utf-8"))
    assert manifest["name"] == "restic"
    assert manifest["version"] == "0.20.0"
    assert manifest["license"] == "BSD-2-Clause"
    archives = manifest["archives"]
    # 官方 SHA256SUMS 实核（2026-12-21，与 2026-12-20 实测前缀一致）
    assert archives["windows_amd64"]["sha256"] == (
        "bba9061c3dce081701ab353ec8cb73a78be73b71a538aad560f2d1067602b7fe")
    assert archives["linux_amd64"]["sha256"] == (
        "0ccd9fa7885074a24603b051e01bf9bd8b5e45d6a1791e9d9887e9e9372107f7")
    assert manifest["payload_executable"] == "runtime-restic/restic.exe"
    assert manifest["payload_license"] == "runtime-restic/LICENSE"
    lic = (ROOT / "packaging" / "licenses" / "restic-BSD-2-Clause.txt")
    assert "Alexander Neumann" in lic.read_text("utf-8")


def _fake_archive(tmp_path: Path) -> tuple[Path, Path]:
    archive = tmp_path / "restic_0.20.0_windows_amd64.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("restic_0.20.0_windows_amd64.exe", b"MZ-fake-restic")
    manifest = json.loads(
        (ROOT / "packaging" / "restic-manifest.json").read_text("utf-8"))
    manifest["archives"]["windows_amd64"]["sha256"] = hashlib.sha256(
        archive.read_bytes()).hexdigest()
    manifest_path = tmp_path / "restic-manifest.json"
    manifest_path.write_text(json.dumps(manifest), "utf-8")
    return archive, manifest_path


def test_b09_copy_restic_extracts_verified_archive(tmp_path):
    stage = _load_stage()
    archive, manifest_path = _fake_archive(tmp_path)
    app = tmp_path / "app"
    info = stage.copy_restic(app, archive_path=archive,
                             manifest_path=manifest_path)
    assert info["restic_version"] == "0.20.0"
    assert (app / "runtime-restic" / "restic.exe").read_bytes() == b"MZ-fake-restic"
    assert "BSD 2-Clause" in (
        app / "runtime-restic" / "LICENSE").read_text("utf-8")
    assert (app / "packaging" / "restic-manifest.json").is_file()


def test_b09_copy_restic_hash_mismatch_fail_closed(tmp_path):
    stage = _load_stage()
    archive, manifest_path = _fake_archive(tmp_path)
    archive.write_bytes(archive.read_bytes() + b"tamper")
    with pytest.raises(SystemExit, match="sha256"):
        stage.copy_restic(tmp_path / "app", archive_path=archive,
                          manifest_path=manifest_path)


def test_b09_copy_restic_missing_archive_honest(tmp_path):
    stage = _load_stage()
    with pytest.raises(SystemExit, match="restic"):
        stage.copy_restic(tmp_path / "app",
                          archive_path=tmp_path / "nope.zip")
    info = stage.copy_restic(tmp_path / "app2", require=False,
                             archive_path=tmp_path / "nope.zip")
    assert info["restic_runtime"] == "skipped-missing"
    assert not (tmp_path / "app2" / "runtime-restic").exists()


def test_b09_required_paths_and_runtime_discovery(tmp_path, monkeypatch):
    stage = _load_stage()
    for rel in ("runtime-restic/restic.exe", "runtime-restic/LICENSE",
                "packaging/restic-manifest.json"):
        assert rel in stage._INSTALL_REQUIRED_PATHS
    from src.backup import restic_engine
    bundled = tmp_path / "runtime-restic" / "restic.exe"
    bundled.parent.mkdir(parents=True)
    bundled.write_bytes(b"MZ")
    monkeypatch.delenv("JARVIS_RESTIC_BIN", raising=False)
    monkeypatch.setattr(restic_engine, "_bundled_candidates",
                        lambda: [bundled])
    assert restic_engine.restic_binary() == str(bundled)
    status = restic_engine.incremental_engine_status()
    assert status["binary_available"] is True
    assert status["bundled"] is True


def test_b09_notices_and_registry_registered():
    template = (ROOT / "packaging" / "third-party-notices.template.txt"
                ).read_text("utf-8")
    assert "restic" in template and "BSD-2-Clause" in template
    registry = (ROOT / "oss-registry.yaml").read_text("utf-8")
    assert "restic-manifest.json" in registry


def test_b08_pipecat_not_installed_single_voice_authority():
    pyproject = (ROOT / "pyproject.toml").read_text("utf-8").lower()
    assert "pipecat" not in pyproject
    requirements = (ROOT / "requirements.txt").read_text("utf-8").lower()
    assert "pipecat" not in requirements
    for path in (ROOT / "src" / "voice").glob("*.py"):
        assert "pipecat" not in path.read_text("utf-8").lower(), path
    # 现有语音唯一权威在位（session 状态机/turns 台账/vad/providers）
    for name in ("session.py", "turns.py", "vad.py", "providers.py",
                 "stt.py", "tts.py", "wake.py"):
        assert (ROOT / "src" / "voice" / name).is_file(), name
    registry = (ROOT / "oss-registry.yaml").read_text("utf-8")
    idx = registry.index("name: pipecat-ai")
    entry = registry[idx:idx + 1200]
    assert 'used: "guarded"' in entry  # batch21 pinned preset
    assert "BSD-2-Clause" in entry
    assert "触发" in entry
