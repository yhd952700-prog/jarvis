"""Critique residual guards (critique-check-c 20261228).

Critique/reflect/score judged namespace/leet-reserved/labelled
identity and labelled critique text; residuals: mixed-script
homoglyph / fullwidth / overlay / format-glyph identity
spellings beside the bare name, leet and dot/slash separator
labelled values plus spaced secret/token label+value in
critique text, and bank/pin/ssh metadata keys beside the
PII keys already refused.
"""
import time

import pytest

from src.ai.reasoning.reflection import (
    CritiqueDimension, CritiqueScore, ReflectionEntry,
    ReflectionPhase, SelfCritique)
from src.common.score_value import (
    critique_fields_judged, critique_text_or_none,
    entry_fields_judged, feedback_id_or_none)


def test_shadow_identity_spellings_refuse():
    for ident in ("аlice", "hughеs", "αlice", "ａlice",
                  "ＡＬＩＣＥ", "a\u0336lice", "hughes\u200d"):
        assert feedback_id_or_none(ident) is None, ident
        assert entry_fields_judged(
            ident, 1, "action", "x", {}, time.time(),
            {"action"}) is None, ident
    # A homoglyph known dimension is a second dimension.
    assert critique_fields_judged(
        0.5, [("accuracy", 0.5, "ok")], "s", [], [], [],
        {"accuracy", "аccuracy"}) is None
    # Pure-script / display / model / email identities keep.
    for ident in ("alice", "café", "Москва", "alice密bob",
                  "AT&T", "read:docs", "llama3:8b",
                  "alice@example.com", "Alice Smith", "中文",
                  "task-1", "mary-ann"):
        assert feedback_id_or_none(ident) == ident, ident


def test_leet_separator_labelled_critique_text_refuses():
    for text in ("magic_1ink-abc123def456",
                 "credit_sc0re-750",
                 "bank_acc0unt-6222021234567890",
                 "magic.link.abc123def456",
                 "magic/link/abc123def456",
                 "magic_1ink abc123def456",
                 "credit sc0re 750",
                 "secret abc123def456",
                 "token abc123def456"):
        assert critique_text_or_none(text) is None, text
    with pytest.raises(ValueError):
        SelfCritique(
            overall_score=0.5,
            scores=[CritiqueScore(CritiqueDimension.ACCURACY,
                                  0.5, "ok")],
            summary="magic_1ink-abc123def456",
            strengths=[], weaknesses=[], suggestions=[])
    # Prose mentions without a credential value keep.
    for text in ("password manager notes", "token count 5",
                 "credit score explained", "secret recipe",
                 "token authentication", "see example.com notes",
                 "Accuracy is excellent (0.85)", "café 好"):
        assert critique_text_or_none(text) == text, text


def test_bank_pin_ssh_metadata_keys_refuse():
    for key in ("bank_account", "bank-account", "bankAccount",
                "BANK_ACCOUNT", "pin_code", "pin-code",
                "pinCode", "ssh_key", "access_key_id",
                "account_number", "national_id", "id_number",
                "bank_account_number"):
        assert entry_fields_judged(
            "e1", 1, "action", "x", {key: "12345678"},
            time.time(), {"action"}) is None, key
    with pytest.raises(ValueError):
        ReflectionEntry("e1", 1, ReflectionPhase.ACTION, "x",
                        metadata={"pin_code": "1234"})
    ok = entry_fields_judged(
        "e1", 1, "action", "x",
        {"author": "alice", "token_count": 5,
         "country_code": "HK", "note": "ok"},
        time.time(), {"action"})
    assert ok is not None
    assert ok["metadata"]["author"] == "alice"
