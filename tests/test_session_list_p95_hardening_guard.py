"""Session-list first-screen p95 margin hardening guard.

database-e86ada291c35: session list p95 sat at 1310/1371ms
against the 2000ms gate (1000 sessions / 500k rows). Root
cause was per-request re-judgement, not SQL: list_session_ids
judged all 1000 persisted-key rests through
chat_session_id_or_none (~49ms of its ~55ms locally), the
page keys were judged again by chat_principal_or_none in
has_rows resolve + titles bulk (~0.25ms each), and
chat_sessions resolved the same page twice (titles, then
lifecycle). The hardening memoises only pure verdicts
(exact str input, short bound, bounded cache) and reuses
one resolve -- this guard pins verdict equivalence so the
caches cannot drift from the authorities.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SAMPLES = [
    "owner-session-0000",
    "jarvis-owner-session-0000",
    "human:owner-session-0000",
    "agent:owner-session-0000",
    "",
    "  ",
    "session 1",
    "jarvis-['s1']",
    "role:admin",
    "human:",
    "x" * 300,
    "x" * 600,
    "a" * 256,
    "a" * 257,
]


def test_session_id_memo_equivalence():
    from src.common.session_value import (
        _chat_session_id_cached,
        _chat_session_id_or_none_uncached,
        chat_session_id_or_none,
    )
    for sample in SAMPLES:
        expected = _chat_session_id_or_none_uncached(sample)
        for _ in range(3):
            assert chat_session_id_or_none(sample) == expected
    # Shadow key claimed, other namespaces still refused.
    assert chat_session_id_or_none(
        "human:owner-session-0000") == "human:owner-session-0000"
    assert chat_session_id_or_none("agent:owner-session-0000") is None
    # Garbage and evil subclasses judge direct, never cached
    # into a verdict a plain string would not get.
    assert chat_session_id_or_none(None) is None
    assert chat_session_id_or_none(["s1"]) is None

    class Evil(str):
        def strip(self):  # noqa: D102 - hook must not ride cache
            raise RuntimeError("evil")

    assert chat_session_id_or_none(Evil("owner-session-0000")) is None
    assert chat_session_id_or_none("owner-session-0000") == \
        "owner-session-0000"
    # Bounded cache: attacker-distinct ids cannot grow it.
    info = _chat_session_id_cached.cache_info()
    assert info.maxsize == 8192
    assert info.currsize <= info.maxsize


def test_principal_memo_equivalence():
    from src.common.chat_value import (
        _chat_principal_cached,
        _chat_principal_or_none_uncached,
        chat_principal_or_none,
    )
    for sample in SAMPLES:
        expected = _chat_principal_or_none_uncached(sample)
        for _ in range(3):
            assert chat_principal_or_none(sample) == expected
    # human: folds, reserved/agent namespaces still refused.
    assert chat_principal_or_none(
        "human:owner-session-0000") == "owner-session-0000"
    assert chat_principal_or_none("agent:owner-session-0000") is None
    assert chat_principal_or_none("role:admin") is None
    assert chat_principal_or_none(None) is None
    assert chat_principal_or_none(123) is None
    info = _chat_principal_cached.cache_info()
    assert info.maxsize == 8192
    assert info.currsize <= info.maxsize


def test_list_resolve_once_pinned():
    chat = (ROOT / "src" / "gateway" / "chat.py").read_text(
        encoding="utf-8")
    # One resolve per page, shared by titles + lifecycle; the
    # second has_rows walk must not come back.
    assert chat.count("list(_title_keys.values())") == 2
    assert "database-e86ada291c35" in chat
    session_value = (
        ROOT / "src" / "common" / "session_value.py").read_text(
            encoding="utf-8")
    chat_value = (
        ROOT / "src" / "common" / "chat_value.py").read_text(
            encoding="utf-8")
    assert "_chat_session_id_cached" in session_value
    assert "_chat_principal_cached" in chat_value


def test_titles_participant_gate_equivalence():
    """Titles participant judgement (database-8666671a3a89):
    titles bulk 155.4ms/50 local, ~97% judged_participant_id
    labelled/secret scan per unique page key. Exact canonical
    session-digit titles keys take the bounded gate with the
    identical verdict; labelled/PII/secret/reserved spellings
    keep the full participant judgement and its refusal."""
    from src.common.chat_value import (
        _titles_session_gate, chat_principal_or_none)
    from src.common.human_value import judged_participant_id

    for ok in (
            "session-0000", "owner-session-0000",
            "owner-session-0999", "jarvis-owner-session-0000",
            "jarvis-owner-session-9999", "alice-session-1234",
            "team-sales-session-2027", "a-session-1",
            "ab-cd-session-12345678"):
        assert _titles_session_gate(ok), ok
        assert judged_participant_id(ok) == ok, ok
        assert chat_principal_or_none(ok) == ok, ok
    for i in range(0, 1000, 37):
        key = f"jarvis-owner-session-{i:04d}"
        assert _titles_session_gate(key), key
        assert chat_principal_or_none(key) == key, key
    # Equivalence over adversarial preceding segments: any
    # gate-shaped id the gate accepts, the participant
    # authority accepts identically (zero mismatch sampled
    # over labelled/PII/secret/reserved vocabularies).
    for segment in (
            "name", "plate", "value", "username", "device",
            "gps", "policy", "dna", "tel", "latitude",
            "height", "weight", "school", "tracking", "blood",
            "marital", "taxid", "sshkey", "magiclink",
            "invitecode", "resetcode", "accesskeyid", "xoxb",
            "xoxp", "secre7", "monkey", "rapid", "keyboard",
            "pinner", "asecret", "xsecret", "token", "secret",
            "password", "bank", "account", "credit", "magic",
            "invite", "access", "key", "pin", "otp", "ssn",
            "phone", "email", "health", "salary", "birth",
            "social", "tax", "ssh", "api", "auth", "bearer",
            "cookie", "wallet", "github", "hash", "uuid",
            "global", "legacy", "admin", "role", "principal",
            "human", "tenant", "speaker", "participant",
            "jarvis", "owner", "alice", "team", "chat", "bot1",
            "abcd1234", "abcdefgh", "oauth2", "publickey"):
        for candidate in (
                f"{segment}-session-1234",
                f"jarvis-{segment}-session-1234",
                f"{segment}-session-12345678"):
            if _titles_session_gate(candidate):
                assert judged_participant_id(candidate) == \
                    candidate, candidate
                assert chat_principal_or_none(candidate) == \
                    candidate, candidate
    # Refused spellings never take the gate and keep the
    # full judgement refusal (no second identity minted).
    for refused in (
            "name-session-1234", "plate-session-1234",
            "username-session-1234", "taxid-session-1234",
            "sshkey-session-1234", "xoxb-session-1234",
            "session-name-1234", "session-value-1234",
            "session-abcdefgh1234", "tenant.alice",
            "speaker:alice", "role:admin", "global-legacy",
            "password-1234", "agent:owner-session-0000"):
        assert not _titles_session_gate(refused), refused
        assert chat_principal_or_none(refused) is None, refused
    # Non-gate spellings still judge in full and keep.
    assert chat_principal_or_none(
        "human:owner-session-0000") == "owner-session-0000"
    assert chat_principal_or_none("monkey-session-1234") == \
        "monkey-session-1234"
    assert chat_principal_or_none("alice-chat") == "alice-chat"
    chat_value = (
        ROOT / "src" / "common" / "chat_value.py").read_text(
            encoding="utf-8")
    assert "database-8666671a3a89" in chat_value
    assert "_titles_session_gate(label)" in chat_value
    script = (ROOT / "scripts" / "acceptance"
              / "session_scale_baseline.py").read_text(
                  encoding="utf-8")
    assert "SLOW_THRESHOLD_MS = 2000.0" in script
