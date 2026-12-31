"""Wails audit guard: bound-method exposure judgement."""
from src.common.desktop_value import (
    bound_method_may_call,
    judged_bound_method_exposure,
)

ALLOW = ["ListSpaces", "GetStatus", "SaveNote"]


def test_allowlisted_local_read_write_calls():
    assert judged_bound_method_exposure(
        "ListSpaces", ALLOW, "local", "read") == "allow_bound_call"
    assert bound_method_may_call(
        "SaveNote", ALLOW, "local", "write") is True


def test_exported_but_not_allowlisted_refused():
    # Wails binds every exported method; Jarvis binds only the list.
    assert judged_bound_method_exposure(
        "DeleteEverything", ALLOW, "local", "write") == \
        "refuse_not_bound"
    assert bound_method_may_call(
        "DeleteEverything", ALLOW, "local", "write") is False


def test_remote_origin_and_sensitive_never_direct():
    assert judged_bound_method_exposure(
        "ListSpaces", ALLOW, "remote", "read") == \
        "refuse_remote_origin"
    for name in ALLOW:
        assert judged_bound_method_exposure(
            name, ALLOW, "local", "sensitive") == \
            "refuse_sensitive_needs_approval"
        assert bound_method_may_call(
            name, ALLOW, "local", "sensitive") is False


def test_unexported_refused_by_name():
    assert judged_bound_method_exposure(
        "startup", ALLOW, "local", "read") == "refuse_unexported"
    assert bound_method_may_call(
        "startup", ALLOW, "local", "read") is False


def test_garbage_reads_none_never_calls():
    bad = [
        (None, ALLOW, "local", "read"),
        ("", ALLOW, "local", "read"),
        ("List Spaces", ALLOW, "local", "read"),
        ("ListSpaces", None, "local", "read"),
        ("ListSpaces", [], "local", "read"),
        ("ListSpaces", ["ListSpaces", "ListSpaces"], "local", "read"),
        ("ListSpaces", ["*"], "local", "read"),
        ("ListSpaces", ALLOW, "file", "read"),
        ("ListSpaces", ALLOW, "local", "admin"),
        ("ListSpaces", ALLOW, None, None),
    ]
    for args in bad:
        assert judged_bound_method_exposure(*args) is None
        assert bound_method_may_call(*args) is False
