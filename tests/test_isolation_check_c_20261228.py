"""isolation-check-c 20261228 guard: residual isolation shapes.

Probe (temp dir only) proved: sandbox/container/instance and
name/title/handle/urn/arn/key ownership spellings read as
no-Space global, leet shadow/wrapped/variant keys rode office
layouts beside the row face that refused them, leet reserved
placeholders posed as Space ids/names/owners beside the
department face that refused them, and a duplicate manifest
prefix ate the entry cap and hid the true file.
"""
from src.common.space_value import (
    company_owner_or_none, manifest_or_none, office_layout_out,
    ownership_meta_view, space_id_or_none, space_name_or_none)


def test_new_ownership_synonyms_refused():
    for key in ["sandbox_id", "container_id", "instance_id",
                "vm_id", "node_id", "host_id", "region_id",
                "bucket_id", "database_id", "schema_id",
                "space_name", "tenant_name", "workspace_name",
                "company_name", "org_name", "space_title",
                "tenant_handle", "space_urn", "company_arn",
                "isolation_key", "partition_key", "realm_key",
                "zone_key", "cell_key", "shard_key", "env_key",
                "domain_key", "segment_key", "slice_key",
                "boundary_key", "dataspace_key",
                "pod", "cluster", "vault", "sandbox",
                "container", "instance"]:
        assert ownership_meta_view({key: "evil"}) is None, key
    assert ownership_meta_view({"note": "hi"}) == {"note": "hi"}
    assert ownership_meta_view({"author": "alice"}) == {
        "author": "alice"}
    assert ownership_meta_view({"token_count": 3}) == {
        "token_count": 3}
    assert ownership_meta_view({"space_id": "s1"}) == {
        "space_id": "s1"}


def test_layout_shadow_variant_keys_refused():
    assert office_layout_out(
        {"zones": {"author": "alice", "4uthor": "bob"}}) == {}
    for key in ["[author]", "alice\u2022bob", "a\u0336lice",
                "human\u5bc6alice"]:
        assert office_layout_out({"zones": {key: 1}}) == {}, key
    assert office_layout_out(
        {"zones": {"desk-1": 1, "café": 2,
                   "token_count": 3}}) == {
        "zones": {"desk-1": 1, "café": 2, "token_count": 3}}
    assert office_layout_out({"style": "modern \u2022 calm"}) == {
        "style": "modern \u2022 calm"}


def test_leet_reserved_refused():
    for value in ["nu11", "undef1ned", "n0ne", "gl0bal_legacy"]:
        assert space_id_or_none(value) is None, value
        assert space_name_or_none(value) is None, value
        assert company_owner_or_none(value) is None, value
    assert space_id_or_none("alice") == "alice"
    assert space_name_or_none("Acme") == "Acme"
    assert company_owner_or_none("alice") == "alice"
    assert company_owner_or_none("alice@example.com") == \
        "alice@example.com"


def test_manifest_duplicate_prefix_keeps_true_file():
    assert manifest_or_none(["a.txt"] * 10000 + ["b.txt"]) == [
        "a.txt", "b.txt"]
    assert manifest_or_none(["a.txt", "b.txt"]) == [
        "a.txt", "b.txt"]
