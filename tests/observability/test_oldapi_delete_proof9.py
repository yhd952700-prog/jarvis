"""线5删旧第九批守卫（2026-12-29）。

认账：FILES 映射修复准备/证明层，非真删非真迁非重盖章，
证明不算完成不算还账。workbench-ui 单例美化线占用，界面
可迁 5 面不硬撞。本批把 proof8 的 13 项缺失源码逐项定性
（git show HEAD 全树防 sparse 假绿）：改名可修 1、退役应删
条目 2、无源只剩锁定副本 10；后两类处置（删条目/恢复源码/
自引用）须 Boss 裁定，本线不代盖、不手改锁定副本、不擅删
FILES 条目。安全批直接删无；报批仍仅 R7 backup/import 1 op。
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

RENAME_FIX = {"installer/liuhao.iss": "installer/jarvis.iss"}
RETIRED_ENTRIES = {
    "packaging/build_console.py",
    "packaging/console_provenance.py",
}
NO_SOURCE_LOCKED_ONLY = {
    "dist/release-gate/verify_package_compliance.py",
    "dist/release-gate/sbom_audit.py",
    "dist/release-gate/pe_imports.py",
    "dist/release-gate/verify_installed_compliance.py",
    "dist/release-gate/tools/innounp-2/innounp.exe",
    "dist/release-gate/tools/innounp-2/innounp-cl.txt",
    "dist/release-gate/tools/innounp-2/innounp.htm",
    "dist/release-gate/tools/innounp-2/innounp.css",
    "dist/release-gate/tools/innounp-2/innounp.ico",
    "dist/release-gate/lgpl_materials.py",
}


def _git_show(path):
    r = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT,
                       capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _missing_sources():
    spec = json.loads(_git_show("release-lock/FILES.json"))["files"]
    assert len(spec) == 42, len(spec)  # 清单非空防 sparse 假绿
    return {e["source"] for e in spec if _git_show(e["source"]) is None}


def test_missing_sources_classified_1_2_10():
    # R39批后：1改名+2退役+10归档全处置，缺失0
    assert _missing_sources() == set()
    assert (len(RENAME_FIX), len(RETIRED_ENTRIES),
            len(NO_SOURCE_LOCKED_ONLY)) == (1, 2, 10)


def test_rename_target_exists_and_locked_copies_present():
    for old, new in RENAME_FIX.items():
        assert _git_show(old) is None
        assert _git_show(new) is not None
    # 无源 10 项锁定副本都在（删条目=放弃保护，须 Boss 裁定）
    spec = json.loads(_git_show("release-lock/FILES.json"))["files"]
    # R39批后：10归档source自引用锁定副本，副本都在不删
    archived = {e["target"] for e in spec
                if e["source"] == "release-lock/" + e["target"]}
    assert len(archived) == 10
    for target in archived:
        assert _git_show("release-lock/" + target) is not None, target


def test_delete_list_registers_r12_batch():
    doc = _git_show("docs/API196-DELETE-LIST-20261225.md").decode()
    assert "批 R12" in doc
    seg = doc.split("批 R12")[1][:1100]
    for token in ("13", "Boss", "裁定", "不代盖"):
        assert token in seg, token
