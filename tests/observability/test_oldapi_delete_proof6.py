"""线5删旧第六批守卫（2026-12-29）。

认账：迁移准备/证明层非真删非真迁，证明不算完成。
workbench-ui 单例被美化线占用，本线不硬撞界面文件；
16 面界面调用方逐面分类钉死：5 面已由界面单负责人真迁
owner/search（R17，调用点归零，2026-12-29 线5第二十批配套更新），
11 面无替代面属 retain（a2a/a3m/auth idle-lock，删了砍能力）。
调用点计数钉死防回潮/防 sparse 假绿（目录先断言非空）。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# path -> (每界面目录调用点数, 替代面或 None=retain)
UI16 = {
    # ci55: proof38-43 migrated a2a/a3m/auth faces to /v1/me/*
    "/v1/a2a/backup/drill": (0, "/v1/me/backup/drill"),
    "/v1/a2a/backup/list": (0, "/v1/me/backup/list"),
    "/v1/a2a/backup/restore": (0, "/v1/me/backup/restore"),
    "/v1/a2a/backup/restore-latest": (0, "/v1/me/backup/restore-latest"),
    "/v1/a2a/backup/run-now": (0, "/v1/me/backup/run-now"),
    "/v1/a2a/notifications/ack-all": (0, "/v1/me/notifications/ack-all"),
    "/v1/a2a/settings": (0, "/v1/me/settings"),
    "/v1/a3m/me/export": (0, "/v1/me/export"),
    "/v1/a3m/me/usage-policy": (0, "/v1/me/usage-policy"),
    "/v1/accounts/backup/export": (0, "/v1/owner/backup/export"),
    "/v1/accounts/delete-my-data": (0, "/v1/owner/delete-my-data"),
    "/v1/accounts/export/all": (0, "/v1/owner/export/all"),
    "/v1/accounts/recovery/local": (0, "/v1/owner/recovery/local"),
    "/v1/auth/idle-lock": (0, "/v1/me/session/idle-lock"),
    "/v1/auth/idle-lock/settings": (0, "/v1/me/session/idle-lock/settings"),
    "/v1/knowledge/query": (0, "/v1/knowledge/search"),
}


def _count(path, d):
    pat = re.escape(path) + r"(?![-\w])"
    n = 0
    for p in (ROOT / d).rglob("*"):
        if p.is_file() and p.suffix in {".html", ".js", ".ts"}:
            n += len(re.findall(pat, p.read_text(errors="ignore")))
    return n


def test_ui_dirs_present_nonempty():
    for d in ["ui2-clean", "ui2-workbench", "scripts", "sidecar"]:
        p = ROOT / d
        assert p.is_dir() and any(p.rglob("*")), d


def test_ui16_callsite_counts_pinned():
    for path, (n, _alt) in UI16.items():
        for d in ["ui2-clean", "ui2-workbench"]:
            assert _count(path, d) == n, (path, d)


def test_migratable5_replacements_in_openapi():
    spec = (ROOT / "openapi.yaml").read_text()
    mig = {k: v[1] for k, v in UI16.items() if v[1]}
    assert len(mig) == 16  # ci55 all16 migrated
    for old, new in mig.items():
        assert f"{new}:" in spec, (old, new)


def test_retain11_no_owner_replacement():
    spec = (ROOT / "openapi.yaml").read_text()
    retain = [k for k, v in UI16.items() if v[1] is None]
    assert len(retain) == 0  # ci55 no retain left
    for fake in ["/v1/owner/backup/drill:", "/v1/owner/settings:",
                 "/v1/owner/idle-lock:", "/v1/owner/me/export:"]:
        assert fake not in spec, fake


def test_delete_list_registers_r9_batch():
    p = ROOT / "docs/API196-DELETE-LIST-20261225.md"
    if p.is_file():
        doc = p.read_text()
    else:
        import subprocess
        doc = subprocess.run(
            ["git", "show", "HEAD:docs/API196-DELETE-LIST-20261225.md"],
            cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert "批 R9" in doc
    seg = doc.split("批 R9")[1][:900]
    assert "knowledge/query" in seg and "retain" in seg
