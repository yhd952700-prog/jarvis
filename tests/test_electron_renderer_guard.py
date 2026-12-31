"""Electron audit guard: renderer hardening + IPC sender judgement."""
from src.common.desktop_value import (
    ipc_sender_may_call,
    judged_ipc_sender,
    judged_renderer_hardening,
    renderer_may_load,
)

HARDENED = {
    "context_isolation": True,
    "sandbox": True,
    "node_integration": False,
    "web_security": True,
    "allow_running_insecure_content": False,
    "experimental_features": False,
}


def test_hardened_renderer_loads_local_and_remote():
    for kind in ("local", "remote"):
        assert judged_renderer_hardening(HARDENED, kind) == "allow_hardened"
        assert renderer_may_load(HARDENED, kind) is True


def test_each_weakening_refused_by_name():
    cases = [
        ("node_integration", True, "refuse_node_integration"),
        ("context_isolation", False, "refuse_no_context_isolation"),
        ("sandbox", False, "refuse_no_sandbox"),
        ("web_security", False, "refuse_web_security_off"),
        ("allow_running_insecure_content", True,
         "refuse_insecure_content"),
        ("experimental_features", True, "refuse_experimental_features"),
    ]
    for key, bad, verdict in cases:
        prefs = dict(HARDENED, **{key: bad})
        assert judged_renderer_hardening(prefs, "remote") == verdict
        assert renderer_may_load(prefs, "remote") is False


def test_unstated_hardening_never_loads():
    for key in HARDENED:
        prefs = {k: v for k, v in HARDENED.items() if k != key}
        assert judged_renderer_hardening(prefs, "local") == \
            "refuse_unstated_hardening"
        assert renderer_may_load(prefs, "local") is False


def test_ipc_sender_allowlist_exact():
    allowed = ["app://jarvis", "https://console.local"]
    assert judged_ipc_sender("app://jarvis", allowed) == "allow_sender"
    assert ipc_sender_may_call("app://jarvis", allowed) is True
    assert judged_ipc_sender("https://evil.example", allowed) == \
        "refuse_untrusted_sender"
    assert ipc_sender_may_call("https://evil.example", allowed) is False
    assert judged_ipc_sender("app://jarvis.evil", allowed) == \
        "refuse_untrusted_sender"


def test_garbage_reads_none_never_loads():
    bad = [
        (None, "local"),
        ("hardened", "local"),
        (dict(HARDENED, sandbox=1), "local"),
        (dict(HARDENED, node_integration="false"), "local"),
        (dict(HARDENED, extra=True), "local"),
        (HARDENED, "file"),
        (HARDENED, None),
    ]
    for prefs, kind in bad:
        assert judged_renderer_hardening(prefs, kind) is None
        assert renderer_may_load(prefs, kind) is False
    for sender, allowed in [(None, ["app://jarvis"]), ("", ["app://jarvis"]),
                            ("app://jarvis", None),
                            ("app://jarvis", []),
                            ("app://jarvis", ["*"]),
                            ("app://jarvis", [123])]:
        assert judged_ipc_sender(sender, allowed) is None
        assert ipc_sender_may_call(sender, allowed) is False
