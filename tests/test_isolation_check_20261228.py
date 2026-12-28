"""isolation-check 20261228 guard: residual isolation shapes.

Probe (temp dir only) proved: remaining-punctuation split
secrets rode Space ids/names, isolation synonym ownership
keys read as no-Space global, percent-encoded canonical keys
shadowed space_id/theme_color, and unbounded keys rode
meta/row/layout scans.
"""
from src.common.space_value import (
    auth_space_row_out, office_layout_out, ownership_meta_view,
    rel_path_or_none, space_id_or_none, space_name_or_none)

TOK = "A" * 24


def test_all_punctuation_split_secret_refused():
    for sep in [";", ",", "!", "&", "^", "$", "(", "`", "'",
                "·", "–"]:
        assert space_id_or_none(f"s{sep}k-{TOK}") is None, sep
        assert space_name_or_none(f"s{sep}k-{TOK}") is None, sep
    assert rel_path_or_none(f"s;k-{TOK}/a.txt") is None
    assert space_id_or_none("alice") == "alice"
    assert space_name_or_none("O'Brien Corp") == "O'Brien Corp"
    assert space_name_or_none("café") == "café"


def test_isolation_synonym_ownership_refused():
    for key in ["partition_id", "shard_id", "realm_id",
                "domain_id", "zone_id", "cell_id",
                "environment_id", "env_id", "segment_id",
                "slice_id", "boundary_id", "isolation_id",
                "dataspace_id", "partition", "realm", "domain",
                "environment", "x-partition-id", "x-tenant",
                "tenant_key", "space_key", "company_key"]:
        assert ownership_meta_view({key: "evil"}) is None, key
    assert ownership_meta_view({"space_id": "s1"}) == {"space_id": "s1"}
    assert ownership_meta_view({"note": "hi"}) == {"note": "hi"}


def test_percent_encoded_canonical_keys_refused():
    for key in ["space%5fid", "%73pace_id", "space%255fid"]:
        assert ownership_meta_view({key: "evil"}) is None, key
    assert office_layout_out(
        {"theme_color": "red", "theme%5fcolor": "blue"}) == {}
    assert ownership_meta_view(
        {"discount%": 10}) == {"discount%": 10}


def test_unbounded_keys_refused():
    big = "x" * 100000
    assert ownership_meta_view({big: 1}) is None
    assert auth_space_row_out({
        "space_id": "s1", "company_id": "c1", "name": "Acme",
        "owner": "alice", big: 1}) is None
    assert office_layout_out({big: 1, "theme_color": "red"}) == {}
    assert office_layout_out(
        {"zones": {big: 1}, "theme_color": "red"}) == {}
    assert ownership_meta_view({"note": "hi"}) == {"note": "hi"}
