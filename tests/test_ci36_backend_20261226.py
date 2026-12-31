"""ci36-backend guards (CI 52339419429). See
docs/CI36-BACKEND-20261226.md."""
import hashlib


def test_org_domain_raw_preserves_upstream_semantics():
    from src.common.org_value import org_domain_input, org_domain_raw_input

    # Raw face keeps @ / trailing dot for the TS core to judge;
    # canonical face still folds them for stored allowlists.
    assert org_domain_raw_input("  @Example.COM ") == "@Example.COM"
    assert org_domain_raw_input("example.com.") == "example.com."
    assert org_domain_input("EXAMPLE.com.") == "example.com"
    for bad in ("sk-" + "x" * 24, "exa mple.com", "", None, 7):
        assert org_domain_raw_input(bad) is None, bad


def test_hex_digest_judged_by_shape_not_secret_scan():
    from src.common.auth_value import api_key_hash_or_none
    from src.common.device_value import secret_hash_or_none

    # 00-prefixed sha256 hex trips a vendor-token pattern in
    # the generic secret scan (~1/256 of genuine hashes).
    digest = "00" + hashlib.sha256(b"ci36").hexdigest()[2:]
    assert secret_hash_or_none(digest) == digest
    assert api_key_hash_or_none(digest) == digest
    assert secret_hash_or_none("sk-" + "x" * 24) is None
    assert api_key_hash_or_none("!!!") is None


def test_anchor_signature_via_b64_authority():
    from src.common.anchor_value import signature_text_or_none
    from src.common.base64_codec import b64_encode

    good = b64_encode(b"\x00\xff" * 16)
    assert signature_text_or_none(good) == good
    for bad in (good + "!!!", good.rstrip("="), "AP8=\n", "", None):
        assert signature_text_or_none(bad) is None, bad
