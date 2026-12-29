"""isolation-check-b 20261228 guard: residual isolation shapes.

Probe (temp dir only) proved: entity/escape/QP-encoded
canonical keys shadowed space_id/theme_color, filler glyphs
rode office layout text/keys, quoted-printable secrets rode
names/ids/layouts/paths, slug/ref/uuid/code and pod/cluster/
vault ownership keys read as no-Space global, entity/
injection/edge ids posed as Spaces, and the layout dict face
scanned unbounded garbage keys.
"""
from src.common.space_value import (
    auth_space_row_out, office_layout_out, ownership_meta_view,
    rel_path_or_none, space_id_or_none, space_name_or_none)

TOK = "A" * 24
ROW = {"space_id": "s1", "company_id": "c1", "name": "Acme",
       "owner": "alice"}


def test_encoded_canonical_keys_refused():
    for key in ["space&#95;id", "&#115;pace_id", "space\\u005fid",
                "space\\x5fid", "space=5Fid", "space&#x5f;id",
                "s&#112;ace_id"]:
        assert ownership_meta_view({key: "evil"}) is None, key
        assert auth_space_row_out({**ROW, key: "evil"}) is None, key
    assert office_layout_out(
        {"theme_color": "red", "theme&#95;color": "blue"}) == {}
    assert ownership_meta_view({"discount%": 10}) == {"discount%": 10}
    assert ownership_meta_view({"note": "hi"}) == {"note": "hi"}


def test_filler_layout_text_refused():
    for ch in ["\u3164", "\uffa0", "\u2800", "\ufffc", "\u115f"]:
        assert office_layout_out({"theme_color": f"r{ch}ed"}) == {}, ch
        assert office_layout_out({"zones": {f"a{ch}b": 1}}) == {}, ch
        assert office_layout_out(
            {"zones": {"a": f"x{ch}y"}}) == {}, ch
    assert office_layout_out(
        {"theme_color": "red", "zones": {"desk": 2}}) == {
        "theme_color": "red", "zones": {"desk": 2}}


def test_qp_secret_refused():
    secret = f"=73k-{TOK}"
    assert space_name_or_none(secret) is None
    assert space_id_or_none(secret) is None
    assert office_layout_out({"theme_color": secret}) == {}
    assert rel_path_or_none(f"{secret}/a.txt") is None
    assert space_name_or_none("Fish & Chips") == "Fish & Chips"
    assert rel_path_or_none("docs/report-2026.txt") == \
        "docs/report-2026.txt"


def test_slug_ref_uuid_ownership_refused():
    for key in ["space_slug", "company_slug", "tenant_slug",
                "workspace_slug", "org_slug", "space_ref",
                "company_ref", "tenant_ref", "space_uuid",
                "company_uuid", "tenant_uuid", "space_guid",
                "space_code", "company_code", "tenant_code",
                "pod_id", "cluster_id", "vault_id"]:
        assert ownership_meta_view({key: "evil"}) is None, key
    assert ownership_meta_view({"space_id": "s1"}) == {"space_id": "s1"}


def test_entity_injection_edge_ids_refused():
    for ident in ["alice&ampbob", "alice&copybob", "alice;bob",
                  "alice,bob", "alice#bob", ".alice", "alice..bob",
                  "[alice]", "(alice)", "alice\u3002bob"]:
        assert space_id_or_none(ident) is None, ident
    assert space_id_or_none("alice") == "alice"
    assert space_id_or_none("alice.bob") == "alice.bob"
    assert space_id_or_none("AT&T") == "AT&T"
    assert space_id_or_none("café") == "café"


def test_layout_garbage_key_count_capped():
    big = {f"k{i}": 1 for i in range(5000)}
    big["theme_color"] = "red"
    assert office_layout_out(big) == {}
    assert office_layout_out({"theme_color": "red"}) == {
        "theme_color": "red"}
