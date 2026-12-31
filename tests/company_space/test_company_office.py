"""多公司独立 3D Office：自动初始化/幂等/布局隔离/模板复制/审计。"""
import pytest

from src.company_space import CompanySpaceStore, IsolationError


@pytest.fixture()
def store(tmp_path):
    s = CompanySpaceStore(tmp_path / "cs.db")
    yield s
    s.close()


def test_create_company_auto_office(store):
    a = store.create_company("公司A", "hughes")
    assert a["office_id"] and a["office_status"] == "ready"
    office = store.get_office(a["company_id"])
    assert office["space_id"] == a["space_id"]
    assert office["company_id"] == a["company_id"]
    assert office["scene_id"] and office["layout"]["theme_color"]


def test_two_companies_independent_offices_layouts(store):
    a = store.create_company("公司A", "hughes")
    b = store.create_company("公司B", "hughes")
    oa, ob = store.get_office(a["company_id"]), store.get_office(b["company_id"])
    assert oa["office_id"] != ob["office_id"]
    assert oa["scene_id"] != ob["scene_id"]
    store.update_office_layout(a["company_id"], {"theme_color": "#ff0000"},
                               oa["version"], "hughes")
    assert store.get_office(a["company_id"])["layout"]["theme_color"] == "#ff0000"
    assert store.get_office(b["company_id"])["layout"]["theme_color"] != "#ff0000"


def test_ensure_office_idempotent_and_recovery(store):
    a = store.create_company("公司A", "hughes")
    first = store.ensure_office(a["company_id"], "hughes")
    second = store.ensure_office(a["company_id"], "hughes")
    assert first["office_id"] == second["office_id"] == a["office_id"]
    assert second["init_attempts"] > first["init_attempts"]
    # 模拟初始化丢失后恢复：删行再 ensure 补建且只一间
    store._conn.execute("DELETE FROM company_offices WHERE company_id=?",
                        (a["company_id"],))
    store._conn.commit()
    recovered = store.ensure_office(a["company_id"], "hughes")
    assert recovered["status"] == "ready"
    n = store._conn.execute(
        "SELECT COUNT(*) FROM company_offices WHERE company_id=?",
        (a["company_id"],)).fetchone()[0]
    assert n == 1


def test_layout_cas_and_business_data_rejected(store):
    a = store.create_company("公司A", "hughes")
    office = store.get_office(a["company_id"])
    with pytest.raises(IsolationError):
        store.update_office_layout(a["company_id"], {"scale": 1.1},
                                   office["version"] + 9, "hughes")
    with pytest.raises(ValueError):
        store.update_office_layout(a["company_id"],
                                   {"employees": ["bot-a"]},
                                   office["version"], "hughes")
    with pytest.raises(ValueError):
        store.update_office_layout(a["company_id"], {"theme_color": "red"},
                                   office["version"], "hughes")


def test_copy_template_design_only(store):
    a = store.create_company("公司A", "hughes")
    b = store.create_company("公司B", "hughes")
    oa = store.get_office(a["company_id"])
    store.update_office_layout(a["company_id"],
                               {"theme_color": "#123456", "scale": 1.2},
                               oa["version"], "hughes", template="grand")
    copied = store.copy_office_template(a["company_id"], b["company_id"], "hughes")
    assert copied["layout"]["theme_color"] == "#123456"
    assert copied["template"] == "grand"
    assert copied["company_id"] == b["company_id"]
    assert "employees" not in str(copied["layout"])


def test_office_restart_persistence_and_audit(tmp_path):
    p = tmp_path / "cs.db"
    s = CompanySpaceStore(p)
    a = s.create_company("公司A", "hughes")
    office = s.get_office(a["company_id"])
    s.update_office_layout(a["company_id"], {"theme_color": "#abcdef"},
                           office["version"], "hughes")
    s.close()
    s2 = CompanySpaceStore(p)
    restored = s2.get_office(a["company_id"])
    assert restored["office_id"] == office["office_id"]
    assert restored["layout"]["theme_color"] == "#abcdef"
    actions = [r[0] for r in s2._conn.execute(
        "SELECT action FROM space_audit WHERE space_id=?", (a["space_id"],))]
    assert "office.initialized" in actions
    assert "office.layout_updated" in actions
    s2.close()


def test_unauthorized_company_office_not_visible(store):
    a = store.create_company("公司A", "hughes")
    assert store.get_company(a["company_id"], ["stranger"]) is None
    assert store.ensure_office("co-nonexistent", "hughes") is None
