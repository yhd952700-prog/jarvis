"""线5删旧第十五批守卫（2026-12-29）。

认账：删除批准备/证明层，非真删，证明不算完成不算还账。
迁完5面+R7 backup/import共6面删除批范围钉死：
界面调用方零残留；release-lock仅export1+recovery3
旧调用为重盖章前阻断项；其余残留为生成物/登记行，
批删时同步清。Hughes批前一条不删，不代盖章。
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD6 = ["/v1/accounts/backup/export", "/v1/accounts/backup/import",
        "/v1/accounts/delete-my-data", "/v1/accounts/recovery/local",
        "/v1/accounts/export/all", "/v1/knowledge/query"]


def _grep_count(path, pathspec):
    out = subprocess.run(
        ["git", "grep", "-F", path, "HEAD", "--", pathspec],
        cwd=ROOT, capture_output=True, text=True)
    lines = [ln for ln in out.stdout.splitlines() if ln.strip()]
    assert lines or out.returncode in (0, 1), out.stderr
    return len(lines)


def test_ui_callers_zero_for_delete_batch():
    for ui in ("ui2-workbench/index.html", "ui2-clean/index.html"):
        text = (ROOT / ui).read_text(errors="ignore")
        assert len(text) > 100000, ui
        for old in OLD6:
            assert old not in text, (ui, old)


def test_release_lock_blockers_only_export_recovery():
    counts = {p: _grep_count(p, "release-lock") for p in OLD6}
    assert counts["/v1/accounts/backup/export"] == 1, counts
    assert counts["/v1/accounts/recovery/local"] == 3, counts
    for p in OLD6:
        if "backup/export" not in p and "recovery" not in p:
            assert counts[p] == 0, counts


def test_delete_list_registers_r18_batch():
    doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R18" in doc
    seg = doc.split("批 R18")[1][:1400]
    for token in ("6 面", "release-lock", "不算还账", "批前不删"):
        assert token in seg, token
