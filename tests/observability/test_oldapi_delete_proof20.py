"""线5删旧第二十批守卫（2026-12-29）。

认账：真清回潮 + 过期守卫配套更新 + 删除批彩排证明层，
非真删，证明不算完成不算还账。Hughes 批前旧 6 面仍在位，
不手改生成物、不代盖章。彩排在隔离树真删 6 面跑守卫后还原，
结果登记批 R23，批了按同清单一键执行。
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD6 = [r"accounts/backup/export(?![-\w])", r"accounts/backup/import(?![-\w])",
        r"accounts/delete-my-data(?![-\w])", r"accounts/recovery/local(?![-\w])",
        r"accounts/export/all(?![-\w])", r"knowledge/query(?![-\w])"]
MIGRATED5 = ["/v1/accounts/backup/export", "/v1/accounts/delete-my-data",
             "/v1/accounts/export/all", "/v1/accounts/recovery/local",
             "/v1/knowledge/query"]


def _grep(pat, *dirs):
    r = subprocess.run(["git", "grep", "-h", "-E", pat, "HEAD", "--", *dirs],
                       cwd=ROOT, capture_output=True, text=True)
    return [ln for ln in r.stdout.splitlines() if ln.strip()]


def test_fe30_comment_no_old_surface_literal():
    text = (ROOT / "tests/test_fe30_adapter_dedupe.py").read_text(
        encoding="utf-8", errors="ignore")
    assert len(text) > 10000
    assert not any(re.search(f, text) for f in OLD6)


def test_ui_migrated5_zero_callsites():
    for d in ("ui2-clean", "ui2-workbench"):
        p = ROOT / d
        assert p.is_dir() and any(p.rglob("*")), d
        for path in MIGRATED5:
            assert _grep(re.escape(path) + r"(?![-\w])", d) == [], (path, d)


def test_old6_deleted_after_hughes_approval():  # 2026-12-29批真删配套
    spec = (ROOT / "openapi.yaml").read_text()
    assert len(spec) > 1000
    for path in MIGRATED5 + ["/v1/accounts/backup/import"]:
        assert f"  {path}:" not in spec, path
    for path in ("/v1/owner/backup/export", "/v1/owner/backup/import",
                 "/v1/owner/delete-my-data", "/v1/owner/export/all",
                 "/v1/owner/recovery/local", "/v1/knowledge/search"):
        assert f"{path}:" in spec, path


def test_delete_list_registers_r23_rehearsal():
    doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text(
        encoding="utf-8", errors="ignore")
    assert "批 R23" in doc
    seg = doc.split("批 R23")[1][:1400]
    for token in ("彩排", "还原", "Hughes", "不算还账"):
        assert token in seg, token
