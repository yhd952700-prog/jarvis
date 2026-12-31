"""治理 F-01/F-02：前端单源与 adapter 旧 fork 删除守卫。

F-01：ui2-clean/index.html 是唯一源，ui2-workbench/index.html 是
运行时副本，双入口 md5 必须相等；sync-workbench.py --check 漂移
时非零退出，同步后恢复相等。禁手改副本（改源后跑同步脚本）。

F-02：外置 ui2-workbench/adapter.js 是已分叉旧 fork（运行时零
引用），已删除；adapter 真源是 index 内嵌段，SW 预缓存与单文件
构建不得再引用外置 adapter。
"""
from __future__ import annotations

import hashlib
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLEAN = ROOT / "ui2-clean" / "index.html"
WORKBENCH = ROOT / "ui2-workbench" / "index.html"
SYNC = ROOT / "ui2-clean" / "sync-workbench.py"


def _md5(path: pathlib.Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def test_dual_entry_md5_equal():
    assert _md5(CLEAN) == _md5(WORKBENCH), (
        "双入口漂移：改 ui2-clean/index.html 后跑 "
        "python3 ui2-clean/sync-workbench.py，禁手改副本"
    )


def test_sync_check_passes_on_repo():
    out = subprocess.run(
        [sys.executable, str(SYNC), "--check"],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stdout + out.stderr


def test_sync_check_fails_on_drift_and_sync_repairs(tmp_path):
    src = tmp_path / "index.html"
    dst = tmp_path / "workbench" / "index.html"
    dst.parent.mkdir(parents=True)
    shutil.copyfile(CLEAN, src)
    shutil.copyfile(WORKBENCH, dst)
    foundation = ROOT / "ui2-clean" / "foundation.inline.js"
    base = [sys.executable, str(SYNC), "--src", str(src),
            "--dst", str(dst), "--foundation", str(foundation)]

    # 人为漂移副本：--check 必须非零退出且不改文件
    drifted = dst.read_bytes() + b"\n<!-- hand edit -->\n"
    dst.write_bytes(drifted)
    out = subprocess.run(base + ["--check"], capture_output=True,
                         text=True, timeout=60)
    assert out.returncode != 0, out.stdout + out.stderr
    assert dst.read_bytes() == drifted

    # 同步修复：副本恢复与源逐字节相等，--check 转绿
    out = subprocess.run(base, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stdout + out.stderr
    assert _md5(src) == _md5(dst)
    out = subprocess.run(base + ["--check"], capture_output=True,
                         text=True, timeout=60)
    assert out.returncode == 0, out.stdout + out.stderr


def test_adapter_fork_deleted_embedded_is_source():
    assert not (ROOT / "ui2-workbench" / "adapter.js").exists(), (
        "外置 adapter.js 旧 fork 已删，不得复活；真源是 index 内嵌段"
    )
    text = WORKBENCH.read_text(encoding="utf-8")
    assert '<script src="adapter.js"></script>' not in text
    assert text.count("/* adapter.js 内嵌") == 1
    assert "window.JarvisAdapter" in text


def test_sw_precache_has_no_adapter():
    sw = (ROOT / "ui2-workbench" / "sw.js").read_text(encoding="utf-8")
    assert "/ui2/adapter.js" not in sw
