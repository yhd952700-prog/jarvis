"""安装生命周期测试契约（P0 线4，Linux 可验部分）。

Windows 真机生命周期在 scripts/acceptance/install_lifecycle_e2e.ps1
（L01~L13），由 windows-installer.yml 真编译后实装运行。本文件在 Linux 上
锁住三方口径不漂移：

* installer/jarvis.iss 的快捷方式目标 / 升级残留清理 / 卸载顺序 / 数据保留，
  必须与生命周期脚本的断言一致（改一边忘另一边即红）；
* windows-installer.yml 必须在编译后实装跑生命周期并传 ExpectedCommit，
  报告 artifact 无条件上传（失败也要有证据）；
* 脚本自身的护栏（拒绝真实 D:\\Jarvis / D:\\JarvisData、显式 /BACKUPS=、
  13 阶段齐全、FAIL 退出 1）；
* 可在 Linux 真跑的逻辑：DB 迁移未知 revision 阻断且字节不变（L10 同代码）、
  入口 HTML Cache-Control no-store（L06 口径）、about 在无 .git 安装树里
  commit 为 None（L05 为何必须靠构建 stamp 的实证）。
"""
from __future__ import annotations

import hashlib
import re
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

LIFECYCLE = ROOT / "scripts" / "acceptance" / "install_lifecycle_e2e.ps1"
ISS = ROOT / "installer" / "jarvis.iss"
WORKFLOW = ROOT / ".github" / "workflows" / "windows-installer.yml"

EXPECTED_STAGES = [
    "L01-fresh-install",
    "L02-shortcut-target",
    "L03-seed-user-data",
    "L04-shortcut-launch",
    "L05-version-commit",
    "L06-stale-html-cache",
    "L07-upgrade-retains-data",
    "L08-port-occupied",
    "L09-stale-service-residue",
    "L10-db-migration-rollback",
    "L11-uninstall-residue",
    "L12-reinstall-retains-data",
    "L13-final-uninstall",
]


@pytest.fixture(scope="module")
def lifecycle() -> str:
    return LIFECYCLE.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def iss() -> str:
    return ISS.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def workflow() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def test_lifecycle_script_has_all_stages(lifecycle: str) -> None:
    for stage in EXPECTED_STAGES:
        assert stage in lifecycle, f"生命周期缺阶段 {stage}"
    # FAIL 必须非零退出，报告必须落 JSON。
    assert "if ($failCount -gt 0) { exit 1 }" in lifecycle
    assert "ConvertTo-Json" in lifecycle


def test_lifecycle_guards_real_user_dirs(lifecycle: str) -> None:
    # 不清用户数据：真实目录默认拒绝，只有显式开关才放行。
    assert "'D:\\Jarvis'" in lifecycle
    assert "'D:\\JarvisData'" in lifecycle
    assert "AllowRealDirs" in lifecycle
    # 数据在 C 盘而机器有 D 盘时，不传 /BACKUPS= 会被 PrepareToInstall 拒绝。
    assert '"/BACKUPS=$BackupDir"' in lifecycle
    assert '"/DATA=$DataDir"' in lifecycle
    assert '"/DIR=$InstallDir"' in lifecycle
    # 独立开始菜单组，不碰真实 Jarvis 组。
    assert "JarvisLifecycle" in lifecycle


def test_shortcut_target_matches_iss(lifecycle: str, iss: str) -> None:
    # iss [Icons] 桌面+开始菜单同式：pythonw + jarvis_desktop.py app。
    icon_lines = [line for line in iss.splitlines()
                  if "jarvis_desktop.py" in line and "pythonw.exe" in line]
    assert len(icon_lines) >= 2, "iss 快捷方式应至少桌面+开始菜单两处"
    for line in icon_lines:
        assert "{app}\\runtime\\pythonw.exe" in line
        assert 'app"' in line or " app" in line
    # 生命周期 L02/L04 按同一目标断言并实启。
    assert "runtime\\pythonw.exe" in lifecycle
    assert "jarvis_desktop" in lifecycle
    assert "Start-ViaShortcut" in lifecycle


def test_upgrade_residue_cleanup_matches_iss(lifecycle: str, iss: str) -> None:
    # L07 埋的旧残留必须正是 iss [InstallDelete] 清理的对象。
    assert 'Type: filesandordirs; Name: "{app}\\console\\assets"' in iss
    assert 'Type: files; Name: "{app}\\config\\production.yaml"' in iss
    assert "index-LIFECYCLEOLDHASH.js" in lifecycle
    assert "config\\production.yaml" in lifecycle
    # 数据目录卸载永不删除（L11 数据保留断言的依据）。
    assert 'Name: "{code:GetDataDir}"; Flags: uninsneveruninstall' in iss


def test_uninstall_order_matches_iss(iss: str) -> None:
    # [UninstallRun] 顺序：停进程 → 关自启 → 清 pycache（L11 残留核的前提）。
    stop = iss.index("src.desktop stop")
    autostart = iss.index("src.desktop autostart disable")
    pycache = iss.index("purge_pycache.py")
    assert stop < autostart < pycache


def test_workflow_runs_lifecycle_after_build(workflow: str) -> None:
    assert "install_lifecycle_e2e.ps1" in workflow
    # 编译步在前、生命周期实装在后。
    assert workflow.index("build_windows_installer.ps1") < workflow.index(
        "install_lifecycle_e2e.ps1")
    # 装后 Commit 硬验：CI 必须把 github.sha 传进去。
    assert "ExpectedCommit" in workflow
    assert "github.sha" in workflow
    # 失败也要上传生命周期报告取证。
    assert "lifecycle-report.json" in workflow
    assert "if: always()" in workflow


def test_db_migration_unknown_revision_blocked_hash_identical(tmp_path: Path) -> None:
    """L10 同逻辑在 Linux 真跑：未知 revision 阻断且字节不变。"""
    from src.upgrade.startup_migration import (
        StartupMigrationBlocked,
        ensure_data_migrated,
    )

    sandbox = tmp_path / "migration-sandbox"
    sandbox.mkdir()
    con = sqlite3.connect(str(sandbox / "jarvis_ai_os.db"))
    con.execute("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)")
    con.execute("INSERT INTO alembic_version VALUES ('999_unknown')")
    con.execute("CREATE TABLE sentinel (id TEXT)")
    con.execute("INSERT INTO sentinel VALUES ('keep-me')")
    con.commit()
    con.close()
    (sandbox / "settings.json").write_text('{"k": "v"}', encoding="utf-8")

    def digest() -> str:
        h = hashlib.sha256()
        for p in sorted(sandbox.rglob("*")):
            if p.is_file():
                h.update(str(p.relative_to(sandbox)).encode())
                h.update(p.read_bytes())
        return h.hexdigest()

    before = digest()
    with pytest.raises(StartupMigrationBlocked):
        ensure_data_migrated(sandbox)
    assert digest() == before


def test_entry_html_cache_control_no_store() -> None:
    """L06 口径：入口 HTML 必须 no-store，旧壳不得被缓存复用。"""
    pytest.importorskip("fastapi")
    from src.gateway.console_static import cache_control_for

    for path in ("/", "/index.html"):
        assert cache_control_for(path) == "no-store", path


def test_about_commit_none_without_git_tree(tmp_path: Path) -> None:
    """L05 实证：安装树无 .git 时 about commit 恒 None，
    故装后验 Commit 必须靠构建 stamp（build-info/install-manifest），
    生命周期脚本在 -ExpectedCommit 给出且三处皆空时 FAIL 是正确行为。"""
    from src.desktop.about import collect_about

    about = collect_about(tmp_path)
    assert about["commit"] is None


def test_version_single_source() -> None:
    version_py = (ROOT / "src" / "version.py").read_text(encoding="utf-8")
    match = re.search(r'^APP_VERSION\s*=\s*"([^"]+)"', version_py, re.MULTILINE)
    assert match, "src/version.py 必须有 APP_VERSION 唯一真源"
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f'version = "{match.group(1)}"' in pyproject


def test_lifecycle_script_has_utf8_bom() -> None:
    """CI 用 Windows PowerShell 5.1 跑脚本：无 BOM 时中文字符串字面量
    （快捷方式名、端口占用正则）按 ANSI 解码必坏。与既有
    install_smoke_e2e.ps1 / build_windows_installer.ps1 同口径带 BOM。"""
    assert LIFECYCLE.read_bytes().startswith(b"\xef\xbb\xbf")
