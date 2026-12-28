"""bearer-check-b guards: charset, edge controls, placeholder
shared secrets, legacy header on view-as/logout faces."""
import inspect

from src.common.token_value import (
    bearer_token_or_none, shared_secret_or_none, token_text_or_none)


def test_bearer_charset_rfc6750():
    assert bearer_token_or_none("Bearer abc.def.ghi") == "abc.def.ghi"
    assert bearer_token_or_none("Bearer lhao_Ab-1_2~+/x==") \
        == "lhao_Ab-1_2~+/x=="
    for bad in ("Bearer !!!", "Bearer tok,en", "Bearer tok;en",
                "Bearer 'tok'", "Bearer tok\\en",
                "Bearer téken-123456", "Bearer =token123456",
                "Bearer tok=en=more"):
        assert bearer_token_or_none(bad) is None, bad


def test_edge_controls_not_stripped_into_valid():
    for bad in ("\r\nBearer abc.def.ghi\r\n",
                "\x00Bearer abc.def.ghi",
                "Bearer abc.def.ghi\x00"):
        assert bearer_token_or_none(bad) is None, repr(bad)
    assert bearer_token_or_none(" Bearer abc.def.ghi ") == "abc.def.ghi"
    assert token_text_or_none("\r\nabc.def.ghi\r\n") is None
    assert token_text_or_none(" abc.def.ghi ") == "abc.def.ghi"


def test_shared_secret_placeholder_refused():
    for bad in ("a" * 16, "changemechangeme", "passwordpassword",
                "1234567890123456", "abcdabcdabcdabcd",
                "letmeinletmein12", "qwertyqwertyqwer"):
        assert shared_secret_or_none(bad) is None, bad
    assert shared_secret_or_none("Xk9$mQ2!vR7#zL4&pW") \
        == "Xk9$mQ2!vR7#zL4&pW"


def test_view_as_and_logout_read_legacy_header():
    from src.gateway import auth, view_as
    src = inspect.getsource(view_as._caller_from_token)
    assert "x-liuhao-token" in src
    params = inspect.signature(auth.auth_logout).parameters
    assert "x_liuhao_token" in params
    src = inspect.getsource(auth.auth_logout)
    assert "x_liuhao_token" in src.split("extract_bearer_token", 1)[1]


def test_garbage_first_header_falls_through():
    from src.gateway.policy import extract_bearer_token
    assert extract_bearer_token("Bearer !!!", "Bearer abc.def.ghi") \
        == "abc.def.ghi"
