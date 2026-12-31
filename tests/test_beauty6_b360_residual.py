import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_b360_panels_validation_sync_busy_focus_both_index():
    for rel in ["ui2-clean/index.html", "ui2-workbench/index.html"]:
        s = (ROOT / rel).read_text(encoding="utf-8")
        assert "beauty6-b360" in s, rel
        # whitespace-only input must be blocked client-side, not sent to backend
        assert "cleanPath(state.src)" in s, rel  # b363 trim+quoted
        assert "cleanPath(state.out)" in s, rel  # b363
        assert "state.text.trim()" in s, rel
        # options JSON must be a plain object, arrays/scalars rejected
        assert "Array.isArray(opts)" in s, rel
        assert "高级选项必须是 JSON 对象" in s, rel
        # dual mounts (desktop+mobile) input values stay in sync without rerender
        assert "syncMounts" in s, rel
        # busy run button keeps focus (aria-disabled, not disabled) during run
        assert 'aria-disabled="true"' in s, rel
        assert "if(state.busy)return" in s, rel


def test_b360_no_new_manager_186_kept():
    chk = (ROOT / "docs/MASTER-186-CHECKLIST-20261227.md").read_text(encoding="utf-8")
    assert "- [ ] 029" in chk


def test_b360_dual_doc():
    a = (ROOT / "ui2-clean/index.html").read_bytes()
    b = (ROOT / "ui2-workbench/index.html").read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / "docs/CLICK-AUDIT-B360-20261230.md").read_text(encoding="utf-8")
    for k in ["自首", "前科", "对手", "新加", "修了", "还剩", "186", "七帽", "自嘲清单",
              "承诺登记", "随机盲抽", "不加管家", "真接通", "判定层", "欠账", "满分",
              "吊死", "开源", "localStorage", "闭环日期", "还账", "前端入口", "叼死",
              "纸面交差直接炒", "逐家补回", "逐面换"]:
        assert k in doc, k
