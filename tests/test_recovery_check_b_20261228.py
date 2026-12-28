"""recovery-check-b 2026-12-28: residual recovery shapes.

Probe-proven (temp dirs only): an evil-eq kind impersonated root
in issue/use judgement, ADS/encoded/edge-colon/leading-mark
identities held codes beside the bare name, a self-parented
(exact or shadow) member read self_service, depth 10**9 rode,
secret and separator-split secret discard reasons rode the
audit chain, and recovery-key parsing crashed on an evil str,
let duplicate JSON keys last-win, and read unbounded text.
"""
import base64
import json

import pytest

from src.common.recovery_value import (
    recovery_holder_kind, recovery_issue_allowed,
    recovery_reason_or_empty, recovery_rotate_visible,
    recovery_use_allowed)


class _EvilStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash(str(self))


def test_kind_exact():
    for fn in (recovery_issue_allowed, recovery_use_allowed,
               recovery_rotate_visible):
        assert fn(_EvilStr("x"), "active") is False
        assert fn(["root"], "active") is False
    assert recovery_issue_allowed("root", "active") is True
    assert recovery_use_allowed("self_service", "active") is True


def test_identity_shadow_shapes():
    root = dict(parent_id=None, depth=0, source=None)
    for bad in ("alice:ads", "alice:$DATA", "alice::$DATA",
                "alice%3aads", "alice:", "::alice", "alice::bob",
                "́alice"):
        assert recovery_holder_kind(
            principal=bad, root_id=bad, **root) is None, bad
    for good in ("alice", "café", "中文", "llama3:8b", "alice smith"):
        assert recovery_holder_kind(
            principal=good, root_id=good, **root) == "root", good


def test_self_parent_and_depth():
    member = dict(principal="alice", depth=1, root_id="root1",
                  source="self_service")
    for parent in ("alice", "ALICE", "ａlice"):
        assert recovery_holder_kind(
            parent_id=parent, **member) is None, parent
    assert recovery_holder_kind(parent_id="root1", **member) == \
        "self_service"
    assert recovery_holder_kind(
        parent_id="root1", **{**member, "depth": 10 ** 9}) is None
    assert recovery_holder_kind(
        parent_id="root1", **{**member, "depth": 64}) == \
        "self_service"


def test_reason_secret_shapes():
    for bad in ("sk-" + "a" * 24, "s.k-" + "a" * 24,
                "ghp_" + "a" * 24):
        assert recovery_reason_or_empty(bad) == "", bad
    assert recovery_reason_or_empty("local_handoff_failed") == \
        "local_handoff_failed"


def _key_text(payload_raw):
    body = base64.b64encode(payload_raw.encode()).decode()
    return ("-----JARVIS RECOVERY KEY-----\n" + body +
            "\n-----END JARVIS RECOVERY KEY-----\n")


def test_recovery_key_parse_shapes():
    from src.backup.recovery_key import _parse_recovery_key
    payload = {
        "format": "jarvis-recovery-key-v1",
        "kdf": "pbkdf2-hmac-sha256", "iterations": 600000,
        "salt": base64.b64encode(b"0" * 16).decode(),
        "blob": base64.b64encode(b"x" * 40).decode()}
    assert _parse_recovery_key(
        _key_text(json.dumps(payload)))["format"] == payload["format"]

    class EvilStr(str):
        def splitlines(self):
            raise RuntimeError("hook")

    with pytest.raises(ValueError):
        _parse_recovery_key(EvilStr(_key_text(json.dumps(payload))))
    dup = ('{"format":"evil","format":"jarvis-recovery-key-v1",'
           '"kdf":"pbkdf2-hmac-sha256","iterations":600000,'
           '"salt":"%s","blob":"%s"}'
           % (payload["salt"], payload["blob"]))
    with pytest.raises(ValueError):
        _parse_recovery_key(_key_text(dup))
    with pytest.raises(ValueError):
        _parse_recovery_key("A" * 100_000)
    huge_blob = {**payload,
                 "blob": base64.b64encode(b"x" * 100_000).decode()}
    with pytest.raises(ValueError):
        _parse_recovery_key(_key_text(json.dumps(huge_blob)))
