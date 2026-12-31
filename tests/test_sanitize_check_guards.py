"""sanitize-check guards (20261226): shape judgement, no repr riding."""
from src.common.safe_name import safe_file_name
from src.gateway.display import public_error_text, sanitize_user_copy, user_facing_detail
from src.security.input_sanitizer import (
    CommandInjectionGuard, PathTraversalGuard, SqlInjectionGuard, XssGuard,
)


def test_safe_name_container_and_fallback():
    assert safe_file_name(["a", "b"], "fb") == "fb"
    assert safe_file_name({"x": 1}, "fb") == "fb"
    assert safe_file_name(b"abc", "fb") == "fb"
    assert safe_file_name(True, "fb") == "fb"
    assert "/" not in safe_file_name("!!!", fallback="../../etc/passwd")
    assert safe_file_name("!!!", fallback=["x"]) == "item"
    assert safe_file_name("!!!", fallback="") == "item"
    assert safe_file_name(123) == "123"


def test_safe_name_guard_only_true():
    assert safe_file_name("CON", guard_windows_reserved="false") == "CON"
    assert safe_file_name("CON", guard_windows_reserved=True) == "_CON"


def test_display_container_no_repr():
    assert sanitize_user_copy(["/home/hatch/secret"]) == ""
    assert "password" not in public_error_text({"password": "x"})
    assert sanitize_user_copy(None) == ""


def test_detail_nested_sanitized():
    out = user_facing_detail({"message": "ok", "nested": {"message": "/home/hatch/x"}})
    assert "/home/hatch" not in str(out)
    out2 = user_facing_detail([{"message": "/home/hatch/x"}])
    assert "/home/hatch" not in str(out2)
    out3 = user_facing_detail({"message": ("/home/hatch/x",)})
    assert "/home/hatch" not in str(out3)
    assert user_facing_detail({"code": "E1", "message": "名称不能为空"}, 400) == {
        "code": "E1", "message": "名称不能为空"}


def test_guards_container_no_crash_flagged():
    for g in (SqlInjectionGuard(), XssGuard(), CommandInjectionGuard(), PathTraversalGuard()):
        assert g.detect(["x"])  # flagged, not crash, not clean
        assert g.is_suspicious({"x": 1}) is True
        assert g.detect(None) == []
    assert SqlInjectionGuard().sanitize(["x"]) == ""
    assert PathTraversalGuard().sanitize(["x"]) == ""


def test_sanitize_filename_reserved_and_trailing():
    g = CommandInjectionGuard()
    assert g.sanitize_filename("CON.txt") == "_CON.txt"
    assert g.sanitize_filename("AUX") == "_AUX"
    assert not g.sanitize_filename("evil.txt. ").endswith((".", " "))
    assert g.sanitize_filename(["x"]) == "unnamed"
    assert g.is_safe_filename("CON.txt") is False
