"""ci25-frontend exact locks: tokenized literals + restored copy.

CI 52175933416 frontend shard. Shape unchanged; these locks keep
the design-token/copy regressions from returning silently.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
WB = ROOT / "frontend/src/workbench"


def test_ci25_tokenized_literals_stay_tokenized():
    for gone in ("padding-right:52px", "padding-block:150px",
                 "z-index:5}", "gap:6px", "linear-gradient(90deg,#000"):
        assert gone not in INDEX, gone
    assert "padding-right:var(--ctl-lg)" in INDEX
    assert "outline:3px solid var(--veil-3)" in INDEX


def test_ci25_restored_copy_markers():
    assert "不放假画面" in INDEX
    assert "不冒充已渲染" in INDEX
    assert 'wkBtn("file-detail-close","关闭详情")' in INDEX
    assert "还没连接后端：连接状态以连接后为准" in (
        WB / "apps-island.tsx").read_text(encoding="utf-8")
    assert 'aria-label="关闭详情"' in (
        WB / "task-island.tsx").read_text(encoding="utf-8")
