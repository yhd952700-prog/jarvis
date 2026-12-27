"""guard-check 2026-12-27: path/redirect guard residual shapes."""
import pytest

from src.ai.workspace import WorkspaceViolation
from src.common.path_guard import resolve_guarded
from src.common.redirect_guard import (
    CredentialSafeRedirectHandler,
    check_redirect,
    is_credential_header,
    is_origin_bound_header,
)


class EvilStr(str):
    def __new__(cls, v="x"):
        return super().__new__(cls, v)

    def __str__(self):
        raise RuntimeError("secret-hook")

    __repr__ = __str__

    def strip(self, *a):
        raise RuntimeError("secret-strip")


def test_path_guard_garbage_shapes_fail_closed(tmp_path):
    for path, root in [
        (EvilStr("a.txt"), str(tmp_path)),
        ("a.txt", EvilStr(str(tmp_path))),
        ("a.txt", {"api_key": "SECRET"}),
        ("a.txt", None),
        ("a.txt", ""),
        ("a.txt", "   "),
        ("a" * 100000, str(tmp_path)),
        ("a.txt", "x" * 100000),
        ({"api_key": "SECRET"}, str(tmp_path)),
    ]:
        with pytest.raises(WorkspaceViolation) as ei:
            resolve_guarded(path, root)
        assert "SECRET" not in str(ei.value)
        assert "secret-" not in str(ei.value)
    # legit still works
    assert resolve_guarded("a.txt", str(tmp_path)).endswith("a.txt")


def test_redirect_flags_exact_bool_only():
    # garbage flags must not read as True (fail-closed refusal is
    # for real True only; garbage reads False, no fake refusal)
    for kw in [dict(has_credential="false"), dict(has_body=1),
               dict(same_origin_only={"x": 1}),
               dict(refuse_downgrade="false")]:
        same, reason = check_redirect(
            "https://a.example/x", "http://b.example/y", **kw)
        # downgrade without real credential/body/refusal flag:
        # cross-origin allowed by check_redirect contract
        assert reason is None, kw
    # real True still refuses
    _, reason = check_redirect(
        "https://a.example/x", "http://b.example/y",
        has_credential=True)
    assert reason is not None
    _, reason = check_redirect(
        "https://a.example/x", "https://b.example/y",
        same_origin_only=True)
    assert reason is not None


def test_redirect_evil_shapes_no_hook_no_echo():
    assert is_credential_header(EvilStr("Authorization")) is False
    assert is_origin_bound_header(EvilStr("If-None-Match")) is False
    # NUL/control-suffixed credential names still credential class
    assert is_credential_header("X-Api-Key\x00") is True
    assert is_credential_header("auth\x00token") is True
    assert is_credential_header("Authorization") is True
    for a, b in [(EvilStr("https://a.example/"), "https://b.example/"),
                 ("https://a.example/", EvilStr("https://b.example/"))]:
        same, reason = check_redirect(a, b)
        assert same is False and reason is not None


def test_handler_garbage_flags_rejected():
    for kw in [dict(same_origin_only="false"),
               dict(refuse_downgrade=1),
               dict(same_origin_only={"x": 1})]:
        with pytest.raises((TypeError, ValueError)):
            CredentialSafeRedirectHandler(**kw)
    h = CredentialSafeRedirectHandler(same_origin_only=True)
    assert h._same_origin_only is True
