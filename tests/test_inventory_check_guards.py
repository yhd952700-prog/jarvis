"""inventory-check guards: CDE inventory shapes fail-closed."""
import pytest
from src.compliance.pci_dss import CdeManager, CdeComponentType

def test_add_garbage_refused_no_ride():
    m = CdeManager()
    for args, kw in [
        (({"secret": "x"}, CdeComponentType.SERVER, "10.0.0.1"), {}),
        (("n", "bogus", "10.0.0.1"), {}),
        (("n", CdeComponentType.SERVER, {"k": "SECRET"}), {}),
        (("n", CdeComponentType.SERVER, "not-an-ip"), {}),
        (("n", CdeComponentType.SERVER, "10.0.0.1"), {"in_cde": "false"}),
        (("n", CdeComponentType.SERVER, "10.0.0.1"), {"network_zone": {"s": "SECRET"}}),
        (("n", CdeComponentType.SERVER, "10.0.0.1"), {"description": ["SECRET"]}),
        (("", CdeComponentType.SERVER, "10.0.0.1"), {}),
    ]:
        with pytest.raises(ValueError):
            m.add_component(*args, **kw)
    assert m.get_cde_summary()["total_components"] == 0

def test_add_exact_text_type_and_ipv6_ok():
    m = CdeManager()
    c = m.add_component("srv", "server", "::1", network_zone="dmz")
    assert c.component_type is CdeComponentType.SERVER
    assert m.get_cde_summary() == {"total_components": 1, "in_cde": 1,
        "in_scope": 1, "by_type": {"server": 1}, "by_zone": {"dmz": 1}}

def test_get_list_remove_garbage_no_crash():
    m = CdeManager()
    c = m.add_component("srv", CdeComponentType.SERVER, "10.0.0.1")
    assert m.get_component(["x"]) is None
    assert m.get_component(c.component_id) is c
    assert m.list_components(in_cde_only="false") == [c]  # garbage flag reads False filter off? see impl
    assert m.list_components(component_type="server") == [c]
    assert m.list_components(component_type={"s": 1}) == []
    assert m.list_components(network_zone={"s": 1}) == []
    assert m.remove_from_cde(["x"]) is False
    assert m.remove_from_cde(c.component_id, reason={"s": "SECRET"}) is True
    assert "SECRET" not in repr(c.metadata)

def test_tampered_rows_skip_not_crash_or_inflate():
    m = CdeManager()
    m.add_component("srv", CdeComponentType.SERVER, "10.0.0.1")
    m._components["bad"] = {"secret": "x"}
    bad = m.add_component("db", CdeComponentType.DATABASE, "10.0.0.2")
    bad.component_type = "database"; bad.in_cde = "false"; bad.network_zone = {"s": 1}
    s = m.get_cde_summary()
    assert s["total_components"] == 1 and s["in_cde"] == 1
    assert len(m.list_components()) == 1
