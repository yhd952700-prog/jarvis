"""Tauri audit guard: shell capability ACL judgement."""
from src.common.desktop_value import (
    judged_shell_capability, shell_capability_may_invoke)

BASE = dict(window_label="main",
            capability_windows=["main", "settings"],
            permission="fs:read-text-file",
            allow=["fs:read-text-file", "dialog:open"],
            deny=[], origin="local", scope="bounded")


def judge(**over):
    kw = dict(BASE)
    kw.update(over)
    return judged_shell_capability(**kw)


def test_exact_window_granted_bounded_local_invokes():
    assert judge() == "invoke_allowed"
    assert shell_capability_may_invoke(judge()) is True


def test_no_capability_no_ipc():
    assert judge(window_label="other") == "refuse_no_capability"
    assert judge(capability_windows=[]) == "refuse_no_capability"


def test_deny_wins_over_allow_union():
    assert judge(deny=["fs:read-text-file"]) == "refuse_denied"


def test_not_granted_and_remote_and_unbounded_refused():
    assert judge(permission="shell:execute") == "refuse_not_granted"
    assert judge(origin="remote") == "refuse_remote_origin"
    assert judge(scope="unbounded") == "refuse_unbounded_scope"
    for out in ("refuse_not_granted", "refuse_remote_origin",
                "refuse_unbounded_scope", "refuse_denied",
                "refuse_no_capability", None):
        assert shell_capability_may_invoke(out) is False


def test_globs_and_garbage_never_invoke():
    assert judge(window_label="*") is None
    assert judge(capability_windows=["*"]) is None
    assert judge(capability_windows=["admin-*"]) is None
    assert judge(permission="fs:*") is None
    assert judge(permission="read") is None
    assert judge(allow="fs:read-text-file") is None
    assert judge(allow=[1]) is None
    assert judge(origin="localhost") is None
    assert judge(scope="wide") is None
    assert judge(window_label="") is None
    assert judge(allow=["fs:read-text-file"] * 65) is None
