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
    # b71: Hughes nodded, beauty 001-006 sitewide; beauty batches
    # b122-b140 checked off more with per-item evidence notes in the
    # doc (23 at public f92530221 / CI 52339419429, 29 at ci36 head).
    # Exact checked set, not just a count: checking a new item must
    # update this list in the same batch (配套同轮), and unchecking
    # or swapping an item fails here instead of passing on count.
    checked = [int(n) for n in
               re.findall(r"^- \[x\] (\d{3}) ", text, re.M)]
    assert checked == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17,
                       18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 30, 31, 32, 33, 34, 35, 36,
                       37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186], checked
    assert "- [~]" not in text
    assert "b71" in text


def test_inline_confirm_single_instance():
    host = HOST.read_text(encoding="utf-8")
    assert "beauty6-b67" in host
    seg = host.split("window.inlineConfirm=function(msg){", 1)[1][:900]
    assert "__icOpen" in seg
    assert "resolve(false)" in seg
