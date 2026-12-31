"""E11 出网总账与登记表一致性：控制台“关于与隐私”页的清单必须与代码里的
登记表同源 —— 总数、出站数、分组覆盖都要从 ``EGRESS_REGISTRY`` 本身算出，
前端不写第二份，数字也不许在测试里写死（登记表长大时测试仍应通过）。
"""
from __future__ import annotations

from src.gateway.networks import get_egress_registry
from src.security.egress_registry import EGRESS_REGISTRY, grouped_egress


def test_grouped_egress_derives_counts_from_registry():
    payload = grouped_egress()
    assert payload["total"] == len(EGRESS_REGISTRY)
    expected_egress = sum(1 for e in EGRESS_REGISTRY.values() if e.egress)
    assert payload["egress_count"] == expected_egress
    assert payload["placeholder_count"] == len(EGRESS_REGISTRY) - expected_egress
    assert payload["egress_count"] > 0


def test_groups_cover_every_egress_host_exactly_once():
    payload = grouped_egress()
    seen = []
    for group in payload["groups"]:
        assert group["name"]
        assert group["entries"]
        for entry in group["entries"]:
            assert entry["host"] in EGRESS_REGISTRY
            assert EGRESS_REGISTRY[entry["host"]].egress is True
            seen.append(entry["host"])
    expected = sorted(
        host for host, entry in EGRESS_REGISTRY.items() if entry.egress
    )
    assert sorted(seen) == expected
    assert len(seen) == len(set(seen))


def test_endpoint_returns_the_same_projection_as_registry():
    assert get_egress_registry() == grouped_egress()


def test_every_entry_carries_a_human_readable_purpose():
    payload = grouped_egress()
    for group in payload["groups"]:
        for entry in group["entries"]:
            assert str(entry.get("feature") or "").strip()
            assert str(entry.get("trigger") or "").strip()
            assert str(entry.get("host") or "").strip()
