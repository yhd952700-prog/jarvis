"""beauty6-b67 guards: Hughes-approved 186-item master checklist + confirm guard.

186 items registered 001-186 (beauty70 + logic58 + function43 + base15),
beauty 001-006 comparison-pending, nothing claimed done. Inline confirm is
single-instance: double-clicking a mutating settings act must not stack two
confirm dialogs that can both be confirmed into duplicate execution.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/MASTER-186-CHECKLIST-20261227.md"
HOST = ROOT / "ui2-clean/index.html"


def test_master186_numbered_001_to_186():
    text = DOC.read_text(encoding="utf-8")
    nums = [int(n) for n in re.findall(r"^- \[[ x~]\] (\d{3}) ", text, re.M)]
    assert nums == list(range(1, 187))


def test_master186_sections_and_no_fake_done():
    text = DOC.read_text(encoding="utf-8")
    for head in ("美化70", "逻辑58·不合理8", "逻辑58·聪明12", "逻辑58·规模10",
                 "逻辑58·安全兜底10", "逻辑58·极端18", "功能43·管事干活盯着变强17",
                 "功能43·连接外面16", "功能43·协作10", "底子15"):
        assert head in text, head
    # b71: Hughes nodded, beauty 001-006 sitewide; later beauty
    # batches checked off 10 more (17 at ci34 rebase head).
    assert text.count("- [x]") == 17
    assert "- [~]" not in text
    assert "b71" in text


def test_inline_confirm_single_instance():
    host = HOST.read_text(encoding="utf-8")
    assert "beauty6-b67" in host
    seg = host.split("window.inlineConfirm=function(msg){", 1)[1][:900]
    assert "__icOpen" in seg
    assert "resolve(false)" in seg
