"""前端创建提醒/例程传 space_id（队列生产者诚实剩余接线）。

后端 POST /v1/reminders 与 /v1/routines 已支持可选 space_id 并
服务端验 membership；前端此前未传，Space 上下文创建仍落全局。
定版：当前 Space 创建带 space_id；全部空间/无 Space 不传该键
保持全局；adapter 兜底剥除空 space_id，防调用方误传 ""。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")


def test_adapter_strips_empty_space_id():
    assert "function withSpaceId(body)" in ADAPTER
    assert "else delete b.space_id;" in ADAPTER
    assert 'request("/v1/routines", { method: "POST", body: withSpaceId(body) })' in ADAPTER
    assert 'request("/v1/reminders", { method: "POST", body: withSpaceId(body) })' in ADAPTER


def test_index_passes_current_space_only():
    # 提醒：当前 Space 带 space_id，全部空间只传 text
    assert "A.createReminder(_sp?{text,space_id:_sp}:{text})" in INDEX
    # 例程：有当前 Space 才挂 space_id
    assert "if(_sp)_rb.space_id=_sp;" in INDEX
    assert "A.createRoutine(_rb)" in INDEX
    # 各创建面都取当前 Space 上下文（全部空间 curSpaceId()=undefined）：
    # pages35e 卡提醒/例程 + B 组提醒例程卡等，两面同口径；计数只设
    # 下限防回退，不随新增创建面漂移。
    assert INDEX.count("const _sp=curSpaceId();") >= 4
    # 旧无归属调用不得回退
    assert "A.createReminder({text})" not in INDEX
