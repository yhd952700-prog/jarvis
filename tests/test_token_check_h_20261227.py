"""Token check H guards: residual exact/secret/unbounded shapes."""
import pytest

from src.common import token_value as tv

SECRET = "sk-" + "a" * 40


def test_numeric_giant_and_evil_bounds_never_crash():
    with pytest.raises(ValueError):
        tv.ttl_or_raise(10 ** 400, "ttl")
    with pytest.raises(ValueError):
        tv.leeway_or_raise(10 ** 400)
    assert tv.attempts_or_max(10 ** 400, 5) == 5
    assert tv.attempts_or_max(3, "x") >= 3
    assert tv.finite_expiry_or_none(10 ** 400) is None
    assert tv.shared_secret_or_none("x" * 20, min_chars="y") is None
    assert tv.shared_secret_or_none("x", min_chars=0) is None
    assert tv.optional_label_or_none("abc", "x") is None
    assert isinstance(tv.revocation_expiry(123, now="x"), float)
    assert tv.subject_or_none(" " * 5000 + "alice") is None
    assert tv.token_text_or_none(" " * 20000 + "abc.def") is None
    assert tv.hash_hex_or_none(" " * 5000 + "a" * 64) is None
    assert tv.proof_token_or_none(" " * 5000 + "abc") is None


def test_algorithm_and_hs_secret_neutral_canonical():
    with pytest.raises(ValueError) as exc:
        tv.algorithm_or_raise(SECRET)
    assert SECRET not in str(exc.value)
    with pytest.raises(ValueError) as exc:
        tv.algorithm_or_raise("x" * 100000)
    assert len(str(exc.value)) < 200
    with pytest.raises(ValueError):
        tv.hs_secret_or_raise("\ud800" + "x" * 40, "HS256")
    with pytest.raises(ValueError):
        tv.hs_secret_or_raise("x" * 40, [])
    with pytest.raises(ValueError):
        tv.hs_secret_or_raise("x" * 40, "HS512 ")
    assert tv.hs_secret_or_raise("kX9$mQ2!vR7#zL4&pW8@nB3%yT6^sD1*fG5hJ8(kM2)zX4!cV7#bN9$qW3%eR6^tY", "HS512")
    with pytest.raises(ValueError) as exc:
        tv.claim_list_or_raise("admin", SECRET)
    assert SECRET not in str(exc.value)


def test_params_exact_secret_giant():
    assert tv.judged_token_params({"note": SECRET, "n": 1}) == {"n": 1}
    assert tv.judged_token_params({"a": {"b": SECRET}}) == {"a": {}}
    assert tv.judged_token_params({"n": 10 ** 5000}) == {}
    assert tv.judged_token_params({"note": "a\u202eb"}) == {}

    class EvilStr(str):
        def lower(self):
            return "note"

    assert tv.judged_token_params({EvilStr("api_key"): "v"}) == {}

    class EvilDict(dict):
        def items(self):
            return [("note", SECRET)]

    assert tv.judged_token_params(EvilDict(a=1)) is None

    class EvilInt(int):
        pass

    assert tv.judged_token_params({"n": EvilInt(3)}) == {}
    assert tv.judged_search_token_params({"codes": [10 ** 5000]}) is None
    assert tv.judged_search_token_params({"codes": [EvilInt(1)]}) is None
    assert tv.judged_search_token_params({"codes": [1, 2]}) == {"codes": [1, 2]}
    assert tv.judged_token_params({"total_tokens": 42}) == {"total_tokens": 42}


def test_metadata_snapshot_bidi_bounded():
    src = {"a": {"b": "ok"}, "kind": "refresh"}
    out = tv.metadata_or_raise(src)
    src["a"]["b"] = SECRET
    assert out == {"a": {"b": "ok"}, "kind": "refresh"}
    with pytest.raises(ValueError):
        tv.metadata_or_raise({"note": "a\u202eb"})
    assert tv.metadata_clean({"note": "a\u202eb", "kind": "x"}) == {"kind": "x"}
    assert tv.metadata_clean({"note": "a" * 20000, "kind": "x"}) == {"kind": "x"}
    with pytest.raises(ValueError):
        tv.metadata_or_raise({"note": "a" * 20000})


def test_jwt_signature_segment_charset():
    head = "eyJhbGciOiJIUzI1NiJ9"
    body = "eyJzdWIiOiIxIn0"
    assert tv.judged_jwt_payload(f"{head}.{body}.abc-DEF_123", "HS256") == {"sub": "1"}
    assert tv.judged_jwt_payload(f"{head}.{body}.!!!{SECRET}!!!", "HS256") is None
