"""线5发布锁44项守卫（2026-12-29，Hughes批2）。

真修非判定：改名退役3更新清单、只有锁副本10归档留底不删
（source自引用锁定副本）、26漂移按现行代码重盖章清旧品牌，
Boss批准已给。半成品标欠账：合本地未推公开不算还账。
"""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RETIRED = {"packaging/build_console.py", "packaging/console_provenance.py"}
ARCHIVED = {
    "release-gate/verify_package_compliance.py",
    "release-gate/sbom_audit.py",
    "release-gate/pe_imports.py",
    "release-gate/verify_installed_compliance.py",
    "release-gate/tools/innounp-2/innounp.exe",
    "release-gate/tools/innounp-2/innounp-cl.txt",
    "release-gate/tools/innounp-2/innounp.htm",
    "release-gate/tools/innounp-2/innounp.css",
    "release-gate/tools/innounp-2/innounp.ico",
    "release-gate/lgpl_materials.py",
}


def _show(path):
    r = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT,
                       capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _spec():
    raw = (ROOT / "release-lock/FILES.json").read_bytes()
    spec = json.loads(raw)["files"]
    assert len(spec) == 42, len(spec)  # 44-退役2，清单非空防sparse假绿
    return spec


def test_rename_retired_archived_mapping():
    spec = _spec()
    by_target = {e["target"]: e for e in spec}
    assert not (RETIRED & set(by_target))
    assert "installer/liuhao.iss" not in by_target
    assert by_target["installer/jarvis.iss"]["source"] == "installer/jarvis.iss"
    for target in ARCHIVED:
        assert by_target[target]["source"] == "release-lock/" + target
        assert _show("release-lock/" + target) is not None, target
    # 每项源码在HEAD全树存在（sparse也不假绿），重盖章前置满足
    for e in spec:
        assert _show(e["source"]) is not None, e["source"]


def test_restamped_no_drift_no_old_brand():
    spec = _spec()
    manifest = json.loads((ROOT / "release-lock/MANIFEST.json").read_bytes())
    entries = {e["target"]: e for e in manifest["entries"]}
    assert set(entries) == {e["target"] for e in spec}
    current = json.loads((ROOT / "release-lock/CURRENT").read_text())
    assert current["seq"] == manifest["seq"]
    digest = hashlib.sha256(
        (ROOT / "release-lock/MANIFEST.json").read_bytes()).hexdigest()
    assert current["manifest_sha256"] == digest
    for e in spec:
        locked = (ROOT / "release-lock" / e["target"]).read_bytes()
        assert hashlib.sha256(locked).hexdigest() == \
            entries[e["target"]]["sha256"], e["target"]
        if e["target"] in ARCHIVED or e["mode"] == "derived":
            continue
        src = (ROOT / e["source"]).read_bytes()
        if e["mode"] == "normalized":
            assert b"@VERSION@" in locked
            continue
        assert src.replace(b"\r\n", b"\n") == \
            locked.replace(b"\r\n", b"\n"), e["target"]
        if e["target"] != "packaging/brand_guard.py":  # 列旧名作禁令
            assert b"LiuHao" not in locked and b"liuhao" not in locked, \
                e["target"]
        assert b"/v1/accounts/backup" not in locked, e["target"]
        assert b"/v1/accounts/export" not in locked, e["target"]
        assert b"/v1/accounts/recovery/" b"local" not in locked, e["target"]


def test_delete_list_registers_r39_batch():
    doc = _show("docs/API196-DELETE-LIST-20261225.md").decode()
    assert "批 R39" in doc
    seg = doc.split("批 R39")[1][:1100]
    for token in ("44", "42", "归档留底", "重盖章", "Boss"):
        assert token in seg, token


def test_policy_lock_files_match_files_spec():
    # orphan-cluster10: policy.json 是 Boss 一眼清单, 必须与 FILES.json
    # 盖章清单同集; 退役/改名只改 FILES 不改 policy 会让拒绝出包清单
    # 指着死文件、漏掉现行 jarvis.iss。
    spec = _spec()
    policy = json.loads((ROOT / "release-lock/policy.json").read_bytes())
    refusal = policy["package_refusal"]
    assert set(refusal["lock_files"]) == {
        "release-lock/" + e["target"] for e in spec}
    for source in refusal["source_files"]:
        assert _show(source) is not None, source
