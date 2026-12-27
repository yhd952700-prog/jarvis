"""证据链前端呈现接线契约（分片 B）。

守四件事：适配器单通道真路径、宿主双面板挂载、岛屿四态文案
（支持/冲突并排/查不到/未接通分开）、无 Mock 假证据。
后端账本归分片 A；A 未合并时前端对 404 明示未接通。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEX = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
ISLAND = (ROOT / "frontend" / "src" / "workbench"
          / "evidence-island.tsx").read_text(encoding="utf-8")


def test_adapter_single_channel():
    assert 'request("/v1/evidence"' in INDEX
    assert "listEvidence: listEvidence" in INDEX
    # 页面代码不写后端路径：证据路径只在适配器段出现
    # （ci-am 2026-12-23 iface 接线后适配器 6 方法：
    # list/status/runs/get-run/create-run/research，页面零直写）
    assert INDEX.count("/v1/evidence") == 6


def test_host_mounts_both_panels():
    # ci-i定版: standalone evidence cards removed as duplicate
    # overlap (workbench_gate FORBIDDEN bc/phEvidenceIsland);
    # adapter channel + island component retained for成果区 entry
    # (UI-owner gap listed in JOURNAL-ci-f I片C).
    assert '"bcEvidenceIsland"' not in INDEX
    assert '"phEvidenceIsland"' not in INDEX
    assert "listEvidence" in INDEX


def test_island_states_and_badges():
    for marker in ("有来源支持", "来源冲突", "查不到", "未核实",
                   "一手来源", "权威来源", "二手来源", "社区来源",
                   # deep-beauty7 (ec324fd96) 文案定版：证据链→结论证据，
                   # 与 test_deep_beauty7_guards 及编译产物 secondary-islands 同步
                   "证据暂时读不到", "可能是证据功能还没接通，或你不在当前空间里",
                   "未选择空间", "查不到证据记录",
                   "jc-ev-compare", "看原文里的话", "收起原文", "查看文件版本",
                   "查看截图引用"):
        assert marker in ISLAND, marker
    # 来源链接新窗口打开原文
    assert 'target="_blank"' in ISLAND
    assert "noopener" in ISLAND


def test_no_mock_evidence():
    for banned in ("mock", "Mock", "假证据数据", "example.com"):
        assert banned not in ISLAND
