"""B-13/B-14/B-15/B-16/B-17 唯一权威登记守卫（接管分片 D）。

只锁登记制度与 integration 现行事实：每域恰好一个 authority、
非权威面写保留理由与清除计划、登记不预写未落地行为（分片
A/B/C 与 B-13/14/17 行为批待办在登记内如实标注）。
"""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def test_registry_one_authority_per_domain():
    from src.common.governance_authority import AUTHORITY_REGISTRY

    for domain in ("model", "connector", "event",
                   "employee_identity", "dual_engine"):
        auth = [k for k, v in AUTHORITY_REGISTRY[domain].items()
                if v["role"] == "authority"]
        assert len(auth) == 1, (domain, auth)
        for entry in AUTHORITY_REGISTRY[domain].values():
            assert entry["code"] and entry["write"] and entry["read"]
            if entry["role"] != "authority":
                assert entry["retain_reason"] and entry["clear_plan"]


def test_registry_does_not_prewrite_unlanded_behavior():
    """登记诚实门：integration 尚无 api_usage/langgraph 删除/
    team 409/vault 停双写，登记文本不得声称已完成。"""
    from src.common.governance_authority import AUTHORITY_REGISTRY

    blob = str(AUTHORITY_REGISTRY)
    for false_claim in ("sidecar 双写已停", "已降 409", "已删（B-15）",
                        "不回落旧链", "归属不再双写"):
        assert false_claim not in blob, false_claim
    # 待办归属写明分片/行为批，不悬空
    for token in ("分片 A", "分片 B", "行为批待办"):
        assert token in blob, token


def test_b16_no_unregistered_event_bus_classes():
    found = set()
    src = REPO / "src"
    if not src.is_dir():
        return
    for path in src.rglob("*.py"):
        for name in re.findall(
                r"^class (\w*(?:EventBus|MessageBus)\w*)\b",
                path.read_text(encoding="utf-8", errors="ignore"), re.M):
            found.add((str(path.relative_to(REPO)), name))
    # sparse 检出可能缺文件；只断言无登记外新总线
    assert found <= {
        ("src/kernels/event/__init__.py", "EventBus"),
        ("src/ai/collaboration.py", "MessageBus"),
    }, found
