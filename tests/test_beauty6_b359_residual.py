import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_b359_panels_empty_overflow_focus_both_index():
    for rel in ["ui2-clean/index.html", "ui2-workbench/index.html"]:
        s = (ROOT / rel).read_text(encoding="utf-8")
        assert "beauty6-b359" in s, rel
        # long unbroken title/id must not overflow the card
        assert "overflow-wrap:anywhere" in s, rel
        assert "minmax(min(220px,100%),1fr)" in s, rel
        # empty search result must say so, not a blank list
        assert "没找到符合的真活工具" in s, rel
        assert "没找到符合的文字工具" in s, rel
        # focus returns to the run button after run/validation re-render
        assert "focusRun" in s, rel
        assert "focusReload" in s, rel


def test_b359_no_new_manager_186_kept():
    chk = (ROOT / "docs/MASTER-186-CHECKLIST-20261227.md").read_text(encoding="utf-8")
    assert "- [ ] 029" in chk


def test_b359_dual_doc():
    a = (ROOT / "ui2-clean/index.html").read_bytes()
    b = (ROOT / "ui2-workbench/index.html").read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / "docs/CLICK-AUDIT-B359-20261230.md").read_text(encoding="utf-8")
    for k in ["自首", "前科", "对手", "新加", "修了", "还剩", "186", "七帽", "自嘲清单",
              "承诺登记", "随机盲抽", "不加管家", "真接通", "判定层", "欠账", "满分",
              "吊死", "开源", "localStorage", "闭环日期", "还账", "前端入口", "叼死"]:
        assert k in doc, k
