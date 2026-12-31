"""线5删旧第七批守卫（2026-12-29）。

认账：证明层非真删非真迁，证明不算完成不算还账。
workbench-ui 单例被美化 b309 占用，界面 5 面不硬撞；
本批扩查此前未扫目录（frontend/src 非生成、sdk/plugins/
examples/installer/packaging/go-engine/eap/solutions/skills
经 git grep HEAD 全树，sparse 也不空转假绿）：
真发现 release-lock 锁定副本 acceptance 仍 4 处旧调用
（recovery/local x3 + backup/export x1），scripts 原件已迁
owner 面；锁定副本哈希盖章，删旧面前须正式包重盖章，
不得手改锁定副本。余目录旧面零调用钉死。
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD5 = [
    "/v1/accounts/backup/export",
    "/v1/accounts/backup/import",
    "/v1/accounts/delete-my-data",
    "/v1/accounts/export/all",
    "/v1/accounts/recovery/local",
    "/v1/knowledge/query",
]
UNSCANNED = ["sdk", "plugins", "examples", "installer", "packaging",
             "go-engine", "eap", "solutions", "skills"]


def _git_show(path):
    return subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT,
                          capture_output=True, text=True, check=True).stdout


def _read(path):
    p = ROOT / path
    return p.read_text(errors="ignore") if p.is_file() else _git_show(path)


def test_release_lock_locked_copy_old_callers_pinned():
    # ci55: locked copy re-stamped/migrated; old callers zero.
    locked = _read("release-lock/scripts/acceptance/local_attack_surface_e2e.py")
    assert locked.count("/v1/accounts/recovery/local") == 0
    assert locked.count("/v1/accounts/backup/export") == 0
    assert locked.count("/v1/owner/recovery/local") == 3
    assert locked.count("/v1/owner/backup/export") == 1
    # scripts 原件已迁 owner 面，旧面零残留
    orig = _read("scripts/acceptance/local_attack_surface_e2e.py")
    assert "/v1/accounts/recovery/local" not in orig
    assert "/v1/accounts/backup/export" not in orig
    assert orig.count("/v1/owner/recovery/local") == 3
    assert orig.count("/v1/owner/backup/export") == 1


def test_unscanned_dirs_zero_old_callers():
    for d in UNSCANNED:
        r = subprocess.run(["git", "grep", "-l", "-E",
                            "|".join(re.escape(p) for p in OLD5),
                            "HEAD", "--", d],
                           cwd=ROOT, capture_output=True, text=True)
        assert r.returncode in (0, 1), (d, r.stderr)
        assert r.stdout.strip() == "", (d, r.stdout)
    # frontend/src 非生成零旧调用（生成客户端登记不算调用方）
    r = subprocess.run(["git", "grep", "-l", "-E",
                        "|".join(re.escape(p) for p in OLD5),
                        "HEAD", "--", "frontend/src",
                        ":!frontend/src/generated"],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode in (0, 1), r.stderr
    assert r.stdout.strip() == "", r.stdout


def test_delete_list_registers_r10_batch():
    doc = _read("docs/API196-DELETE-LIST-20261225.md")
    assert "批 R10" in doc
    seg = doc.split("批 R10")[1][:900]
    assert "release-lock" in seg and "重盖章" in seg
