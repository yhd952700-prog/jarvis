"""产品界面接后端规格守卫（2026-12-25）：长列表/toast/批量结果。

后端规格 src/common/pagination.py、toast_spec.py、batch_result.py
的界面面：截断明示+加载更多、toast 堆叠上限5/溢出进通知中心/
dedupe 计数/level TTL、批量部分成功面+失败逐项+重试失败项。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
DT = (ROOT / "frontend/src/workbench/data-table.tsx").read_text(encoding="utf-8")
TI = (ROOT / "frontend/src/workbench/task-island.tsx").read_text(encoding="utf-8")


def test_long_list_truncation_and_load_more():
    # DataTable 单权威：共N条已加载未加载完明示 + 加载更多
    assert "未加载完" in DT and "加载更多" in DT and "serverTotal" in DT
    assert "hasMore" in DT and "onLoadMore" in DT
    # 任务岛传后端 total，旧「本页显最近50件」单行已删（不双写）
    assert "serverTotal={snap.live ? snap.total ?? null : null}" in TI
    assert "本页显最近 50 件" not in TI
    # adapter 带 offset，宿主追加去重
    assert '["offset",offset||0]' in HTML
    assert "onLoadMoreTasks:function()" in HTML
    assert "st.tasks.length>=st.total" in HTML


def test_toast_stack_dedupe_overflow_center():
    # 堆叠上限5，溢出与过期进本地通知中心不静默丢
    assert "while(toasts.length>5)" in HTML
    assert "localCenter.unshift" in HTML
    assert 'kind==="toast"?"提示"' in HTML
    # dedupe 合并计数
    assert "dup.count=(dup.count||1)+1" in HTML
    assert "dup.count++" in HTML
    # level TTL 与 toast_spec 一致，error role=alert
    assert "{info:5000,success:5000,warning:8000,error:12000}" in HTML
    assert "bad?12000:2600" in HTML


def test_batch_partial_success_surface():
    # DataTable 结果面：成功/失败/跳过计数、失败逐项、重试失败项
    assert "重试失败项" in DT and "retryableIds" in DT
    assert 'shown.result.failed ? "alert" : "status"' in DT
    # 宿主批量取消逐项收集，首败不停、已成功不吞
    assert 'items.push({id:id,status:"error"' in HTML
    assert "批量取消部分失败" in HTML
    assert '"partial"' in HTML
    # 确认流首点不清选（旧 setSelection({}) 使确认键禁用）
    assert "a.onRun(selectedIds); setSelection({})" not in DT
