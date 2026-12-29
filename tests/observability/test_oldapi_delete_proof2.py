"""线5删旧下一批删除证明守卫（2026-12-29）。

认账：证明层，非真删（Hughes批前不删）。两 deprecated 旧面
零真实调用方 + owner 正式替代面在位，钉死防调用方回潮；
删除须 Hughes 一次批，见 docs/API196-DELETE-LIST-20261225.md R5。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATTERNS = [r"/v1/accounts/backup/import(?![-\w])"]  # R6纠正: {principal}/usage有scripts成员维度调用方,owner/usage只查自己不可迁,retain
ALT = ["/v1/owner/backup/import:", "/v1/owner/usage:"]
CALLER_DIRS = ["ui2-workbench", "ui2-clean", "src/desktop", "sidecar", "scripts"]


def test_zero_real_callers_and_alternatives_present():
    for d in CALLER_DIRS:
        assert (ROOT / d).is_dir() and any((ROOT / d).rglob("*")), d
    for pat in PATTERNS:
        for d in CALLER_DIRS:
            for p in (ROOT / d).rglob("*"):
                if p.is_file() and p.suffix in {".html", ".js", ".ts", ".py"}:
                    assert not re.search(pat, p.read_text(errors="ignore")), (pat, p)
    spec = (ROOT / "openapi.yaml").read_text()
    for alt in ALT:
        assert alt in spec


def test_delete_list_registers_r5_batch():
    doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R5" in doc and "accounts/backup/import" in doc
