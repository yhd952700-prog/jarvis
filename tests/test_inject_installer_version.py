"""packaging/inject_installer_version.py 的注入一致性测试。

验收口径：把真源改成一个测试值 → injector 生成的 NSI/PS1 staging 副本里
处处是新值、零旧写死值；改回原值后全树无版本漂移（由本文件与
test_version_consistency.py 的 --check 断言共同兜底）。

本测试在 tmp 树里做，不碰仓库源文件：复制 NSI/PS1 与一份 APP_VERSION 为
测试值的 version.py，跑 injector，再断言生成物。
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

TEST_VERSION = "9.9.9"
OLD_VERSIONS = ("0.6.0", "0.8.0")
OLD_HEADS = ("2ae9707a", "02b068fb")


def _stage(tmp_path: Path, version: str) -> Path:
    tree = tmp_path / "tree"
    (tree / "src").mkdir(parents=True)
    (tree / "installer").mkdir()
    (tree / "src" / "version.py").write_text(
        f'"""test tree."""\n\nAPP_VERSION = "{version}"\n', encoding="utf-8",
    )
    for src, dst in (
        (REPO / "installer" / "jarvis-setup.nsi", tree / "installer" / "jarvis-setup.nsi"),
        (REPO / "Install-Jarvis.ps1", tree / "Install-Jarvis.ps1"),
    ):
        dst.write_bytes(src.read_bytes())
    return tree


def _run_injector(tree: Path, out: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(REPO / "packaging" / "inject_installer_version.py"),
            "--repo-root", str(tree),
            "--out-dir", str(out),
            "--rebuild-head", "aaaaaaa1",
            "--packaging-head", "bbbbbbb2",
            "--built-at", "2031-01-02",
        ],
        capture_output=True, text=True, timeout=60,
    )


def test_injector_roundtrip_new_version_everywhere(tmp_path):
    """测试值注入后：NSI/PS1 生成物处处是新值，旧版本与旧溯源值零残留。"""
    tree = _stage(tmp_path, TEST_VERSION)
    out = tmp_path / "staging"
    result = _run_injector(tree, out)
    assert result.returncode == 0, result.stdout + result.stderr

    nsi = (out / "jarvis-setup.nsi").read_text(encoding="utf-8")
    ps1 = (out / "Install-Jarvis.ps1").read_text(encoding="utf-8-sig")
    assert f'!define VERSION "{TEST_VERSION}"' in nsi
    # 89C: NSI 标题统一产品名 Jarvis · 贾维斯，版本号仍走 ${VERSION}。
    assert f"Jarvis · 贾维斯 {TEST_VERSION}" in nsi or f"Jarvis · 贾维斯 ${{VERSION}}" in nsi
    assert "0.6.0" not in nsi and "0.8.0" not in nsi.replace(
        "0.8.0 真机首装失败", ""
    ), "NSI 生成物仍有旧版本（历史注释除外）"
    assert "${VERSION}" in nsi
    assert not re.search(r"\d+\.\d+\.\d+", "\n".join(
        line for line in nsi.splitlines()
        if line.strip() and not line.lstrip().startswith(";")
        and "!define VERSION" not in line
    )), "NSI 生成物非注释行仍有写死版本号"
    for old in OLD_HEADS:
        assert old not in ps1
    assert "__REBUILD_HEAD__" not in ps1
    assert "__PACKAGING_HEAD__" not in ps1
    assert "__BUILT_AT__" not in ps1
    assert '"aaaaaaa1"' in ps1 and '"bbbbbbb2"' in ps1 and '"2031-01-02"' in ps1
    assert "2026-12-04" not in ps1
    # PS1 自身不含版本字面量：版本在安装时从 staging 树的 src/version.py 读。
    assert TEST_VERSION not in ps1
    assert "src\\version.py" in ps1 and "APP_VERSION" in ps1


def test_injector_check_rejects_drift(tmp_path):
    """--check 在 NSI 注入点漂移时必须失败（门禁回归）。"""
    tree = _stage(tmp_path, TEST_VERSION)
    nsi = tree / "installer" / "jarvis-setup.nsi"
    text = nsi.read_text(encoding="utf-8")
    nsi.write_text(text.replace('!define VERSION "0.6.0"', '!define VERSION "0.6.1"'), encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable,
            str(REPO / "packaging" / "inject_installer_version.py"),
            "--repo-root", str(tree), "--check",
        ],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode != 0
    assert "NSI" in result.stderr


def test_injector_check_passes_on_real_repo():
    """--check 在当前仓库上通过（与 test_version_consistency 的断言同口径）。"""
    result = subprocess.run(
        [
            sys.executable,
            str(REPO / "packaging" / "inject_installer_version.py"),
            "--check",
        ],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
