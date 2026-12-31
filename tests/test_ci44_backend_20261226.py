"""ci44-backend guards (CI 52468666482): egress registry imports,
bare hex ids are not PII, true PII still judged.

Root causes: (1) 3/104 egress entries' fields prose folded by the
grant non-ASCII separator copies into a credential-label shape and
were judged secret, so importing the registry raised and cascaded
x912; entry wording aligned, validator not weakened. (2) phone/bank
digit runs inside uuid/hash hex ids read as PII and mod-97 IBAN
judgement randomly (~1%) refused bare uuid4().hex event ids, audit
hashes and token subjects; alnum boundaries + bare-hex exemption in
pii_violations (the IBAN judgement authority), leak_violations keeps
judging bare hex as a possible secret shape.
"""
from src.common.redaction import leak_violations, pii_violations
from src.common.token_value import subject_or_none
from src.security.egress_registry import EGRESS_REGISTRY

# Bare 32-hex ids whose shape is mod-97 IBAN-valid (the false positives).
MOD97_HEX_IDS = (
    "ac64a37d632c4bc48d51318b243063c4",
    "db070cd088b303e4b1906d97ebd371a5",
    "ac0940d13abe8df101c75a104ce03947",
)


def test_egress_registry_imports_all_entries():
    assert len(EGRESS_REGISTRY) == 109
    for host in ("api.openai.com", "auth.openai.com",
                 "console.anthropic.com"):
        assert host in EGRESS_REGISTRY


def test_bare_hex_id_is_not_pii_but_labelled_iban_is():
    for hex_id in MOD97_HEX_IDS:
        assert pii_violations(hex_id) == [], hex_id
        assert subject_or_none(hex_id) == hex_id
        assert pii_violations("IBAN: " + hex_id) == ["银行卡"]


def test_true_pii_still_judged():
    assert pii_violations("13800138000") == ["电话"]
    assert "电话" in pii_violations("手机号13800138000")
    assert pii_violations("6222021234567890128") == ["银行卡"]
    assert pii_violations("DE89370400440532013000") == ["银行卡"]


def test_digit_run_glued_in_hex_id_is_not_phone_or_bank():
    assert pii_violations("a13800138000b") == []
    assert pii_violations("x6222021234567890128y") == []


def test_leak_judgement_still_flags_bare_secret_shape_hex():
    assert leak_violations("00" + "a1" * 19)
