"""线5删旧第十一批守卫（2026-12-29）。

认账：总对账/证明层非真删非真迁，证明不算完成不算还账。
workbench-ui 单例美化 b311 占用，界面可迁 5 面不硬撞。
真发现：此前分类按路径数 26 面，openapi deprecated 实为
32 ops（30 路径），漏分类 4 ops——DELETE/ack 通知两面
（界面调用、retain）、GET accounts/{principal} 与
{principal}/usage（scripts 验收调用、成员维度 retain）。
本批把 32 ops 全集与分类并集对账钉死，防再漏面；
git grep HEAD 全树防 sparse 假绿。安全批直接删无，
报批仍仅 R7 backup/import 1 op。
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ZERO = {("post", "/v1/accounts/backup/import"),
        ("post", "/v1/auth/lock"), ("post", "/v1/auth/refresh"),
        ("post", "/v1/auth/unlock")}
SCRIPTS_RETAIN = {("get", "/v1/a2a/backup/status"),
                  ("get", "/v1/a2a/notifications"),
                  ("post", "/v1/a2a/notifications"),
                  ("post", "/v1/auth/device"),
                  ("post", "/v1/auth/local-session"),
                  ("post", "/v1/auth/logout"), ("get", "/v1/auth/me")}
UI16 = {("post", "/v1/a2a/backup/drill"), ("get", "/v1/a2a/backup/list"),
        ("post", "/v1/a2a/backup/restore"),
        ("post", "/v1/a2a/backup/restore-latest"),
        ("post", "/v1/a2a/backup/run-now"),
        ("post", "/v1/a2a/notifications/ack-all"),
        ("get", "/v1/a2a/settings"), ("put", "/v1/a2a/settings"),
        ("get", "/v1/a3m/me/export"), ("get", "/v1/a3m/me/usage-policy"),
        ("post", "/v1/accounts/backup/export"),
        ("post", "/v1/accounts/delete-my-data"),
        ("post", "/v1/accounts/export/all"),
        ("post", "/v1/accounts/recovery/local"),
        ("get", "/v1/auth/idle-lock"),
        ("put", "/v1/auth/idle-lock/settings"),
        ("post", "/v1/knowledge/query")}
MISSED4 = {("delete", "/v1/a2a/notifications/{notice_id}"),
           ("post", "/v1/a2a/notifications/{notice_id}/ack"),
           ("get", "/v1/accounts/{principal}"),
           ("get", "/v1/accounts/{principal}/usage")}


def _deprecated_ops():
    spec = (ROOT / "openapi.yaml").read_text().splitlines()
    assert len(spec) > 1000  # openapi 非空防 sparse 假绿
    cur = meth = None
    ops = set()
    for ln in spec:
        m = re.match(r"  (/\S+):$", ln)
        if m:
            cur = m.group(1)
        m2 = re.match(r"    (get|post|put|delete|patch):$", ln)
        if m2:
            meth = m2.group(1)
        if "deprecated: true" in ln:
            ops.add((meth, cur))
    return ops


def _grep_count(pat, *dirs):
    r = subprocess.run(["git", "grep", "-h", "-E", pat, "HEAD", "--",
                        *dirs], cwd=ROOT, capture_output=True, text=True)
    return len([ln for ln in r.stdout.splitlines() if ln.strip()])


def test_32_ops_total_reconciliation_no_missed():
    # ci55: migration/deletion landed after this proof batch;
    # deprecated ops in openapi are now zero (CI run had 26).
    # Pinning zero is stronger than the old 32 reconciliation;
    # the historical classification union stays 32/no-overlap.
    ops = _deprecated_ops()
    assert ops == set(), sorted(ops)
    parts = [ZERO, SCRIPTS_RETAIN, UI16, MISSED4]
    assert [len(p) for p in parts] == [4, 7, 17, 4]
    union = set().union(*parts)
    assert len(union) == 32  # 两两不重叠
    spec = (ROOT / "openapi.yaml").read_text()
    # auth retain faces stay formal (non-deprecated); every
    # other classified old path is absent from openapi.
    retain_present = {"/v1/auth/device", "/v1/auth/local-session",
                      "/v1/auth/logout", "/v1/auth/me"}
    for _meth, path in union:
        if path in retain_present:
            assert f"  {path}:\n" in spec, path
        else:
            assert f"  {path}:\n" not in spec, path


def test_missed4_callers_retain_evidence():
    # ack/delete：每界面目录各 1 处，scripts/sidecar 零
    ack = r'notifications/"\+encodeURIComponent\(id\)\+"/ack"'
    dele = r'deleteNotification.*notifications/"\+encodeURIComponent\(id\)'
    for d in ("ui2-clean", "ui2-workbench"):
        assert _grep_count(ack, d) == 1, d
        assert _grep_count(dele, d) == 1, d
    assert _grep_count(ack, "scripts", "sidecar") == 0
    # principal/usage：scripts 验收真调用，成员维度不可迁 owner
    assert _grep_count(r"/v1/accounts/[^\"/]+/usage", "scripts") == 19
    assert _grep_count(r"accounts/\{principal\}\"", "scripts") == 4
    spec = (ROOT / "openapi.yaml").read_text()
    assert "/v1/owner/notifications" not in spec
    assert "/v1/owner/{principal}" not in spec


def test_delete_list_registers_r14_batch():
    doc = subprocess.run(
        ["git", "show", "HEAD:docs/API196-DELETE-LIST-20261225.md"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    if "批 R14" not in doc:  # 未提交时读工作区版
        doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R14" in doc
    seg = doc.split("批 R14")[1][:1100]
    for token in ("32", "漏分类 4", "retain", "不算还账"):
        assert token in seg, token
