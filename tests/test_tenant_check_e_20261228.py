"""tenant-check-e 20261228: identifier/prefixed/CJK-context
ownership keys read global and leet/token glued labelled
PII rode Space ids/names."""
from src.common.space_value import (
    ownership_meta_view, space_id_or_none, space_name_or_none)


def test_identifier_and_prefixed_ownership_refused():
    for key in ("tenant_identifier", "tenant_reference",
                "tenant_number", "tenant_no", "tenant_pk",
                "tenant_fk", "tenant_external_id",
                "tenant_internal_id", "tenant_unique_id",
                "tenant_identifier_id", "x-tenant-identifier",
                "space_identifier", "company_identifier",
                "space_reference", "company_number",
                "current_tenant", "current_tenant_id",
                "active_tenant", "primary_tenant",
                "selected_tenant", "default_tenant",
                "parent_tenant", "root_tenant", "home_tenant",
                "owning_tenant", "current_space",
                "active_space_id", "primary_company_id",
                "tenant_owner", "tenant_scope",
                "tenant_context", "tenant_boundary",
                "tenant_partition", "tenant_domain",
                "tenant_workspace", "space_owner",
                "company_scope"):
        assert ownership_meta_view({key: "x1"}) is None, key
    for keep in ("note", "author", "token_count",
                 "tenant_note", "space_note", "company_note",
                 "tenant_count", "space_count",
                 "primary_key", "reference", "identifier"):
        assert ownership_meta_view({keep: "x"}) == {keep: "x"}, keep
    assert ownership_meta_view(
        {"space_id": "s1"}) == {"space_id": "s1"}


def test_cjk_prefixed_context_ownership_refused():
    for key in ("当前租户", "所属租户", "默认租户",
                "租户上下文", "租户范围", "租户标识符",
                "当前空间", "所属公司", "空间标识符",
                "公司标识符", "租户所有者"):
        assert ownership_meta_view({key: "x1"}) is None, key
    for keep in ("备注", "作者", "租户备注", "公司备注"):
        assert ownership_meta_view({keep: "x"}) == {keep: "x"}, keep


def test_leet_and_token_glued_label_refused():
    for bad in ("magic1inkAbCd1234", "creditc4rd123456789",
                "tax1d123456789", "s0cialsecurity123"):
        assert space_id_or_none(bad) is None, bad
        assert space_name_or_none(bad) is None, bad
    assert space_name_or_none("team taxid123456789") is None
    assert space_name_or_none("team tax1d123456789") is None
    for keep in ("notes", "magiclink", "creditcard",
                 "password-manager", "credit-score-explained",
                 "bank-account-explained", "acme", "café",
                 "Acme Corp", "Alice Smith",
                 "credit score explained", "notes 123456789012"):
        assert space_name_or_none(keep) == keep, keep
