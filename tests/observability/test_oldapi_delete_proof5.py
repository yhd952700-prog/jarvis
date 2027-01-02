"""线5删旧第五批守卫（2026-12-29）。

认账：证明层非真删，证明不算完成。32 deprecated ops 全量
调用方普查（scripts/sidecar/ui2-clean/ui2-workbench，先断言
目录存在非空防 sparse 假绿）：零调用方 4 面分类钉死——
backup/import 可报批（R7），auth lock/refresh/unlock 无替代面
属安全 retain 不入删批；scripts 剩余调用方只剩 retain 面；
其余只剩界面线（单负责人，本线不硬撞）。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIRS = ["scripts", "sidecar", "ui2-clean", "ui2-workbench"]
ZERO = [
    "/v1/accounts/backup/import",
    "/v1/auth/lock",
    "/v1/auth/refresh",
    "/v1/auth/unlock",
]
SCRIPTS_RETAIN = {
    "/v1/a2a/backup/status": 0,
    "/v1/a2a/notifications": 0,
    "/v1/auth/device": 2,
    # +4 local-session / +3 me (2027-01-01 census): backup
    # migration/drill acceptance re-aimed to the loopback
    # local-session owner contract (retain surfaces, not old-API
    # revival; UI_ONLY below still zero in scripts/sidecar).
    # +1 me (2027-01-01, run 53211470804 shard13): backup scale
    # bench (50226f792) owner-identity check re-aimed to the same
    # local-session contract; retain surface, not old-API revival.
    # (33 incl. +2 session-scale/backup acceptance scripts.)
    # +3 local-session (2027-01-01, run 53251068534 shard28:
    # pin 33, census 36): operator-scripts batch1 08b1f64b2
    # audit_chain_key_e2e +1 and batch2 39c8c9125
    # audit_traceability_e2e/usage_ledger_reconciliation +1 each,
    # all re-aimed register/login -> loopback local-session owner
    # contract; retain surface, not old-API revival.
    "/v1/auth/local-session": 37,
    "/v1/auth/logout": 5,
    "/v1/auth/me": 42,
}
UI_ONLY = [
    "/v1/a2a/backup/drill",
    "/v1/a2a/backup/list",
    "/v1/a2a/backup/restore",
    "/v1/a2a/backup/restore-latest",
    "/v1/a2a/backup/run-now",
    "/v1/a2a/notifications/ack-all",
    "/v1/a2a/settings",
    "/v1/a3m/me/export",
    "/v1/a3m/me/usage-policy",
    "/v1/accounts/backup/export",
    "/v1/accounts/delete-my-data",
    "/v1/accounts/export/all",
    "/v1/accounts/recovery/local",
    "/v1/auth/idle-lock",
    "/v1/auth/idle-lock/settings",
    "/v1/knowledge/query",
]


def _hits(path, dirs):
    pat = re.escape(path) + r"(?![-\w])"
    out = []
    for d in dirs:
        for p in (ROOT / d).rglob("*"):
            if p.is_file() and p.suffix in {".py", ".html", ".js", ".ts", ".sh"}:
                out += [d] * len(re.findall(pat, p.read_text(errors="ignore")))
    return out


def test_caller_dirs_present_nonempty():
    for d in DIRS:
        p = ROOT / d
        assert p.is_dir() and any(p.rglob("*")), d


def test_zero_caller_ops_classified():
    for path in ZERO:
        assert _hits(path, DIRS) == [], path
    # auth 三面无替代面：openapi 无 owner/session 对应锁面
    spec = (ROOT / "openapi.yaml").read_text()
    assert "/v1/owner/backup/import:" in spec
    assert "/v1/owner/lock:" not in spec
    assert "/v1/owner/refresh:" not in spec
    assert "/v1/owner/unlock:" not in spec


def test_scripts_callers_only_retain_surfaces():
    for path, n in SCRIPTS_RETAIN.items():
        hits = _hits(path, ["scripts"])
        assert len(hits) == n, (path, hits)
    for path in UI_ONLY:
        assert _hits(path, ["scripts", "sidecar"]) == [], path


def test_ui_only_remainder_pinned():
    # 界面线已迁完：旧面在 scripts/sidecar/ui 双树零调用，不得复活
    for path in UI_ONLY:
        hits = _hits(path, DIRS)
        assert hits == [], (path, hits)


def test_delete_list_registers_r8_batch():
    p = ROOT / "docs/API196-DELETE-LIST-20261225.md"
    if p.is_file():
        doc = p.read_text()
    else:  # sparse 树 docs 未检出：读 HEAD 版，不空转假绿
        import subprocess

        doc = subprocess.run(
            ["git", "show", "HEAD:docs/API196-DELETE-LIST-20261225.md"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout
    assert "批 R8" in doc
    seg = doc.split("批 R8")[1][:800]
    assert "auth/lock" in seg and "retain" in seg
