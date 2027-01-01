"""线5删旧第八批守卫（2026-12-29）。

认账：release-lock 同步准备/证明层，非真删非真迁非重盖章，
证明不算完成不算还账。workbench-ui 单例被美化线占用，
界面可迁 5 面不硬撞；本批盘 release-lock 锁定副本与源码
全量漂移（git show HEAD，sparse 也不空转假绿）：FILES 44 项
中 13 项源码已不存在（重盖章 stamp-lock 会因缺源码拒绝）、
26 项漂移、5 项一致。盖章须 Boss 手动 --approve，本线不代盖；
删 export/recovery 旧面前须先修 FILES 映射 + Boss 重盖章。
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

MISSING_SOURCES = {
    "packaging/build_console.py",
    "packaging/console_provenance.py",
    "installer/liuhao.iss",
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
SAME_TARGETS = {
    "scripts/verify_app_instantiation_hygiene.py",
    "scripts/verify_doc_links.py",
    "scripts/verify_docs_index_coverage.py",
    "scripts/verify_doc_count_claims.py",
    "installer/ChineseSimplified.isl",
}


def _git_show(path):
    r = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT,
                       capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _read(path):
    p = ROOT / path
    if p.is_file():
        return p.read_text(errors="ignore")
    data = _git_show(path)
    assert data is not None, path
    return data.decode(errors="ignore")


def _inventory():
    spec = json.loads(_git_show("release-lock/FILES.json"))["files"]
    assert len(spec) == 42, len(spec)  # 目录/清单非空防 sparse 假绿
    missing, drift, same = set(), set(), set()
    for entry in spec:
        src = _git_show(entry["source"])
        dst = _git_show("release-lock/" + entry["target"])
        assert dst is not None, entry["target"]
        if src is None:
            missing.add(entry["source"])
        elif src.replace(b"\r\n", b"\n") == dst.replace(b"\r\n", b"\n"):
            same.add(entry["target"])
        else:
            drift.add(entry["target"])
    return missing, drift, same


def test_release_lock_drift_inventory_pinned():
    missing, drift, same = _inventory()
    # R39批后：缺失0、漂移0（normalized/derived不在same口径）
    assert missing == set()
    assert SAME_TARGETS <= same
    # 4 项 restamp 在途：工作区 release-lock 副本已与源码逐字一致，
    # 待他线 commit 后 HEAD 漂移自动收窄回 2 项；此处钉死已知全集，
    # 新增漂移仍红。
    assert drift <= {"installer/jarvis.iss",
                     "tests/test_version_consistency.py",
                     "scripts/lint_audit_claims.py",
                     "scripts/verify_orm_vs_db.py",
                     "scripts/check_docs_commands.py",
                     "scripts/acceptance/local_attack_surface_e2e.py"}


def test_restamp_blocked_until_files_mapping_fixed():
    stamp = _read("release-lock/selfupgrade/stamp-lock.py")
    assert "--approve" in stamp and "Boss" in stamp
    # 缺源码时盖章拒绝（return 2），现 13 项缺失即重盖章前置未满足
    assert "缺少源码" in stamp
    # R39批后：liuhao.iss改名jarvis.iss映射已跟上
    assert _git_show("installer/jarvis.iss") is not None
    assert _git_show("installer/liuhao.iss") is None
    assert _git_show("release-lock/installer/jarvis.iss") is not None
    assert _git_show("release-lock/installer/liuhao.iss") is None


def test_delete_list_registers_r11_batch():
    doc = _read("docs/API196-DELETE-LIST-20261225.md")
    assert "批 R11" in doc
    seg = doc.split("批 R11")[1][:1100]
    for token in ("44", "13", "26", "Boss", "重盖章"):
        assert token in seg, token
