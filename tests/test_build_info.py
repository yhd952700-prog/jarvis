"""构建一致性 + 关于页构建身份（installer P0 线2）。

防旧产物混入的闸必须真拦：脏树、HEAD 不符、ui2 缺资产、单文件旧 md5
任一都停；注入的 build-info.json 必须能被运行时/关于页读回；
全文件 SHA256 清单篡改一字节即校验失败。
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def _load_packaging_build_info():
    path = REPO / "packaging" / "build_info.py"
    spec = importlib.util.spec_from_file_location("packaging_build_info_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pbi = _load_packaging_build_info()


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    )


def _make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "version.py").write_text('APP_VERSION = "2.0.0"\n')
    (repo / "pyproject.toml").write_text('[project]\nversion = "2.0.0"\n')
    ui2 = repo / "ui2-workbench"
    (ui2 / "rig" / "assets" / "rig-00").mkdir(parents=True)
    (ui2 / "icons").mkdir(parents=True)
    # 清理版形状：adapter 内嵌（零外部 adapter script），地基锚点在位
    (ui2 / "index.html").write_text(
        "<html><head></head><body>"
        "<script>\n/*JarvisClean 地基 fixture */</script>"
        "<script>\n/* adapter.js 内嵌 fixture */</script>"
        '<script src="rig/rig-engine.js"></script>'
        "</body></html>"
    )
    (ui2 / "rig" / "rig-engine.js").write_text("// rig\n")
    (ui2 / "rig" / "assets" / "rig-00" / "rig.json").write_text("{}")
    (ui2 / "sw.js").write_text("// sw\n")
    (ui2 / "manifest.webmanifest").write_text(
        json.dumps({"icons": [{"src": "icons/icon-192.png"}]})
    )
    (ui2 / "icons" / "icon-192.png").write_bytes(b"\x89PNG192")
    (ui2 / "icons" / "icon-512.png").write_bytes(b"\x89PNG512")
    # 真单文件构建脚本（被测对象本身，复制进临时仓库）
    (ui2 / "build-single-file.py").write_text(
        (REPO / "ui2-workbench" / "build-single-file.py").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "test")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "init")
    return repo


def test_preflight_passes_clean_repo_and_single_file_deterministic(tmp_path):
    repo = _make_repo(tmp_path)
    report = pbi.preflight(repo, expect_branch="")
    assert report["version"] == "2.0.0"
    assert len(report["commit"]) == 40
    assert report["dirty"] is False
    again = pbi.preflight(repo, expect_branch="")
    assert again["single_file_md5"] == report["single_file_md5"]
    fresh = pbi.single_file_bytes(repo, "2.0.0", report["commit"], report["branch"])
    assert b'name="jarvis-build"' in fresh
    assert report["commit"].encode() in fresh
    assert hashlib.md5(fresh).hexdigest() == report["single_file_md5"]


def test_preflight_stops_on_dirty_tracked_and_untracked_payload(tmp_path):
    repo = _make_repo(tmp_path)
    (repo / "src" / "version.py").write_text('APP_VERSION = "2.0.0"  # dirty\n')
    with pytest.raises(pbi.BuildInfoError, match="已跟踪改动"):
        pbi.preflight(repo, expect_branch="")
    _git(repo, "checkout", "--", "src/version.py")
    (repo / "src" / "stale_old_module.py").write_text("# old leftover\n")
    with pytest.raises(pbi.BuildInfoError, match="未跟踪"):
        pbi.preflight(repo, expect_branch="")
    # 显式 allow_dirty 才放行，且 dirty 如实标记
    assert pbi.preflight(repo, expect_branch="", allow_dirty=True)["dirty"] is True


def test_preflight_stops_on_head_mismatch_missing_ui2_and_stale_single(tmp_path):
    repo = _make_repo(tmp_path)
    with pytest.raises(pbi.BuildInfoError, match="HEAD 不一致"):
        pbi.preflight(repo, expect_branch="", expect_head="0" * 40)
    (repo / "ui2-workbench" / "single-file.html").write_text("<html>old</html>")
    with pytest.raises(pbi.BuildInfoError, match="旧产物"):
        pbi.preflight(repo, expect_branch="")
    (repo / "ui2-workbench" / "single-file.html").unlink()
    (repo / "ui2-workbench" / "sw.js").unlink()
    with pytest.raises(pbi.BuildInfoError, match="ui2 资产不完整"):
        pbi.preflight(repo, expect_branch="")


def test_stamp_manifest_verify_and_tamper(tmp_path):
    repo = _make_repo(tmp_path)
    app = tmp_path / "app"
    (app / "src").mkdir(parents=True)
    (app / "src" / "version.py").write_text('APP_VERSION = "2.0.0"\n')
    info = pbi.stamp(repo, app, expect_branch="", build_time="2026-12-18T00:00:00Z")
    assert info["build_time"] == "2026-12-18T00:00:00Z"
    assert info["ui2_sha256"]["ui2-workbench/index.html"]
    on_disk = json.loads((app / "build-info.json").read_text())
    assert on_disk["commit"] == info["commit"]
    manifest = pbi.write_manifest(app, app / "build-manifest.json", info)
    paths = {entry["path"] for entry in manifest["files"]}
    assert "build-info.json" in paths and "build-manifest.json" not in paths
    assert pbi.verify_manifest(app, app / "build-manifest.json")["digest"]
    (app / "src" / "version.py").write_text('APP_VERSION = "0.1.0"\n')
    with pytest.raises(pbi.BuildInfoError, match="内容不一致"):
        pbi.verify_manifest(app, app / "build-manifest.json")


def test_runtime_build_info_file_env_unknown_and_mismatch(tmp_path, monkeypatch):
    from src import build_info as runtime
    from src.version import APP_VERSION

    info_file = tmp_path / "build-info.json"
    info_file.write_text(
        json.dumps(
            {
                "version": APP_VERSION,
                "commit": "a" * 40,
                "build_time": "2026-12-18T00:00:00Z",
                "branch": "integration/jarvis-2.0",
                "dirty": False,
            }
        )
    )
    monkeypatch.setenv("JARVIS_BUILD_INFO_FILE", str(info_file))
    info = runtime.build_info(refresh=True)
    assert info["commit"] == "a" * 40 and info["source"] == "build_info_file"
    assert "commit=" + "a" * 40 in runtime.build_info_line()

    info_file.write_text(json.dumps({"version": "0.1.0", "commit": "b" * 40}))
    info = runtime.build_info(refresh=True)
    assert info["version"] == APP_VERSION and info["version_mismatch"] == "0.1.0"

    # 无注入且程序根无 .git（安装树）才 unknown；源码 checkout 有
    # git 回退（见 test_backend_p0p1a_health_vault），此处钉住无 git 态。
    monkeypatch.setattr(runtime, "_app_root", lambda: tmp_path)
    monkeypatch.setenv("JARVIS_BUILD_INFO_FILE", str(tmp_path / "missing.json"))
    monkeypatch.delenv("JARVIS_BUILD_COMMIT", raising=False)
    monkeypatch.delenv("JARVIS_BUILD_TIME", raising=False)
    info = runtime.build_info(refresh=True)
    assert info["commit"] is None and info["source"] == "unknown"
    runtime.build_info(refresh=True)


def test_about_prefers_stamped_build_info(tmp_path):
    from src.desktop.about import collect_about

    (tmp_path / "build-info.json").write_text(
        json.dumps(
            {
                "version": "2.0.0",
                "commit": "c" * 40,
                "build_time": "2026-12-18T01:02:03Z",
                "branch": "integration/jarvis-2.0",
                "dirty": False,
            }
        )
    )
    info = collect_about(tmp_path)
    assert info["commit"] == "c" * 40
    assert info["build_time"] == "2026-12-18T01:02:03Z"
    assert info["build_time_source"] == "build_info_file"


def test_health_and_about_wiring_present():
    health = (REPO / "src" / "gateway" / "health.py").read_text(encoding="utf-8")
    # BY 快照口径：health 与 metrics 两处 commit/build_time 读构建信息
    # 快照，不再在请求路径直调 _build_info()（判定 IPC 不进事件循环）。
    assert health.count('"commit": build_snapshot.get("commit")') == 2
    assert health.count('"build_time": build_snapshot.get("build_time")') == 2
    # 快照来源链必须真接构建信息：刷新采样 _build_info() 并存入快照，
    # 两处 build_snapshot 分别来自刷新/内存读与 peek 读。
    assert health.count("info = _build_info()") == 1
    assert health.count("cleaned = snapshot_dict(info)") == 1
    assert health.count("_build_info_snapshot = cleaned") == 1
    assert "_build_info_snapshot_for_probe" in health
    assert "build_snapshot = _build_info_snapshot_memory()" in health
    assert "build_snapshot = _build_info_snapshot_peek()" in health
    main = (REPO / "src" / "gateway" / "main.py").read_text(encoding="utf-8")
    assert "Jarvis build: %s" in main
    stage = (REPO / "packaging" / "stage_payload.py").read_text(encoding="utf-8")
    assert "build_info_mod.preflight" in stage
    assert "build_info_mod.stamp" in stage
    assert "build_info_mod.write_manifest" in stage
    ps1 = (REPO / "packaging" / "build_windows_installer.ps1").read_text(
        encoding="utf-8-sig"
    )
    assert "build_info.py" in ps1 and "single_file_md5" in ps1
    index = (REPO / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
    # 关于面同屏展示版本/commit/build_time（真值来自后端 aboutInfo，
    # 不在前端写死）：宿主层 p35bLoad about 分支拼 d.version/d.commit/
    # d.build_time（2026-12-22 CI K-A 对齐宿主模块化后实形，等强）。
    assert "aboutInfo" in index and "d.build_time" in index
    assert "d.version" in index and "d.commit" in index


def test_preflight_stops_on_wrong_branch(tmp_path):
    """过期 worktree 场景：分支不是 integration/jarvis-2.0 即拒构建。"""
    repo = _make_repo(tmp_path)
    with pytest.raises(pbi.BuildInfoError, match="分支不一致"):
        pbi.preflight(repo)  # 默认期望 integration/jarvis-2.0


def test_release_manifest_and_verify_gate(tmp_path):
    repo = _make_repo(tmp_path)
    app = tmp_path / "app"
    app.mkdir()
    info = pbi.stamp(repo, app, expect_branch="", build_time="2026-12-18T00:00:00Z")
    info["branch"] = "integration/jarvis-2.0"
    rel = tmp_path / "latest"
    rel.mkdir()
    (rel / "Jarvis-Setup-2.0.0.exe").write_bytes(b"fake-exe")
    manifest = pbi.release_manifest(
        info, rel, artifact_names=["Jarvis-Setup-2.0.0.exe"]
    )
    assert manifest["schema"] == "jarvis.release-manifest/1"
    assert manifest["artifacts"][0]["signed"] is False
    manifest["migration_revision"] = "007_add_task_due_date"
    (rel / "manifest.json").write_text(json.dumps(manifest))
    # pending 不许入 latest
    with pytest.raises(pbi.BuildInfoError, match="acceptance"):
        pbi.verify_release_dir(rel)
    assert pbi.verify_release_dir(rel, require_accepted=False)["version"] == "2.0.0"
    manifest["acceptance"] = {
        "status": "accepted",
        "by": "Hughes",
        "date": "2026-12-18",
    }
    manifest["test_status"] = {
        "ci_run": "run-1",
        "full_regression": "pass",
        "smoke": "pass",
        "windows_install_e2e": "pass",
    }
    (rel / "manifest.json").write_text(json.dumps(manifest))
    assert pbi.verify_release_dir(rel)["acceptance"] == "accepted"
    (rel / "Jarvis-Setup-2.0.0.exe").write_bytes(b"tampered")
    with pytest.raises(pbi.BuildInfoError, match="SHA256/字节数不一致"):
        pbi.verify_release_dir(rel)
