"""tenant-check-d 20261228: tenant-stem/CJK ownership keys read
global and glued labelled PII rode Space ids/names."""
from src.common.space_value import (
    ownership_meta_view, rel_path_or_none, space_id_or_none,
    space_name_or_none)


def test_tenant_stem_ownership_refused():
    for key in ("tenancy", "tenancy_id", "lessee", "lessee_id",
                "renter_id", "occupant", "resident_id",
                "subtenant", "sub-tenant", "co_tenant",
                "multi_tenant", "tenants", "lessees", "lease",
                "lease_id", "lessor", "landlord",
                "x-tenant-name", "x-tenancy-id"):
        assert ownership_meta_view({key: "x1"}) is None, key
    assert ownership_meta_view({"note": "hi"}) == {"note": "hi"}
    assert ownership_meta_view({"author": "a"}) == {"author": "a"}
    assert ownership_meta_view(
        {"space_id": "s1"}) == {"space_id": "s1"}


def test_cjk_ownership_refused():
    for key in ("租户", "租户id", "租户_id", "租户名称",
                "空间", "空间id", "公司", "公司id", "工作空间",
                "组织", "组织id", "账户", "所有者", "主人",
                "成员", "员工", "企业id", "团队id"):
        assert ownership_meta_view({key: "x1"}) is None, key
    assert ownership_meta_view({"备注": "hi"}) == {"备注": "hi"}
    assert ownership_meta_view({"作者": "a"}) == {"作者": "a"}


def test_glued_label_id_name_refused():
    for bad in ("magiclinkAbCd1234", "creditcard123456789",
                "taxid123456789", "driverlicense1234",
                "socialsecurity123"):
        assert space_id_or_none(bad) is None, bad
        assert space_name_or_none(bad) is None, bad
    assert rel_path_or_none("creditcard123456789.txt") is None
    for keep in ("notes", "magiclink", "creditcard",
                 "password-manager", "credit-score-explained",
                 "bank-account-explained", "acme", "café"):
        assert space_name_or_none(keep) == keep, keep
