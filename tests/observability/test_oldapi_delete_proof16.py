"""线5删旧第十六批守卫（2026-12-29）。

认账：测试调用方盘点/证明层，非真删，证明不算完成不算还账。
删除批6面界面零残留后，tests/ 内仍有行为/适配器测试直调旧面，
批删前须同批迁 owner/search 或随删面改断言，否则删面即红测试。
生产调用方目录（scripts/sidecar/sdk/plugins/examples/installer/
packaging/frontend非生成/ui2双index）6面零命中钉死防回潮。
Hughes批前一条不删，不代盖章。
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD6 = ["accounts/backup/export", "accounts/backup/import",
        "accounts/delete-my-data", "accounts/recovery/local",
        "accounts/export/all", "knowledge/query"]
# tests/ 内非 proof 守卫的旧面命中行数（2026-12-29 实测钉死，只许降）
TEST_HITS = {"accounts/backup/export": 15, "accounts/backup/import": 5,
             "accounts/delete-my-data": 4, "accounts/recovery/local": 31,
             "accounts/export/all": 1, "knowledge/query": 6}
PROD_DIRS = ["scripts", "sidecar", "sdk", "plugins", "examples",
             "installer", "packaging", "ui2-clean", "ui2-workbench"]


def _grep_lines(fragment, pathspecs):
    out = subprocess.run(
        ["git", "grep", "-F", fragment, "HEAD", "--"] + pathspecs,
        cwd=ROOT, capture_output=True, text=True)
    assert out.returncode in (0, 1), out.stderr
    return [ln for ln in out.stdout.splitlines() if ln.strip()]


def test_prod_caller_dirs_zero_for_delete_batch():
    for frag in OLD6:
        lines = _grep_lines(frag, PROD_DIRS)
        assert lines == [], (frag, lines[:5])
    # frontend 非生成源同样零（生成客户端批删时再生）
    for frag in OLD6:
        lines = [ln for ln in _grep_lines(frag, ["frontend/src"])
                 if "generated/api-client" not in ln]
        assert lines == [], (frag, lines[:5])


def test_test_callers_pinned_not_growing():
    for frag, cap in TEST_HITS.items():
        lines = [ln for ln in _grep_lines(frag, ["tests"])
                 if "test_oldapi_delete_proof" not in ln]
        assert 0 <= len(lines) <= cap, (frag, len(lines), cap)


def test_delete_list_registers_r19_batch():
    doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R19" in doc
    seg = doc.split("批 R19")[1][:1600]
    for token in ("测试调用方", "62", "不算还账", "批前不删"):
        assert token in seg, token
