"""第五轮美化批3守卫：Paperclip E UI wake/dispatch 状态投影。"""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
INDEX=(ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")
ISLAND=(ROOT/"frontend/src/workbench/task-island.tsx").read_text(encoding="utf-8")
def test_dispatch_status_adapter():
    assert '"/dispatch"+qsOf' in INDEX
    assert "getDispatchStatus: getDispatchStatus" in INDEX
    # dispatch 读取失败诚实缺席，不编造状态
    assert "getDispatchStatus(id,spaceId()).catch(function(){return null})" in INDEX
def test_wake_projection_labels():
    for s in ["已认领执行中","排队唤醒等待顺延","合并唤醒","wakeLabel"]:
        assert s in INDEX
    assert "snap.detail.wakeLabel" in ISLAND
    assert "执行认领" in ISLAND
