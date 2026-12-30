import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_b363_stale_msg_focus_restore_quoted_path_both_index():
    for rel in ["ui2-clean/index.html", "ui2-workbench/index.html"]:
        s = (ROOT / rel).read_text(encoding="utf-8")
        assert "beauty6-b363" in s, rel
        # editing inputs clears stale completion/validation msg, both panels
        assert s.count("clearMsg()") >= 2, rel
        assert 'data-rj-msg="1"' in s, rel
        assert 'data-tt-msg="1"' in s, rel
        # async render preserves focus+caret instead of dropping to BODY
        assert s.count("function captureFocus()") == 2, rel
        assert s.count("function restoreFocus(cap)") == 2, rel
        # Windows copy-as-path surrounding quotes stripped before send/compare
        assert "function cleanPath(p)" in s, rel
        assert "normPath(cleanPath(state.src))===normPath(cleanPath(state.out))" in s, rel
        assert "runRealJob(id,cleanPath(state.src),cleanPath(state.out))" in s, rel


def test_b363_no_new_manager_186_kept():
    chk = (ROOT / "docs/MASTER-186-CHECKLIST-20261227.md").read_text(encoding="utf-8")
    assert "- [ ] 029" in chk


def test_b363_dual_doc():
    a = (ROOT / "ui2-clean/index.html").read_bytes()
    b = (ROOT / "ui2-workbench/index.html").read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / "docs/CLICK-AUDIT-B363-20261230.md").read_text(encoding="utf-8")
    for k in ["自首", "前科", "对手", "新加", "修了", "还剩", "186", "七帽", "自嘲清单",
              "承诺登记", "随机盲抽", "不加管家", "真接通", "判定层", "欠账", "满分",
              "吊死", "开源", "localStorage", "闭环日期", "还账", "前端入口", "叼死",
              "纸面交差直接炒", "逐家补回", "逐面换", "成本", "越界", "主人眼睛"]:
        assert k in doc, k
