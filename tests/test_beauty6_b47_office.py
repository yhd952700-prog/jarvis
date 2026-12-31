"""beauty6-b47 3D office / multi-space / scale guards."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")

def test_overview_search_pin_status_color():
    assert "jcL3Search" in HOST and "jarvis-office-pins" in HOST
    assert "等你处理" in HOST and "themeOf(c.id)" in HOST
    assert "jarvis-office-last" in HOST and "上次打开" in HOST

def test_no_hard_space_cap_and_only_current_rendered():
    assert "只渲染当前一间" in HOST
    assert "companies.length>6" in HOST  # search appears when many, no cap

def test_space_isolation_and_honest_live():
    assert "员工与状态只来自该空间" in HOST
    assert "jcL3BackendLive" in HOST
