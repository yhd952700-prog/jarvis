"""安装包构建来源（build-info.json）回归测试（2026-12-18 安装包 P0）。"""
from __future__ import annotations
import importlib.util, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

def _stage():
    spec = importlib.util.spec_from_file_location("stage_payload", ROOT / "packaging" / "stage_payload.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module

def test_build_info_env_commit_and_epoch(monkeypatch):
    stage = _stage()
    monkeypatch.setenv("JARVIS_BUILD_COMMIT", "A" * 40)
    monkeypatch.setenv("GITHUB_SHA", "b" * 40)
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1766035200")
    info = stage.collect_build_info("2.0.0")
    assert info["commit"] == "a" * 40
    assert info["commit_source"] == "JARVIS_BUILD_COMMIT"
    assert info["build_time_utc"] == "2025-12-18T05:20:00+00:00"

def test_build_info_invalid_env_falls_through(monkeypatch):
    stage = _stage()
    monkeypatch.setenv("JARVIS_BUILD_COMMIT", "not-a-sha")
    monkeypatch.setenv("GITHUB_SHA", "c" * 40)
    monkeypatch.delenv("SOURCE_DATE_EPOCH", raising=False)
    info = stage.collect_build_info("2.0.0")
    assert info["commit"] == "c" * 40 and info["commit_source"] == "GITHUB_SHA"

def test_write_build_info_and_notice_ships(tmp_path, monkeypatch):
    stage = _stage()
    monkeypatch.setenv("GITHUB_SHA", "d" * 40)
    info = stage.write_build_info(tmp_path, "2.0.0")
    assert json.loads((tmp_path / "build-info.json").read_text("utf-8")) == info
    assert "NOTICE.md" in stage.ROOT_METADATA_FILES

def test_about_reads_build_info(tmp_path):
    from src.desktop.about import collect_about
    (tmp_path / "build-info.json").write_text(json.dumps({"version": "2.0.0", "commit": "e" * 40, "commit_source": "GITHUB_SHA", "build_time_utc": "2026-12-18T03:49:00+00:00"}), encoding="utf-8")
    about = collect_about(tmp_path)
    assert about["commit"] == "e" * 40
    assert about["build_time_source"] == "build_info_file"  # 线2统一实现口径

def test_iss_clears_ui2_and_workflow_uploads_sums_items():
    iss = (ROOT / "installer" / "jarvis.iss").read_text(encoding="utf-8")
    assert 'Type: filesandordirs; Name: "{app}\\ui2-workbench"' in iss
    workflow = (ROOT / ".github" / "workflows" / "windows-installer.yml").read_text(encoding="utf-8")
    assert "dist/installer/jarvis-*-upgrade.zip" in workflow
    assert "dist/release-gate/lgpl-sources/MANIFEST.json" in workflow
