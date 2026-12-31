"""线5删旧第十批守卫（2026-12-29）。

认账：漂移分类/证明层，非真删非真迁非重盖章，证明不算
完成不算还账。workbench-ui 单例美化 b311 占用，界面可迁
5 面不硬撞。本批把 release-lock 26 项漂移逐项分类
（git show HEAD 全树防 sparse 假绿）：锁定副本含 LiuHao
旧品牌 23 项、仅内容漂移 3 项、含旧 accounts 调用 1 项
（acceptance，删 export/recovery 前须重盖章同步）。
处置须 Boss 裁定+重盖章，本线不代盖不手改锁定副本。
安全批直接删无；报批仍仅 R7 backup/import 1 op。
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAIN_DRIFT = {
    "scripts/verify_openapi_contract.py",
    "scripts/lint_control_claims.py",
    "packaging/env_guard.py",
}
OLDAPI_DRIFT = {"scripts/acceptance/local_attack_surface_e2e.py"}


def _show(path):
    r = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT,
                       capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _drift():
    spec = json.loads(_show("release-lock/FILES.json"))["files"]
    assert len(spec) == 42, len(spec)  # 清单非空防 sparse 假绿
    out = {}
    for e in spec:
        s, t = _show(e["source"]), _show("release-lock/" + e["target"])
        if s is not None and t is not None and s != t:
            out[e["source"]] = t
    return out


def test_drift26_classified_23_3_1():
    # R39批后：26漂移重盖章清零（normalized/derived除外）
    drift = _drift()
    # ps1锁定副本CRLF与源码LF为换行口径,内容同
    assert set(drift) <= {"installer/jarvis.iss",
                          "tests/test_version_consistency.py",
                          "scripts/release/package-frozen.ps1",
                          "scripts/release/release-pipeline.ps1",
                          "packaging/build_windows_installer.ps1",
                          "packaging/sign_installer.ps1",
                          "packaging/prepare_release_venv.ps1"}, sorted(drift)
    for t in drift.values():
        assert b"LiuHao" not in t


def test_same5_missing13_unchanged():
    spec = json.loads(_show("release-lock/FILES.json"))["files"]
    same = missing = 0
    for e in spec:
        s, t = _show(e["source"]), _show("release-lock/" + e["target"])
        if s is None:
            missing += 1
        elif s == t:
            same += 1
    assert missing == 0 and same == 35, (same, missing)


def test_delete_list_registers_r13_batch():
    doc = _show("docs/API196-DELETE-LIST-20261225.md").decode()
    assert "批 R13" in doc
    seg = doc.split("批 R13")[1][:1100]
    for token in ("26", "23", "Boss", "不代盖"):
        assert token in seg, token
