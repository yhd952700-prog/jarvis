"""线5删旧第三批守卫（2026-12-29）。

认账：真迁移层（scripts 调用方迁 owner 正式面），非删面
（Hughes批前不删）。纠正第二批：sparse 树缺 scripts 时
rglob 空转假绿——本守卫先断言调用方目录存在且非空。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD = [r"/v1/accounts/backup/export(?![-\w])",
       r"/v1/accounts/backup/import(?![-\w])",
       r"/v1/accounts/recovery/local(?![-\w])"]
ALT = ["/v1/owner/backup/export:", "/v1/owner/backup/import:",
       "/v1/owner/recovery/local:"]


def test_caller_dirs_present_nonempty():
    for d in ["scripts", "ui2-clean", "ui2-workbench"]:
        p = ROOT / d
        assert p.is_dir() and any(p.rglob("*")), d


def test_scripts_migrated_to_owner_surface():
    for pat in OLD:
        for p in (ROOT / "scripts").rglob("*.py"):
            assert not re.search(pat, p.read_text(errors="ignore")), (pat, p)
    spec = (ROOT / "openapi.yaml").read_text()
    for alt in ALT:
        assert alt in spec


def test_delete_list_registers_r6_batch():
    doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R6" in doc and "scripts" in doc.split("批 R6")[1][:400]
