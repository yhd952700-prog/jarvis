"""第五轮美化批5守卫：设置深搜锚点+审批返回上下文+长列表截断明示。"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SET = (ROOT/"frontend/src/workbench/settings-island.tsx").read_text(encoding="utf-8")
ISL = (ROOT/"frontend/src/workbench/islands.tsx").read_text(encoding="utf-8")
CARDS = (ROOT/"frontend/src/workbench/cards-island.tsx").read_text(encoding="utf-8")
COMP = (ROOT/"frontend/src/workbench/computer-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")

def test_settings_deep_search_anchors():
    assert "SET_ANCHORS" in SET and 'aria-label="搜索设置"' in SET
    for fold in ["pair","pwa","point","system","data"]:
        assert f'fold: "{fold}"' in SET
    assert "scrollIntoView" in SET and "set-anchor-hit" in SET
    assert ".set-search" in INDEX

def test_approval_return_context():
    assert "focusAfterApproval" in ISL
    assert "data-approval-id={a.requestId}" in ISL
    assert ISL.count("focusAfterApproval(a.requestId)") == 2

def test_long_list_truncation_stated():
    assert "snap.tasks.length > 8" in CARDS and "这里先显示 8 个" in CARDS
    assert "snap.activityRows.length > 8" in COMP and "这里先显示 8 条" in COMP
